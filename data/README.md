# Data snapshots

[Source references, date bounds and manifests](../docs/provenance/README.md).

A `data-YYYY-MM-DD` tag captures a reviewable normalized snapshot as a private repository release asset. The output includes all files' SHA256 hashes. To promote a snapshot, review its coverage and set `data/snapshot.lock` to one line containing the exact tag and the archive SHA256. A missing pin fails closed; no render implicitly fetches live data. The initial snapshot pin is pending publication.

A default-branch push after a merge renders from that pin and commits only changed study outputs, with no force-push. A manual branch run uses its selected pin and uploads preview artifacts, without writing to Git. Tags and workflow activation are not required to reproduce the locally collected snapshot.

Initial validated local archive: `gvmt-snapshot.tar.gz`, 168686566 bytes, SHA256 `2c6cb28fd3f7cf842531720b661978d637d5ee13f07fd356ed4c7b05d89786ed`. Its 223 member files are enumerated in [the initial snapshot manifest](../docs/provenance/initial-snapshot.json). This is not a published release or an active pin.
