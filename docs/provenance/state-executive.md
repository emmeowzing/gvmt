# State executive expansion

## Which named executive officials and offices are directly supported by the collected public rosters?

This is a bounded source-verified roster expansion, not complete recursive coverage of every state executive branch.

- NAAG's public roster: 56 attorneys general across all 50 states and additional jurisdictions. Alaska's Acting designation is retained.
- NASS's public roster: 55 secretary-of-state/commonwealth or lieutenant-governor entries. Role text, including Acting/Interim and election/appointment descriptions, is retained. These are association rosters, not independent confirmation from each state office.
- California governor's official cabinet page: 19 officials with explicit name, role and agency.
- NAST's directory: 50 treasury-related state-office URLs. No treasury officeholder is invented from these URLs. Some states use a CFO/comptroller or other office rather than a treasurer; the generic directory label does not assert a constitutional office structure.

`people.csv`, `offices.csv`, and `relationships.csv` contain only public names, roles, offices, source references and observation time. No contacts, home addresses, private relationships, party/ideology inferences, appointment-by-person claims or inferred endorsements. `listed_public_officeholder` points from the person to the listed office; it is not an employment or appointment event with a verified start date.

`coverage.csv` records all 50 states and explicit cabinet/subordinate gaps. The earlier Open States executive output remains a separate baseline. Name similarity is not sufficient for cross-source identity merging. New identifier namespaces remain distinct until an authoritative identifier bridge is available. Source snapshots are not legal term attestations or election-result replacements.

Run `python collect.py --fetch --out DIRECTORY` to retrieve and parse the four public roster pages. Run without `--fetch` to reparse cached pages. Parser assertions fail closed for changed NASS/cabinet structure or missing state AG coverage. The manifest records source URLs, SHA256s, counts, resolved failed URLs and remaining gaps. Raw HTML is a local retrieval cache, not a sanitized deliverable; publish only the script, README, CSVs and manifest.

Next coverage work: verify association entries against linked state offices; collect named treasurers/controllers/auditors; expand cabinet and agency directories for the other 49 states, then their subordinate offices and staff where expressly public. Not every state uses the same constitutional offices or cabinet hierarchy.
