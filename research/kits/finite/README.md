# A finite-search regression on Rule 35

The reference run uses Linux with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. From the repository root run

```sh
python3 -IB research/kits/finite/replay.py
```

The [shared loader](../ca_loader.py) lets the finite and all-length kits run without the Unix
`resource` module. Only the archived launchers use it to report peak memory. The kits call the
mathematical routines directly and retain all certificate checks. The archived scripts and their
original checksums remain unchanged.

The [original proposer](../../accumulation/ca/discover.py) is frozen by [a study digest](../../accumulation/ca/SEARCH.sha256). Its cache invalidates only current maximizers after adding a constraint. A lower-scoring candidate can later become the leader while still violating the earlier constraint. In the trial, `solve(35,4,'anchored')` returned the violating probe `1101000010100001` twice, each time at 5/4, triggering the duplicate-cut assertion. Different LP bases can change this trajectory.

The [new entry point](replay.py) uses the archived LP routines and separation oracle. It refreshes every cached candidate that violates the new cut. All other old witnesses remain feasible and their upper certificates still work after adding a column with coefficient zero. This proves their old optima remain sharp. The script includes a synthetic cache regression independent of numerical tie breaking. It calls the original independent verifier and requires all 14 old optima and the added case to pass.

For Rule 35 at width four the verified anchored constant is **22/3** with defect tested on critical rings of length at most 144. The [all-length kit](../stability/README.md) evaluates a separate supremum. The historical launcher, certificates and recorded score remain unchanged. Use this entry point for the corrected finite experiment.
