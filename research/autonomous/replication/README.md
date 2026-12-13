# Independent builds on the same host

This evidence folder records a fresh run of the four staged matrix searches, with new empty Cargo targets for the two pairs. The four certificate archives are byte-for-byte equal to the archived originals, including the original word-order discrepancy. A new timing measurement is not a new blind draw. The raw measurements contain 6,048 time records across seven routes and 144 tasks, each with two passes of three timed rounds. The original and repeated data should be kept separate.

To reproduce the comparison from the extracted archive root, run the command below. It checks the non-time fields of every row against its original and computes the fresh two-pass comparison for the 56 confirmation controls.

```sh
python3 -IB replication/compare.py
```

The main replay validates the archive manifest and checks the mathematics of the original receipts. The large graph generator and its independent checker compile directly with rustc in default mode. Three attempts at a heavier dependency build during replay were killed. These failed compilation attempts were outside the timed solver measurements. The underlying cause was not established. The separate CLUE timing interruption is recorded in ode/evidence/incident.txt. See BANKS.md for fresh build and resource details.
