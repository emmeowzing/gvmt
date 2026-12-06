# Federal judicial appointment provenance

Run `python build_judicial.py --source ../federal/fjc-service.csv --out .`.

Official Federal Judicial Center professional service export, frozen source coverage through **October 23, 2026**. The files do not claim current November 13 completeness. No state judiciary is included.

`appointments.csv` retains every observed FJC service row and source Seat ID, including assignment/reassignment rows without a president. `nodes.csv` keeps judges, individual service records, seats, courts, presidents and the Senate distinct. `edges.csv` supplies the complete event-level links with the relevant date where supplied. `president_court_aggregate.csv` and the unsampled graph aggregate all observed president/court-group connections; widths measure service-record counts, not unique judges or political influence.

A president's recorded party is source provenance, never an attribution of the judge's party, ideology or votes. The `recorded_appointing_president` relationship reproduces FJC's field. `nominated` requires a recorded nomination date; `confirmed` is a distinct Senate-to-service edge requiring a recorded confirmation date. Reappointment fields are retained separately with unknown event date blank. Recess appointments and repeated nominations mean these dates must not be assumed to represent one simple uninterrupted sequence. No individual senator voting relationship is inferred from confirmation.

Scope includes Supreme Court, district courts, courts of appeals, historical circuit courts and the FJC's additional recorded claims/customs/international-trade courts. Some historical court forms changed constitutional status over time: this export is **not** a claim that every service was Article III throughout its duration. The FJC source is not a complete directory of all Article I or other federal judicial officers; bankruptcy judges, magistrate judges, Tax Court, military, immigration and territorial judicial personnel are not comprehensively included. No extrapolated missing appointments or state appointments are invented.

`status_at_source_snapshot` distinguishes terminated, senior ongoing and active ongoing service using recorded termination/senior dates. These are appointment-level statuses, not a guarantee that a person is living/current today. One judge may have multiple service rows and seats. Seat identifiers are retained exactly as provided, not reverse-engineered from names or apparent vacancies. Courts have deterministic name-derived local IDs; official Seat IDs and FJC person IDs remain separate.

Only public professional-service fields are exported. No demographic biography fields, private relationships or inferred ideological labels are included.

The 4,768 distinct source Seat ID strings are not asserted to be 4,768 enduring physical seat lineages. FJC strings are preserved without stripping suffixes or inventing successor-seat joins. A verified seat-lineage crosswalk is a separate future step.

[Historical federal judicial service and opinion sources since 2000](history-2000/README.md)
