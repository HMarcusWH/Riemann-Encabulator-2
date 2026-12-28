# Finite elliptic and symbol equations

Use these routes to ask what a **particular** family of functions, grids or bases can generate. The solver constructs the signed rows from each source. A single coefficient for each allowed column must satisfy every selected equation, including rows where the target is zero.

A successful membership check gives a rational vector. Failure of membership gives a separating functional on the same row set. Neither outcome proves a statement about all elliptic inputs. The finite preparation below starts with a signed grid chain. A comparison from a group cycle with a twist, the general terminal quotient and class vanishing remain separate mathematical questions.

## Reproduce the pinned calculations

From the repository root, with Cargo dependencies available, use a release build for the large flag test.

```sh
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-solver
cargo test --locked --release --manifest-path companions/solver/Cargo.toml --test elliptic
python3 -IB companions/solver/tests/elliptic_replay.py \
  "${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
python3 -IB companions/solver/tests/test_elliptic.py \
  "${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
```

The replay script makes public CLI requests and checks the answers with the [independent Python interpreter](../verification/check_solver_elliptic.py). Its [reference digests](../companions/solver/tests/elliptic_references.json) pin the sparse matrix, the ordered labels and the right-hand side. Every run checks rejection of an empty vector and of evidence reused with a changed pivot label. No upstream scripts, remote services or matrix files are required at runtime.

| Regression | What changes | Checked outcome |
|---|---|---|
| Four strict grids and four tied grids | Keep only highest rows, restore all rows with the same target, then change the target to the full induced chain | In each family the projected and induced cases succeed. The zero extension fails. |
| Twenty grids | One order-six subtraction, then both-plane projection | A single vector solves all 2,040 rows, including 360 exterior rows. The example also has zero raw residual. |
| Twenty deletions | Remove each of the 20 allowed columns in turn while preserving the original target | Every deletion fails. |
| Three incoming bases | Retain all 9,600 flags and 10,800 entries over 72 child determinants | The solution is `(1, −3, 2)`. All three single deletions fail. |
| Changed private targets | Force `(1, −3, 3)` on 9,000 private rows and zero on shared rows | The private equations succeed. With all 600 shared rows included, the sum of rows 0, 25, 26 and 27 vanishes on all columns and gives one on the target. |

Together these tests cover 27 grid systems and six flag systems. There are seven solutions and 26 obstructions. The [Rust tests](../companions/solver/tests/elliptic.rs) also cover sign reversal, singular inputs, invalid places, modified evidence and an enlarged column list.

