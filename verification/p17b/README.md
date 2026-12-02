# P17b verification prototype

The standalone `no_std` Rust crate uses the pinned package's bounded `Rational`
and borrowed `RationalMatrix`. It checks transpose symmetry and the pivot
restriction before constructing the completion vector. A separate dense scan
checks all original entries against the result. The completion distinguishes
exact ranks zero and one for constant diagonals and records the rank-at-most-two
factorization for other completions. The structured quadratic accepts only a
dense-checked completion.

For order `n`, the constructor uses an exact-length output and the first `n`
caller-owned scratch entries. It stages and checks the entire vector before
writing the output. A nonzero restriction returns the original coordinates and
value of a failed pairing. Arithmetic errors can leave scratch partly written.
The restriction and reconstruction use quadratic scalar work, and the quadratic
form uses linear scalar work. The bounded backend can return arithmetic overflow
even on inputs whose exact rational completion exists.

Run the debug and optimized replay from the repository root.

```sh
python3 -B verification/p17b/verify.py
python3 -B -O verification/p17b/verify.py --toolchain 1.85.0
```

The independent Python oracle contracts the actual pivot probes, recovers the
canonical vector from the diagonal, independently computes rank, and contracts
the original matrix against the supplied vector. The Rust unit controls cover
invalid shape, pivot, candidate vector, scratch capacity and staged arithmetic
failure. This prototype lives in the verification tree.
[Proposed mathematical contract](../../docs/adr/p17b-completion-contract.md)
