# Absolute shtuka · finite rational models

Run these commands from the RE2 root with Python 3.12. The second runs the full source comparison against the trusted checkout. It loads the pinned reviewers and compares exact page cells, differential ranks, shifted lengths and translated tower diagnostics.

```sh
python3 -IBS research/kits/shtuka/run.py
python3 -IBS research/kits/shtuka/run.py --re2 .
python3 -IB companions/solver/tests/test_lean.py /absolute/path/to/lean
```

The [source definitions](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Results/Clauses/Shtukas/Defs.lean) motivated the finite model. The file `upstream.sha256` records the historical inputs at gln 9924a353 and RE2 4dddfd11. No external checkout or network access is needed for replay. This kit is distributed in the source tree only.

Matrices are ordered columns of reduced rational strings. In a decreasing flag the forms of grade at least i span the ith level. The checked joint table counts matches by both grades. Subtract the left grade from the right grade for signed relative position. Specify the raw jet source independently of the derived flags. Two node choices can yield identical order-one lifts.

The delayed cancellation example has differential ranks 1, 0, 0, 1, 0. First stability is page 4. In the through and relay cases the local invariants agree while the interval intersections differ. Keep the actual ordered subspaces for this reason.

The Lean proofs check finite identities under their declared hypotheses. Translated tower results retain the separate theorem 8.2 obligation. No global existence or arithmetic conjecture is certified here.
