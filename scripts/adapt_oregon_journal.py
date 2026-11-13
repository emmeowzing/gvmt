"""Bounded adapter for manually reviewed index-mediated Oregon journal evidence.

Not a general PDF parser. Does not infer unnamed votes, resolve identities, or
apply correction notices without the original event. Output remains quarantined
from complete roll-call/ideology datasets.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def adapt(fixture, out, expected_sha256):
    raw = fixture.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_sha256:
        raise ValueError('Reviewed fixture hash mismatch')
    data = json.loads(raw)
    if data['schema_version'] != 1 or data['evidence_level'] != 'index_mediated_excerpt':
        raise ValueError('Unsupported evidence schema or level')
    if data['source_pdf_sha256'] is not None:
        raise ValueError('This index-only adapter cannot attest a PDF hash')
    if (data['jurisdiction'], data['chamber'], data['date'], data['page_label']) != ('OR', 'House', '2003-05-06', 'HJ-115'):
        raise ValueError('Outside bounded reviewed scope')
    call = data['roll_call']
    if call['bill'] != 'HB 3304' or call['version'] != 'A-Engrossed':
        raise ValueError('Unexpected measure')
    expected = {'yea': 47, 'nay': 7, 'excused': 5, 'excused_house_business': 1}
    counts, names, rows = {}, set(), []
    for cat in call['categories']:
        vote, count = cat['vote'], cat['count']
        if vote in counts or type(count) is not int or count < 0:
            raise ValueError('Invalid category count')
        counts[vote] = count
        if cat['name_coverage'] == 'enumerated':
            if len(cat['names']) != count:
                raise ValueError('Count/name mismatch')
        elif cat['name_coverage'] != 'not_enumerated' or cat['names']:
            raise ValueError('Unknown or contradictory name coverage')
        for name in cat['names']:
            if name in names:
                raise ValueError('Duplicate journal name')
            names.add(name)
            rows.append((call['bill'], data['date'], name, vote, 'unresolved_journal_string', data['source_url'], data['page_label']))
    if counts != expected or len(names) != 13 or sum(counts.values()) != 60:
        raise ValueError('Reviewed totals changed')
    for c in data['correction_notices']:
        if c['bill'] == call['bill'] or c['application'] != 'unapplied_original_event_unmatched':
            raise ValueError('Correction cannot be applied to selected event')
    out.mkdir(parents=True, exist_ok=True)
    def write(name, fields, values):
        with (out/name).open('w', newline='') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(fields); w.writerows(values)
    write('named-observations.csv', ['bill','date','source_name','vote','identity_status','source_url','page_label'], rows)
    write('aggregate-votes.csv', ['bill','date','vote','count','named_count','evidence_level'],
          [(call['bill'],data['date'],c['vote'],c['count'],len(c['names']),data['evidence_level']) for c in call['categories']])
    (out/'unapplied-corrections.json').write_text(json.dumps(data['correction_notices'], indent=2)+'\n')
    manifest = {'source_url':data['source_url'], 'source_pdf_sha256':None, 'reviewed_fixture_sha256':digest,
                'evidence_level':data['evidence_level'], 'roll_calls':1, 'named_observations':len(rows),
                'unnamed_yeas':47, 'unapplied_correction_notices':len(data['correction_notices']),
                'complete_session':False, 'complete_dated_roster':False,
                'artifacts':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.name in {'named-observations.csv','aggregate-votes.csv','unapplied-corrections.json'}}}
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fixture', type=Path, required=True)
    p.add_argument('--expected-sha256', required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); adapt(a.fixture, a.out, a.expected_sha256)
