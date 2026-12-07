# 1960 GDP proxy from household income

[1960 stand-alone figure](income-projected-1960.png) · [50-state source panel and coverage](source-panel.csv) · [descriptive correlations](correlations.json) · [source identifiers and hashes](sources.json)

This **single-year research proxy is not GDP published by BEA**. The [Fulford, Petkov and Schiantarelli paper](https://doi.org/10.1007/s10887-020-09180-9) reconstructs county-group output from historical production records through 1950; the [author's replication archive](https://drive.google.com/file/d/1hVtPex3hVQWjWD_RzQW8Xk0zMV-7QmYK/view) labels its post-1950 `inc_pw_r` series as output projected using county-group household income. We show 1960 separately to make the change in measurement explicit. This is neither a source of official GDP nor a bridge to be stitched from 1950 to 1963. No intermediate years or national values were inferred.

For each source county group, we multiply its published modeled output per worker by employment. Within each state we sum these model outputs and divide by the population of the same included groups, in the source's 1996 real dollars. The study requires at least 95% of that state's source-group population to be covered for inclusion in the plot. That threshold checks the coverage of this source, not the accuracy of the model. Alaska and Hawaii have no usable 1960 projected-output records in the replication file, so the federal panels include 48 plotted states. Nebraska has no lower chamber; Ohio's historical state-chamber sizes are unavailable at the study's 1960 cutoff. These facts yield 46 lower- and 47 upper-chamber plotted states, without backfilling.

The representation axes use authorized seats at the latest documented regime by the end of 1960, divided by the total source-group population for the state. Instead of assuming each U.S. senator has half the state, the Senate panel uses the inverse of the full-state population. Diagnostics are unweighted correlations in levels and do not establish causality. Neither the model output nor an association in this plot can distinguish federal procurement from other production or attribute effects to fiscal transfers.

The [1850–1950 research reconstruction](../research-1850-1950/README.md), [archived BEA SIC vintages](../sic-1963-1997/README.md), and [modern quarterly companion](../quarterly/README.md) stay separate.

## Reproduce

```sh
python studies/representation-gdp/state-income-proxy-1960/build.py
```

The default render uses the frozen normalized panel; Python, NumPy and Matplotlib are required. Re-normalization requires pandas, the hash-pinned replication ZIP from the author's archive, and the project seat observations. Pass `--archive /path/to/Replication.zip` to reproduce from those inputs.
