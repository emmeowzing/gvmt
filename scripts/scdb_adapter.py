"""Local-only SCDB justice-centered, citation-organized CSV adapter.

No network acquisition. Input release and use permission must be checked first.
Does not infer justices' political-party membership or a common legislative scale.
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def congress_for_date(text):
    d = datetime.strptime(text, '%m/%d/%Y').date()
    if d.year < 1946:
        raise ValueError('This adapter only supports modern SCDB, 1946 onward')
    if d.year % 2 and d.month == 1 and d.day == 3:
        raise ValueError('January 3 transition has no time: resolve Congress manually')
    year = d.year - (d.year % 2 == 1 and (d.month, d.day) < (1, 3))
    return (year - 1789) // 2 + 1


def summarize(rows):
    groups = defaultdict(Counter)
    seen = set()
    for r in rows:
        key = (r['caseId'], r['justice'])
        if key in seen:
            raise ValueError('Duplicate case/justice: use citation-organized justice data')
        seen.add(key)
        congress = congress_for_date(r['dateDecision'])
        value = r['direction'].strip()
        code = value.split('.')[0] if value in {'1.0', '2.0'} else value
        category = {'1': 'conservative', '2': 'liberal'}.get(code, 'unclassified')
        groups[(congress, r['justice'], r['justiceName'], r['issueArea'])][category] += 1
    out = []
    for (congress, justice, name, area), c in sorted(groups.items()):
        classified = c['conservative'] + c['liberal']
        out.append(dict(congress=congress, justice=justice, justice_name=name,
                        issue_area=area, liberal=c['liberal'], conservative=c['conservative'],
                        unclassified=c['unclassified'], classified=classified,
                        liberal_share=c['liberal'] / classified if classified else ''))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_csv', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--release', required=True)
    args = p.parse_args()
    with args.input_csv.open(encoding='utf-8-sig', newline='') as f:
        rows = summarize(csv.DictReader(f))
    if not rows:
        raise ValueError('No records, no output written')
    for row in rows:
        row['release'] = args.release
    with args.output.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