The original grid calculations are from [Beilinson–Soulé #53](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/f9dcc522713d5860de85365023b1b5176b46bc91/roadmap). The [#56 checkout](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/d155398c7563dec22581098e3346fc12f9fbb527/roadmap) supplies the common source data and terminal bases. To independently regenerate the nine [example goals](../companions/solver/examples/elliptic), set `BS56` to a trusted, clean checkout of that revision. This optional step executes code from that checkout.

```sh
tmp=$(mktemp -d)
python3 -IB companions/solver/tests/elliptic_sources.py "$BS56" "$tmp/generated"
diff -r companions/solver/examples/elliptic "$tmp/generated"
```

### Recheck two older workflows

The optional [legacy controls](../companions/solver/tests/elliptic_controls.py) use the same pinned checkout. These computations keep the higher-pole examples separate from order-six grids. The upstream `odd_star` script runs its full prefix checks and generates order-15 words. RE2 solves the corresponding finite system through `relation.member`. The adapter substitutes the answer into all 1,800 target and 360 exterior rows for 21 columns. It also checks a deletion and the opposite complementary sign. The separate upstream trace-fibre script checks 506 covered of 506 requested and an abstract defect of two.

```sh
python3 -IB companions/solver/tests/elliptic_controls.py "$BS56" "${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
```

## Submit a goal

Each example is the `goal` field of a solver request. Choose `finite_dictionary` for membership or `finite_equation` for a single calculation. To ask for a decision, use `{"decided":true}`. To require a filling, use `{"member":true}`. A verified separator answers the first question and leaves the second objective unmet.

This complete request checks the five-term relation for `2` and `3` and tests good reduction at two primes.

```json
{
  "goal": {
    "format": "encabulator/solver-goal-v1",
    "kind": "symbols.relation",
    "method": "symbol_templates",
    "weight": 2,
    "tuples": [["2", "3"]],
    "columns": [0],
    "target": [["2", 1], ["3", -1], ["3/2", 1], ["3/4", -1], ["1/2", 1]],
    "places": [7, 11]
  },
  "mode": "auto",
  "limits": {"construct_work": 10000000, "replay_work": 100000, "max_attempts": 1, "max_bits": 1024},
  "objective": {"scope": "finite_dictionary", "conclusion": {"member": true}, "allowed_assumptions": []}
}
```

The [Rust provider](../companions/solver/src/elliptic.rs) accepts only the following source shapes. All goal fields are required unless described as optional. Indices start at zero.

| Kind | Method | Data and result |
|---|---|---|
| `array.signed` | `marked_minor_faces` | One `frames` entry. Return the signed image of all 30 ordered projection and deletion pairs. |
| `array.pool` | `compatible_pool` | `frames`, `weights`, `columns`, `rows` and `target_rows`. Test membership with the two filters below. |
| `curve.project` | `both_planes` | Eight functions in `matrix`, a row-major two-by-four array. Return height, field test and both dimensions of constant vectors. Optional `points` request divisor orders. |
| `symbols.relation` | `symbol_templates` | `weight`, `tuples`, `columns`, `target` and optional `places`. Test rational dictionary membership. |
| `elliptic.repair` | `prepared_signed_grid` | Pool fields with `rows="sigma"`, `target_rows="lower"` and optional `preparation`. Return the projected decision. A solution also reports whether it solves the raw signed equation. |
| `elliptic.repair` | `separator_enlargement` | Pool fields. Require initial failure. Score every omitted column against the checked dual, add the omitted columns and solve again. |
| `elliptic.block_image` | `order_six_blocks` | `frames` and `weights`. Restore triangular corrections and check all order-six rows. |
| `elliptic.terminal_member` | `terminal_comparison` | `pivot` and 30 `lifts` in lexicographic ordered-pair order. Compare signed twenty-grid and negative child contributions before involutions. |
| `elliptic.terminal_member` | `joint_terminal_flags` | `sources` in place of `frames`, plus the four other pool fields. Compare complete signed flags or their explicitly restricted private rows. |

### Data and arithmetic

Functions on $y^2=x^3+17$ use `[P,Q]` for $P(x)+yQ(x)$. Each polynomial is a list of canonical decimal integer strings in ascending powers. The empty list represents zero. For example, `[["2","1"],["3"]]` is $2+x+3y$. The older $x^2=y^3+17$ convention interchanges the coordinates. Source functions have pole order at most seven at infinity, with orders two and three for $x$ and $y$. Numeric source coefficients are limited to 120 bits. Stored polynomial coordinates and normalized flags have a 4,096-bit ceiling. The request width may lower these bounds. Arithmetic temporaries use arbitrary precision.

A frame is `[h,X00,X01,...,X22]`. The monic function $h$ has order six. The solver computes every triple minor of $[hI\mid X]$ and divides twice by $h$ in the affine coordinate ring. Unique primitive labels, nonzero minors, simple zeros and disjoint incident divisors are required. Reduction modulo 2,147,483,647 supplies sufficient open-condition witnesses. Failure of that test stops the calculation, even if a different prime might work. Projective row labels retain the primitive functions, ordered by the incident triples at the four slots. The signed sum uses $(1-\iota)(1-*)dD$, four times the rational projector applied to $dD$. The solver verifies reversed complementary pairs, both outgoing boundaries and both signs before filtering.

`weights` gives one signed integer per supplied source. The target starts as the combination of all source images with those weights. `columns` selects a nonempty increasing sublist for the unknowns. Thus a source can occur only in the target. For grids, `rows` is `all`, `top` (height six) or `sigma`. The target filter is `all`, `top` or `lower`. The sigma filter retains height at least five, full function field, no constant in the row plane and no constant in the kernel plane. A gcd of pole orders equal to one witnesses the full field. Pure $x$ labels witness a proper subfield. Other unresolved inputs require additional evidence. The two constant-vector tests solve different equations on the signed minor matrix.

For `both_planes`, `points` may list up to 32 distinct integral affine points, for example `[["2","5"],["2","-5"]]`. The solver checks the equation at each point. It gives each minor’s order there in lexicographic slot-pair order and reports `unaccounted_degree` after removing those zeros. Rust uses the quadratic norm after stripping any common power of the local parameter. Python lifts a Taylor series independently. Positive residual degree means some zeros remain unlisted.

The prepared route checks that the original signed target has height at most five and is nonempty. Optional `preparation` contains two weight lists, `source` and `subtract`. Their difference must equal `weights`. The original source must have order-six faces and their entire contribution must disappear after subtraction. The proof records both images, the target before projection, the number of excluded terms and the raw residual when a projected solution exists. The triangular route instead expands each admissible smaller set of highest labels at its own least pivot. It checks the resulting shears and records all signed corrections. Only a zero high part certifies a kernel vector. Auxiliary grids can enlarge the family.

For terminal flags a source is `[h,v0,...,v5]`. Exact residue products give the dual basis and order-five lifts. Unit and pair-rank tests are checked on both child lists. Each of 30 children contributes 120 signed flags. The insertion signs of 720 incoming permutations are checked in all five positions. The row key retains the determinant and the Plücker coordinates of the three proper subspaces. Both filters accept `all` or `private`. Private means the row appears in exactly one supplied column before deletion. The other terminal route checks all 900 signed rows of the explicit comparison. These computations use specified representatives, without asserting a general equivalence of quotient presentations.

For symbols, supply two rational strings at weight two or three at weight three. Each tuple generates a five-term or 22-term relation. `target` pairs a rational symbol with a nonzero signed multiplicity. Reduced fractions use positive denominators and omit `/1`. Letters equal to zero or one are forbidden. Optional `places` lists up to 16 ascending primes at most 65,521. Every resulting letter must stay finite and distinct from zero and one there. Modular images are diagnostics. The solver substitutes over the rationals.

### Reading a separator

`proof.initial.vector` is sparse. For a solution it indexes the allowed column list. For a separator it indexes the full sorted row union. `conflict` pairs every nonzero dual entry with its row index, label digest, signed matrix row and target. Multiplying out must give zero on each allowed column and a nonzero target pairing. The elimination step may collapse equal augmented rows, then extends the dual by zero and checks all original rows.

In `separator_enlargement` the row union already contains all candidate labels. The initial dual therefore includes zero entries on unseen rows. `priorities` lists signed pairings sorted by decreasing absolute value, with source index breaking ties. The solver retains zero-score candidates as well, since these can cancel newly introduced rows. `expanded` is an independently checked leaf for the full enlarged pool on the original target.

The fixed limits are 32 frames, 256 triangular expansion terms, six incoming bases, 64 symbol tuples, 1,024 symbol target terms and multiplicities of absolute value at most one million. Rational symbol inputs have a 512-bit ceiling. Sparse witnesses have at most 1,024 nonzero entries and at most 16,384 denominator bits in total. Absent geometric witnesses, malformed inputs and resource stops supply no mathematical verdict.



## Scope of the earlier research requests

The [original G1–G15 brief](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/d155398c7563dec22581098e3346fc12f9fbb527/roadmap/ENCABULATOR-GAPS.md) also covers existing RE2 algebra tools and research programs specific to the upstream repository. These nine providers specialize in finite source compilation and exact replay. The scalar dictionaries accept supplied rational parameters at weights two and three. The geometric code uses the specified Weierstrass model and sufficient witnesses. Polynomial alphabet enumeration, general S-unit searches, complex family strata, unrestricted divisor arithmetic, extensions of the coefficient field and general classification theorems require their own inputs and checks. The upstream campaign scripts and private solver adapters remain unchanged.
