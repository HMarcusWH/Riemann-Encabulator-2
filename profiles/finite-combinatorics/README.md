# Finite combinatorics companion

This S13 preview implements the sorted threshold determinant and bounded exact sphere counts and enumeration. It uses no heap, floating-point arithmetic, or external dependencies. The threshold determinant reuses the local finite core's rational ordering. The sphere count table and enumeration buffer belong to the caller.

For the published `2.0.0-alpha.2`, add this crates.io dependency to your application's `[dependencies]` table. The Rust library name is `riemann_encabulator_finite_combinatorics`.

```toml
riemann-encabulator-2-finite-combinatorics = "=2.0.0-alpha.2"
```

The integrated `main` checkout contains the `2.0.0-alpha.3` candidate. The source-test commands below exercise the revision you have checked out.

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md).

```bash
cargo +1.85.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --release
```

`threshold_determinant` returns the determinant of `[1_(y_j < x_i)]` for equal-length, nonincreasing lists by checking the strict/weak interlacing inequalities. It uses a linear number of comparisons and returns one for empty lists. Independent tests compare it with explicit determinants, including equal coordinates.

`SpherePlan` uses an integer box `[0,M-1]^n` and cyclic group `Z/D` with `D >= (LM)^n`. It checks positive parameters and bounds the count width, table size and transition work before writing. `construct` counts all norm buckets by the recurrence `N_(k+1)(s) = sum_(j=0)^(M-1) N_k(s-j²)`. `verify_counts` checks every submitted cell with the backward recurrence. Both select the largest bucket, taking the smallest norm on ties. The table uses `(n+1)(S+1)` entries for `S = n(M-1)²` and at most `n M (S+1)` transition checks. All counts are bounded by `M^n` and must fit `u128` and the caller's bit budget.

Each rank in the selected bucket can be enumerated independently in at most `n M` transition checks. For each prefix, the exact suffix counts partition all remaining ranks by the next digit. The returned digits have the selected squared norm and produce a distinct base-`LM` encoding below `D`. For `0 < i < j <= L`, a relation `j(v-u) = i(w-u)` among the encodings modulo `D` implies the corresponding relation digit by digit. Both nonnegative sides of the rearranged relation lie below `(LM)^n` and no digit carries. The three vectors lie on the same sphere, so strict convexity then forces equality. The number of ranks can be exponential, with caller control over how many to enumerate.

This package covers the finite S13 threshold and sphere foundations in build specification v1.8 §13.6. Source admission and qualified profile release remain open. The continuous cyclic-volume and finite-group positive-type results remain deferred under that scope.

## Independent S13 replay

The independent Python reference evaluates every submitted threshold
example by the Leibniz determinant formula at 1,476 sorted rational pairs,
including the empty pair and equality boundaries. For the 32 sphere
instances it enumerates every prefix box to compute the full table and
enumerates the chosen bucket in lexicographic order. The fixtures bind
both the complete count table and every selected member's encoding. The
Rust integration tests compare both public constructors and the count
table verifier with those fixture bytes.

```bash
python3 -B verification/s13_reference.py --check
python3 -B -O verification/s13_reference.py --check
cargo +1.85.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --test s13_reference
cargo +1.85.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --release --test s13_reference
```

The existing profile tests separately cover ordering and dimensions,
mutation-free short scratch, exact budget limits, rejected forged table
cells, and rejected out-of-range ranks. The fixture corpus supplies
finite technical replay for the bounded companion. Profile selection and
independent qualification are recorded separately.
