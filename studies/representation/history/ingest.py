import argparse
import csv
import html
import re
from datetime import date, datetime
from pathlib import Path

parser = argparse.ArgumentParser(description="Normalize verified source transcriptions into observations.csv.")
parser.add_argument("source_dir", type=Path, help="Directory with the HTML and pdftotext -layout source files")
D = parser.parse_args().source_dir
OUT = Path(__file__).resolve().parent
P = OUT.parent
states = list(csv.DictReader((P / "state_representation.csv").open()))
names = {r["state"]: r for r in states}
abbr = dict(
    zip(
        sorted(names),
        "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(),
        strict=True,
    )
)
pat = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
rows = {}


def row(day, state, metric, value, source, precision="day", note=""):
    if not isinstance(day, str):
        day = day.isoformat()
    key = (day, state, metric)
    assert key not in rows, key
    rows[key] = (day, abbr[state], metric, value, source, precision, note)


def date_text(s):
    return datetime.strptime(re.sub(r",\s*", ", ", s), "%B %d, %Y").date()


def cens_day(y):
    if y <= 1820:
        d = date(y, 8, 1)
        return d.replace(day=1 + (-d.weekday()) % 7)
    if y < 1910:
        return date(y, 6, 2 if y == 1890 else 1)
    if y == 1910:
        return date(y, 4, 15)
    if y == 1920:
        return date(y, 1, 1)
    return date(y, 4, 1)


# CRS Table 1.
crs = (D / "crs.html").read_text()
block = crs.split("Table 1. Chronological List of State Admissions</p>", 1)[1].split("</table>", 1)[0]
admissions = {}
for x in re.findall(r"<tr>(.*?)</tr>", block, re.S):
    fields = [html.unescape(re.sub(r"<[^>]+>", "", s)).strip() for s in re.findall(r"<td[^>]*>(.*?)</td>", x, re.S)]
    if len(fields) != 3 or not fields[0].isdigit():
        continue
    order, state, day = fields
    # The table includes a superscript note on Ohio's retroactive date.
    state = re.sub(r"\s+", " ", state).strip()
    day = re.search(r"[A-Za-z]+ \d{1,2}, \d{4}", day)[0]
    admissions[state] = date_text(day)
    row(admissions[state], state, "admission", int(order), "CRS")
assert set(admissions) == set(names), set(admissions) ^ set(names)

# 2010 Census, CPH-2-1 Table 12, retaining published geographic convention.
txt = (D / "census2010.txt").read_text()
blocks = re.findall(r"Table 12\.\nPopulation: 1790 to 2010[^\f]*", txt)
assert len(blocks) == 3, len(blocks)
for block, first, last in zip(blocks, [2010, 1930, 1850], [1940, 1860, 1790], strict=True):
    yrs = list(range(first, last - 1, -10))
    found = set()
    for state, rest in re.findall(r"^\s*(" + pat + r")\s+(.*)$", block, re.M):
        tokens = re.findall(r"\(X\)|\d[\d,]*", rest)
        assert len(tokens) == len(yrs), (state, tokens, yrs)
        found.add(state)
        for y, val in zip(yrs, tokens, strict=True):
            if val != "(X)" and cens_day(y) >= admissions[state]:
                row(cens_day(y), state, "population", int(val.replace(",", "")), "CENSUS_TABLE12")
    assert found == set(names), (first, set(names) - found)
for d in csv.DictReader((P / "apportionment.csv").open()):
    if d["Year"] == "2020" and d["Name"] in names:
        row("2020-04-01", d["Name"], "population", int(d["Resident Population"].replace(",", "")), "CENSUS_APPORTIONMENT_2020")
for d in csv.DictReader((P / "population.csv").open(encoding="latin1")):
    if int(d["SUMLEV"]) == 40 and d["NAME"] in names:
        for y in range(2020, 2026):
            row(f"{y}-07-01", d["NAME"], "population", int(d[f"POPESTIMATE{y}"]), "CENSUS_POP_EST2025")

# House Office of Historian table. Blanks are leading only, not zeros.
years = [1789, *range(1790, 1920, 10), *range(1930, 2030, 10)]
federal = {}
for state, rest in re.findall(r"^(" + pat + r")\s+(.*)$", (D / "house-state.txt").read_text(), re.M):
    if not re.fullmatch(r"(?:\[\d+\]\s+)*[\d\s]+", rest):
        continue
    cells = list(map(int, re.sub(r"\[\d+\]", "", rest).split()))
    assert state not in federal
    federal[state] = dict(zip(years[-len(cells) :], cells, strict=True))
assert len(years) == 24 and len(federal) == 50
expected = [65, 105, 141, 181, 213, 240, 223, 234, 241, 292, 325, 356, 386, 435, *([435] * 10)]
assert [sum(v.get(y, 0) for v in federal.values()) for y in years] == expected
for state, series in federal.items():
    prev = None
    for y, n in series.items():
        effective = date(1789, 3, 4) if y == 1789 else date(y + 3, 3, 4) if y <= 1930 else date(y + 3, 1, 3)
        # Only already-admitted states enter federal apportionment. The
        # Constitution's original seats implement on ratification if later.
        if y == 1789:
            effective = max(effective, admissions[state])
        assert effective >= admissions[state], (state, y, effective)
        if n != prev:
            row(
                effective,
                state,
                "federal_house",
                n,
                "HOUSE_APPORTIONMENT",
                note=f"Allocation after {y}" if y != 1789 else "Constitutional allocation",
            )
        prev = n
