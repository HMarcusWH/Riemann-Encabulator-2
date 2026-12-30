# Earlier matched calculations

These separate studies give context to the three new comparisons. The [eight Boardman cases](boardman/README.md) and [external SymPy reconstruction](sympy/README.md) have their own inputs and scopes. Keep their results separate from the new peer panel.

## Recheck the headline examples with no Rust installation

From this anchors directory, using Python 3.12 and a clean, trusted checkout, run

```sh
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git /tmp/re2-source
export RE2="$(cd /tmp/re2-source && pwd)"
git -C "$RE2" checkout --detach 312cd70ce7b1c7e50c802fd6eb198ad41b45606b
python -IBS boardman/review_only.py "$RE2"
```

The three inputs in boardman/target_requests.json came from the earlier RE2-Comparison-Replay.zip. The proofs and six substitutions were generated anew against the pin. The script rechecks the supplied proofs against all three independently retained questions using RE2's Python checker. Two correct refutations have objective_met=false and status=verified. The direct-sum obstruction uses the quotient's Smith invariants. It does not identify the Smith invariants of the original object by fiat. A refused swap only tests binding. The conclusions and witnesses are what test the mathematics.

## Regenerate the RE2 results

With the RE2 Rust toolchain, locked dependencies and Python, build from the same commit, then run

```sh
cargo build --release --locked --manifest-path "$RE2/companions/mcp/native/Cargo.toml" --target-dir /tmp/re2-audit-target --bin encabulator-solver
export SOLVER="$(cd /tmp/re2-audit-target/release && pwd)/encabulator-solver"
python -IBS boardman/targets.py "$RE2" "$SOLVER" > fresh-targets.json
python -IBS boardman/conditions.py "$RE2" "$SOLVER" > fresh-conditions.json
python -IBS boardman/replay.py "$RE2" "$SOLVER" > fresh-observed.json
```

Compare to the corresponding JSON in boardman/. The executable hash is build dependent. The eight Boardman cases use a native checker in a new process. The other seven use a separate invocation of RE2's Python reviewer. The reviewer can share routines, definitions and mistakes with the producer. This is computational evidence. No formal compiler was run for these checks. Assembly, target and membership changes are deliberate controls. The 15 examples were selected to separate mathematical questions, so a pass percentage would be misleading.

## Reproduce the outside computations

On this Linux machine, versions were CPython 3.12.16, SymPy 1.14.0, NumPy 2.3.5, SciPy 1.17.0 and python-flint 0.9.0. In an isolated Python environment install the dependencies and run

```sh
python -m pip install sympy==1.14.0 numpy==2.3.5 scipy==1.17.0 python-flint==0.9.0
python -IB windows.py > fresh-windows.json
python -IB matrix.py > fresh-matrix.json
python -IB bounds.py > fresh-bounds.json
python -IB assembly.py > fresh-assembly.json
python -IB sympy/sharp_moments.py > fresh-result.json
python -IB sympy/component_examples.py > fresh-components.json
```

The paired JSON files and [the SymPy notes](sympy/README.md) describe exactly what was supplied. These are custom implementations informed by the specification. None imports RE2. The mathematical method was chosen by a human or model reading the problem. A reproduction establishes that the computation is available elsewhere with programming. No automated discovery, native one-call equivalent, formal proof or performance comparison follows. FFT errors depend on the machine, library and conditioning of the chosen structured representation. Compare ball containment and integer results before comparing floating error.

### How to check the arguments

* For a shift T with successors 2n+1 and alternating states with weights a,b, the two-step weight is ab. For ab=0 the inverse of I−T terminates after I+T. When ab≠0 a basis vector forces an infinite ray at indices 2ʲ(n+1)−1, impossible on a direct sum over the integers. On a product each coordinate has finitely many predecessors, so the coefficientwise inverse always makes sense. The two-state matrix in assembly.py checks the cycle weights. The support argument here supplies the infinite step. For B07 the unit-length constant-function integral is a² and the second test is a²≤1 on the same pair.
* For the 2-by-2 block [[1,1],[1,3]], unimodular elimination gives diag(1,2). Hence the second component minus the first must be even. This verifies the arithmetic in the independent-block test. It does not supply the filtered equivalence or Boardman transport. The larger three-target example is a different matrix.
* For the six-moment case set dν=dμ/(8−x), u₀=S/8 and uⱼ₊₁=8uⱼ−mⱼ. Then (uᵢ₊ⱼ) for i,j=0,…,3 and (5uᵢ₊ⱼ₊₁−uᵢ₊ⱼ₊₂) for i,j=0,…,2 are positive semidefinite by integrating squares against ν and x(5−x)ν. The two determinants in bounds.json give necessary bounds. The extremal measures constructed in sympy/sharp_moments.py establish attainment. Both methods use SymPy.
* windows.py computes r² to r³ using a fresh prime-power sieve, the supplied primitive and concavity on the cells. Endpoint chords and tangents detect signs. Unresolved cells are subdivided or charged a full enclosure. It checks the scale for every r from 2 through 332 and the energies only at 28 and 307. The legacy test can turn false again after its first hit.
* matrix.py chooses ψᵢ=i³+3i, diagonal 3i²+4, and off-diagonal (ψᵢ−ψⱼ)/(i−j). An integer formula tests every row. The same action is evaluated using two Toeplitz convolutions by the floating and real-ball routes. A kernel reversal provides a negative control. This problem admits much simpler polynomial arithmetic than a general structured operator. Its size alone implies no positivity or speed claim.
