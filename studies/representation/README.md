# State and federal representation comparison

[Historical cross-state matrix and animation](history/README.md): fixed 50-state axes, statehood events and explicit source coverage.

All 50 states; DC and territories excluded. Rebuild locally with Python, pandas, numpy and matplotlib:

    python build.py --directory /path/to/state-representation

The directory must contain the retained population.csv, apportionment.csv and ncsl-2025.txt snapshots. `manifest.json` records raw source URLs and SHA256 hashes. To regenerate the PDF text: `pdftotext -layout ncsl-2025.pdf ncsl-2025.txt`. No network required for rebuild. Code has no fixed workspace paths.

## Meaning and dates
- Population: Census Population Estimates Program Vintage2025, July1 2025 resident estimates. Latest available annual state totals identified on Census release page as of November13 2026: https://www.census.gov/newsroom/press-kits/2026/national-state-population-estimates.html
- State chamber sizes: NCSL August29 2025 table, TOTAL seats, not occupied seats/roster counts. This is explicitly a dated seat snapshot, not a claim of live November2026 membership. Total/Senate columns parsed; House = total−Senate. Cross-checked against NCSL legislative size table https://www.ncsl.org/resources/details/number-of-legislators-and-length-of-terms-in-years . 7,386 seats across99 chambers.
- Federal House: official Census2020 apportionment (435 seats), applicable from2023. Population numerator remains2025, not2020 apportionment population.
- Federal Senate: two seats per state (100). Each senator represents the ENTIRE state. Main ranked Senate panel and `federal_senator_constituent_base` use full population P. CSV also retains P/2 as an explicitly different structural capacity statistic, not a senator's constituency.
- House/state P/seats is a statewide average representation-capacity metric, not a district-population measurement. Multi-member districts, overlapping/floterial districts (e.g. New Hampshire), and unequal actual district populations mean a member's constituency can differ substantially. No individual district estimates or voter counts are inferred. Residents include children and noncitizens.
- Nebraska49-member unicameral is explicitly included with upper/unicameral; no fictitious Nebraska House (NA).

## Outputs
- `state_representation.csv`:50 normalized rows, raw sizes/population, derived metrics, dates, source URLs.
- `ranked_residents_per_seat.png/pdf`:four panels independently sorted largest→smallest. State/U.S. House ratios; full-state per U.S. senator.
- `population_vs_seats.png`:state population vs chamber size.
- `cross_state_matrix.png/pdf`:four panels, shared state ordering descending population. Cell = row-state metric / column-state metric, displayed log2. 0 equal, +1 twice, −1 half; red larger, blue smaller. Nebraska House blank. Senate full-P cross-state ratios equal P/2 ratios because2 cancels. Colors are NOT party labels.
- Four `*_cross_state_ratio.csv`:unlogged exact ratios, named state rows/columns.
- `qa.json`:checked counts/extremes and coverage; build asserts unique50 states,7386 state seats,435 House,100 Senate, correct Nebraska missingness.

No inference about political influence, service quality, voting eligibility, or causes. Scatter does not imply correlation/causation. All outputs are local; no publication performed.
