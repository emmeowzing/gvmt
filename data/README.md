# Data snapshots

[Source references, date bounds and manifests](../docs/provenance/README.md).

A `data-YYYY-MM-DD` tag captures a reviewable normalized snapshot as a private repository release asset. The output includes all files' SHA256 hashes. To promote a snapshot, review its coverage and set `data/snapshot.lock` to one line containing the exact tag and the archive SHA256. A missing pin fails closed; no render implicitly fetches live data. The initial snapshot pin is pending publication.

A default-branch push after a merge renders from that pin and commits only changed study outputs, with no force-push. A manual branch run uses its selected pin and uploads preview artifacts, without writing to Git. Tags and workflow activation are not required to reproduce the locally collected snapshot.
