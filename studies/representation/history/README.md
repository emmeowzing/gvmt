# Cross-state representation over time

[Watch the animation](cross_state_history.gif) · [latest full-size frame](latest.png) · [event and coverage index](frames.csv) · [normalized observations](observations.csv) · [source register](sources.csv)

This animates the same four-panel ratio as the [current benchmark](../cross_state_matrix.png). A cell compares the row state's resident base with the column state's. For either state legislative chamber or the U.S. House, the resident base is statewide resident population divided by **authorized seats**. For the U.S. Senate it is the whole state's population, since both senators represent the whole state. This is neither a count of voters nor a measure of the changing people who held office. A resignation, appointment, redistricting that does not change seat count, or vacancy does not alter the denominator.

Every frame fixes the same 50 modern state labels in the original matrix's 2025 population order, and the same log₂ scale from −7 to +7. Dark cells indicate a state was not yet admitted (ratification date for the original 13). Gold means admitted but either population or authorized seats are unavailable; slate means the Nebraska lower chamber is not applicable after the unicameral legislature began. Unknowns are never zeros. Diagonals for observed states are therefore always equal.

[Congressional officeholder term ledger](../officeholder-events/README.md): a separate record of House and Senate term boundaries; it does not change the matrix.

[1935–1959 chamber-total overlay](klarner-1935-1959/README.md): separate Klarner annual totals, not verified statutory seat allocations. The primary matrix is unchanged.

The fixed calendar strip runs from 1776 through **December 7, 2026** in both studies. Its colored segment is the source-event window, not a claim of complete coverage; the marker shows the current frame. The main animation starts with a context-only July 4, 1776 frame before the study’s first ratification event (1787) or usable ratios (1790). It ends with a context-only December 7, 2026 frame that repeats the August 29, 2025 snapshot, not with new observations. The final source snapshot remains the still image. The frame index distinguishes source observations from these two display-only endpoints.

## What the timeline can and cannot show

- **Admissions:** all 50 dates from Congressional Research Service Table 1, beginning in 1787. The national Senate panel starts with the First Congress in 1789, once there is an observation for a state's population. This represents formal allocations, not actual participation during Civil War or Reconstruction; it does not treat secession as a new admission.
- **Population:** 1790–2020 decennial resident counts and annual July estimates for 2020–25. No interpolation, projected historical state populations, or future observations applied backward; an admitted state's latest population is held until its next post-admission observation. Census-era boundaries and coverage conventions may differ. Year-to-year ratios between Census observations are not estimates of contemporaneous populations.
- **U.S. House:** constitutional allocations, 23 census-based reapportionment baselines from the House Historian (no 1920 redistribution), plus verified interim Maine, Massachusetts, California, West Virginia, Alaska and Hawaii changes. A census-derived allocation applies when its new congressional term starts, not at the census reference date. Most interim assignments for newly admitted states and other supplemental changes are not reconstructed; the chart can remain gold at admission until a seat count is sourced. Historical allocation tables and statutes may not match actual sworn membership.
- **State chambers:** a 1902 point observation for 45 states (three separate territories excluded), not propagated outside that frame; Wyoming session records from 1890 onward; Nebraska’s 43-district unicameral transition on Jan. 5, 1937; and a national 1960 NCSL baseline, published chamber changes, and the Aug. 29, 2025 benchmark. Historical coverage before 1960 is otherwise unknown. The NCSL series marks election year, so its changes are displayed at year-end for ordering, not asserting the statutory effective day. For Michigan, the constitution confirms the 38-seat chamber started Jan. 1, 1965. For chambers without a listed change, the reconstructed baseline is accepted only where chamber series reconcile to the tabulated state totals. Ohio's inferred 1960 chamber counts fail the published baseline-total check, so neither is used before its first sourced change. Wyoming's primary session records supersede the broad table, including the 1993, 1995, 1997 and 2023 changes.
- **Frame cadence:** one frame per included event date, grouping same-date changes, plus the two labeled calendar markers, at 500 ms each, with the final frame held for 5 seconds before looping. Time on screen is per event, not proportional to elapsed years.

## Rebuild

With Matplotlib, NumPy and Pillow installed, from the repository root:

```sh
python studies/representation/history/build.py
python studies/representation/history/build.py --out /tmp/gvmt-history --frames /tmp/gvmt-history/frames
python -m unittest discover -s studies/representation/history -p 'test_*.py'
```

The second command writes a full-size PNG per event date as well as a GIF and coverage index. The animation is then decoded again and every frame is checked against its corresponding rendered image and exact delay. The generator runs offline against the normalized inputs. To rebuild `observations.csv` after verifying the corresponding source hashes, provide `crs.html` and `pdftotext -layout` extractions `census2010.txt`, `house-state.txt`, `size2021.txt` and `wy.txt` in a local source directory:

```sh
python studies/representation/history/ingest.py /path/to/source-directory
```

The separately transcribed 1902 snapshot stays in [its own file](snapshot-1902.csv).
