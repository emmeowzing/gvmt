# Election–Congress exploratory study

## Status and scope

The voting-only component is implemented for completed Congresses 111–118 (2010 is a prior-period orientation anchor; intended outcome period 2012–2024). Congress 119 is unfinished and excluded. House and Senate are analyzed separately in two-year Congress bins. Official outcome joins now cover seven House initial-result snapshots (2012–2024) and six Senate regular-election cohorts (2012–2022). House 2018/2020 have one unresolved seat each; the denominator remains435. Senate2024 is absent because the retrieved official file was a candidate list, not results. No election results, control dates or missing source rows are invented. `pre_election_diagnostics.png` is not an election forecast.

## Predeclared orientation and leakage controls

1. Use only dated actual Yea/Nay ballots through September 30 of each even election year. This fixed cutoff precedes November general elections and excludes lame-duck votes. These are contemporary pre-election snapshots, not full-Congress retrospective features.
2. Require at least 20 actual ballots and 50% coverage of available chamber roll calls. Missing, paired, announced and nonmember entries are not No votes. Exact Bioguide crosswalks consolidate ICPSR aliases; conflicting canonical ballots cause failure.
3. Mean-impute by roll call, standardize columns and remove invariant columns. Fit PCA and k=3 K-means within that chamber/Congress only, seed 42. No election outcome is used in preprocessing, clustering or orientation.
4. Orient PC2 using correlation of shared members with the **previous** Congress's already oriented PC2. Require at least 10 shared members and absolute correlation ≥0.2. If unsupported, the person with largest absolute PC2 (ties by stable ID) is made positive; this is explicitly an arbitrary reset, not a political anchor. No contemporary party contrast is used to choose signs.
5. Flag potential axis swapping when the nearest relative eigenvalue gap is <0.10: min((λ1−λ2)/λ1,(λ2−λ3)/λ2). This is a warning heuristic, not a confidence interval. Well-separated eigenvalues do not establish stability under altered missingness or sampling.

PC2 sign and units are arbitrary. Matching signs does **not** create a common latent political scale across years: agendas, attendance, membership, imputation and loadings change. Within-bin standard deviations are descriptive normalization, not ideological calibration. Local cluster numbers/colors do not correspond to the same population across bins. Both Senate 2022's weak prior overlap and extreme tiny-cluster centroids must remain visible, not reoriented to fit an election story.

## Party composition

`person_coordinates.csv` retains the source party code only when the actual pre-cutoff source rows identify a single party; mixed/unknown cases remain explicit. `cluster_composition.csv` gives sample counts, mean PC2 and source party composition. Party contrasts are descriptive and not validation. They are not assumptions about private beliefs, staff preferences or political extremism.

## Election comparisons and out-of-sample guardrails

Only officially sourced compatible outcomes may be joined. House regular seats and Senate contested regular seats require different denominators; Senate specials, control/total chamber membership, caucusing independents, and presidential outcomes must not be conflated. Dated control intervals must cover the prediction cutoff, not just the post-election opening Congress. Presidential-cycle comparisons are a separate stratification.

No random train/test split is permitted. Any test must be rolling-origin, with all fitting/calibration based only on earlier outcome cycles. At most seven outcome cycles per chamber (2012–2024) means an initial four-cycle training window leaves only three test cycles; separate presidential/midterm samples are smaller still. Such outputs can be descriptive error comparisons with a simple past-outcome baseline, not a reliable validated election forecast, a causal effect, or evidence that PC2 predicts control. An arbitrary sign reset makes signed cross-cycle features unsafe; unstable cases must be excluded or use a separately declared sign-invariant feature with its different interpretation. Leakage can also arise from retrospective corrections and the use of later verified source releases; these datasets are not guaranteed to be historical real-time vintages.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python build.py --data ../../data --out . --start 111 --end 118
```

`--data` expects `votes/member_terms.csv` and `votes/votes-by-congress/`, or the original collector `votes/data/` layout. `diagnostics.json` records input hashes, latest included ballot date, cutoff, orientation signs and variance ratios. No publication or network calls occur. See the central source inventory for Voteview provenance; official election/control evidence is curated separately in the election-sources bundle.

## Completed descriptive comparison

`outcome_join.csv` retains official source URLs, outcome type, regular-seat denominator, unresolved seats, Senate class, presidential-cycle indicator, independently sourced presidential winner, and control party at the September30 cutoff when a verified interval covers it. `comparison_status.json` lists missing rows/intervals. `outcomes_descriptive.png` separates chambers and marks presidential cycles, with no fitted regression or significance claim. It uses **absolute** party-mean PC2 contrast to avoid sign-reset artifacts; this is not the original signed-axis question and is explicitly labeled.

Historical predictive tests were not executed: seven House/six Senate cycles permit only three/two rolling holdouts after four initial cycles, and presidential/midterm strata are smaller. Unstable signed coordinates, changing Senate cohorts and non-real-time source vintages prevent treating this as a defensible validated predictor. `predictive_scale_valid=False` is retained for every feature row.

Reproduce auxiliary figures/joins:

```sh
python plot_composition.py --out .
python compare.py --sources ../../data/election-sources --out .
```