# Explicit interim seat events from the House table notes and Census Table 3.
for day, state, n, source, note in [
    ("1820-03-15", "Maine", 1, "HOUSE_APPORTIONMENT", "Footnote 6: temporary at-large seat at statehood"),
    ("1821-03-04", "Maine", 7, "HOUSE_APPORTIONMENT", "Footnote 6: seats reassigned from Massachusetts in 17th Congress"),
    ("1821-03-04", "Massachusetts", 13, "HOUSE_APPORTIONMENT", "Footnote 6: seats reassigned to Maine in 17th Congress"),
    ("1850-09-09", "California", 2, "HOUSE_APPORTIONMENT", "Footnote 5: Admission Act allocation"),
    ("1861-03-04", "California", 3, "HOUSE_APPORTIONMENT", "Footnote 5: interim third seat in 37th Congress"),
    ("1863-06-20", "West Virginia", 3, "HOUSE_APPORTIONMENT", "Footnote 7: seats assigned at statehood"),
    ("1959-01-03", "Alaska", 1, "CENSUS_HOUSE_TABLE3", "Temporary seat at statehood"),
    ("1959-08-21", "Hawaii", 1, "CENSUS_HOUSE_TABLE3", "Temporary seat at statehood"),
]:
    row(day, state, "federal_house", n, source, note=note)

# NCSL compilation mirrored in the published state legislative redistricting
# data. Reconstruct baseline from explicit starts and check totals independently.
t = (D / "size2021.txt").read_text()
st_changes = {}
state = y = None
for match in re.finditer(
    r"^\s*(?:(" + pat + r")\s+)?(?:(19\d\d|20\d\d)\s+)?(House|Senate|Assembly|Unicameral)\s+(\d+)\s+(\d+)\s+([+-]\d+)\s*$", t, re.M
):
    s, y1, ch, a, b, delta = match.groups()
    if s:
        state = s
    if y1:
        y = int(y1)
    k = "state_house" if ch in ("House", "Assembly") else "state_upper"
    a, b, delta = map(int, (a, b, delta))
    assert b - a == delta
    if state == "Wyoming":
        continue  # Original legislative session records supersede.
    if state == "Michigan":
        y = 1964  # 1963 Constitution, transitional 1964 election.
    st_changes.setdefault((state, k), []).append((y, a, b))
totals = {}
for state, a, b in re.findall(r"^(" + pat + r")\s+(\d+)\s+(\d+)\s+", t.split("\f")[0], re.M):
    totals[state] = (int(a), int(b))
assert len(totals) == 50
for state, modern in names.items():
    sum0 = sum1 = 0
    for k, field in [("state_house", "state_house_seats"), ("state_upper", "state_senate_or_unicameral_seats")]:
        now = modern[field]
        if not now:
            continue
        now = int(float(now))
        if state != "Wyoming":
            series = st_changes.get((state, k), [])
            old = series[0][1] if series else now
            sum0 += old
            prior = old
            row("1960-01-01", state, k, old, "NCSL_HISTORY", "year", "1960 reference-year baseline")
            for y, a, b in series:
                assert a == prior, (state, k, y, prior, a)
                if state == "Michigan":
                    row(
                        "1965-01-01",
                        state,
                        k,
                        b,
                        "MI_CONST",
                        note="Corrects conflicting NCSL detail year using transitional term start in 1963 constitution",
                    )
                else:
                    row(
                        f"{y}-12-31",
                        state,
                        k,
                        b,
                        "NCSL_HISTORY",
                        "year",
                        "Election year; shown at year end rather than asserting exact installation date",
                    )
                prior = b
            assert prior == now, (state, k, prior, now)
            sum1 += prior
        row("2025-08-29", state, k, now, "NCSL_2025")
    if state != "Wyoming" and (sum0, sum1) != totals[state]:
        print("CONFLICT", state, (sum0, sum1), totals[state])
        [rows.pop(("1960-01-01", state, k), None) for k in ("state_house", "state_upper")]

# Nebraska's legislature established 43 districts in 1935, effective 1937.
row(
    "1937-01-05",
    "Nebraska",
    "state_upper",
    43,
    "NEBRASKA_1937",
    note="43 districts enacted in 1935; first unicameral legislature convened on this date",
)

for state, data in names.items():
    assert rows[("2025-07-01", state, "population")][3] == int(data["population"])
for year in range(2020, 2026):
    assert sum(day == f"{year}-07-01" and metric == "population" for day, _, metric in rows) == 50

# Wyoming legislative Blue Books / session laws: first regular-session date
# for each observed change, not inferred election dates.
wy = (D / "wy.txt").read_text().split("Statehood Legislature Dates and Members", 1)[1].split("Special Sessions Stats", 1)[0]
seen = set()
prior = {}
for line in re.split(r"\n\s*•\s+", wy):
    months = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    d = re.search(rf"({months}\s+\d{{1,2}})(?:-{months}\s+\d{{1,2}})?,\s*(\d{{4}})", line)
    n = re.search(r"(\d+)\s+members\s+in\s+the\s+Senate\s+and\s+(\d+)\s+members\s+in\s+the\s+House", line, re.I)
    if not d or not n:
        continue
    when = date_text(f"{d[1]}, {d[2]}")
    assert when not in seen, when
    seen.add(when)
    for k, cell in zip(("state_upper", "state_house"), n.groups(), strict=True):
        if cell != prior.get(k):
            row(when, "Wyoming", k, int(cell), "WY_LEGISLATURE", note="Size documented at first regular session of the legislature")
        prior[k] = cell
assert {d.year for d in seen} == {1890, *range(1893, 2026, 2)}, (len(seen), sorted({1890, *range(1893, 2026, 2)} - {d.year for d in seen}))

with (OUT / "observations.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(("date", "state", "metric", "value", "source", "precision", "note"))
    w.writerows(rows[k] for k in sorted(rows))
print(len(rows), "observations")
