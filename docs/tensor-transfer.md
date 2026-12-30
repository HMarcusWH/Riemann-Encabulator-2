# From the sixth Zeta route to reusable Encabulator operations

The transferable step is to compare **the same witness, with the same prices and side conditions, on the same scales**. The order of the choices matters. A second result came from asking the Encabulator to fit recurrences to its own work. The original solver spent 806 metered arithmetic operations on a 16-row system that now takes 46.

The [merged-source repeat](../verification/measurements/2026-12-27/README.md#does-the-structured-solver-still-save-work) reproduced the work counts, outputs and negative controls. Sixteen pairs gave a median 2.85× wall-time speedup against the original solver. The measurements below describe the first study.

## Where the work fits

[RE2](../README.md) exposes finite exact calculations through a dependency-free Rust core, six numeric profiles and companion tools. Discovery proposes witnesses. Replay starts from the original question and verifies the witness independently. A portable case records the question, the permitted assumptions and which conclusions survived replay. The general theorems and their assumptions have a separate Lean check.

The [alpha.8 comparison crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.8) is **2.0.0-alpha.8**. Its archive SHA-256 is `53a8fa43163dbfee36511acf99620cde9c6116b069f03abc79c6a853c849e8b8`. Cargo records [d15cdbb](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4) as the source. Its core `src/` matches [the comparison checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d5c6fc410671c50657682a88e606fdebc527e5db). The original transfer work left the 202 core contracts unchanged. The later [solver extension](SOLVER_ZETA.md) checks common witnesses, arithmetic ancestry and finite energy experiments separately.

| Input | Reusable operation | Evidence and scope |
| --- | --- | --- |
| [Sixth Zeta-23 route](sixth-route-investigation.md) | Fix the budget, obtain a cap, request a larger gain and join the cutoffs. | [Five Lean theorems and five controls](../companions/discovery/gain-lean/README.md) cover the abstract comparison and triangular substitution. The Zeta-23 arithmetic suppliers remain upstream. |
| A polynomial model on an integer progression | [`gain_exclusion`](../companions/discovery/examples/gain-exclusion.json) verifies an entire tail by exact Newton coefficients. | Gain exceeds a specified cap there. Excluding excess still requires the cap implication for that model. |
| Several demands on a single choice of lifts | [`simultaneous_lifts`](../companions/discovery/examples/simultaneous-lifts.json) selects one option per cell for every scenario, including [closed interval bands](../companions/discovery/examples/interval-lifts.json). | Either an exact common choice or exhaustive rejection over the supplied options. |
| [Beilinson–Soulé flags and matrix pairs](beilinson-soule-investigation.md) | [`flag_descent`](../verification/check_flag_descent.py) compiles both ranks into one sparse rational system. Relative image checks retain the signed square constraints. | A filling or a dual separator in the supplied chamber dictionary. All 136 box patterns have full coverage. Geometric identifications remain premises. |
| An exponential times a polynomial | [`divided_power::primitive` and `check_primitive`](../profiles/arbitrary-precision/src/divided_power.rs) solve and replay $P'-kP=F$ over the rationals. | Linear arithmetic in coefficient count, with explicit bit and work limits. The rate must be nonzero. |
| Batches of relation columns | [Selected back substitution and sparse pivots](linear-performance-study.md) keep full pivot selection and recover only requested columns. | Seven native workloads gave 1.65–3.52× speedups with byte-identical certificates and unchanged logical charges. |

## How to reuse the proof workflow

1. **Start from the terminal statement and work backwards.** Separate the failure detector, scale selection, upper estimate, constructive lower estimate and final comparison. Pin each source. Check whether a claimed input already assumes the conclusion. In Zeta-23 the tensor route gives RH and then zero displacement and the S5 consequences. Feeding those consequences back into the same route would close a circle.
2. **Freeze the parameters before comparing.** For the same prices choose an admissibility budget $C$, obtain the cap $B(C)$, then request $B(C)+1$. Apply both statements beyond their maximum cutoff. A witness on all even scales and excess on all odd scales can each occur arbitrarily late without ever meeting.
3. **Compile the real obligations.** A lift chosen separately for each test can hide a conflict. A filling chosen without exterior rows can create a false success. Carry every demand into one problem, including the zero rows that enforce cancellation. Keep analytical estimates, geometric comparisons and completeness assumptions explicit.
4. **Try to break the transfer.** Change the goal, sign or price, delete a simplex, test an isolated endpoint, or demand an earlier cutoff. A negative result needs a separating witness or exhaustive coverage. A timeout or size refusal leaves the search open.
5. **Replay and only then optimize.** Compare certificate contents and the result against the original goal. Fit a law to work on training data, test on held-out sizes, derive the formula from the loops, and benchmark the entire checked operation. Keep the general fallback.

The [source trace](sixth-route-investigation.md) distinguishes six terminal compositions and two arithmetic lineages. This study audited the stored Lean record for the sixth, rebuilt nine finite evidence files, matched 45 archived certificates and rejected all 45 altered goals. It did not recompile the full RH endpoint. The separate final-moment implication still needs its uniform expansion estimate. In the [elliptic application](beilinson-soule-investigation.md), a growing logarithmic lower bound can coexist with the available polynomial upper bound. Reusing the comparison exposes exactly which improvement would be needed.

## Run the three cases

Run from the root of this checkout. Only Python's standard library is needed for the case commands. The [plan](../qa/integration/tensor-transfer/plan.json) asks for three independent results. The [expected statement](../qa/integration/tensor-transfer/expected.json) fixes the goal digests and allowed premises separately.

```sh
d=qa/integration/tensor-transfer
case_dir=$(mktemp -d)/case
python3 -IB companions/discovery/research_case.py pack --plan "$d/plan.json" --out "$case_dir"
python3 -IB companions/discovery/research_case.py check --case "$case_dir" --expect "$d/expected.json"
python3 -IB verification/test_tensor_transfer.py
python3 -IB verification/test_flag_descent.py
cargo test --locked --manifest-path profiles/arbitrary-precision/Cargo.toml --test divided_power
```

Expect `lifts` established with choices `[1, 1]`, `gain` conditional from odd scale 7 and `flags` conditional with support 2. Removing the allowed cap premise makes `gain` unresolved. The [MCP case interface](../companions/discovery/CASES.md#replay-through-mcp) exposes the same three adapters through `case_adapters`, `case_propose` and `case_replay`. These transfers brought the catalogue to 41 adapters with 19 direct proposals. The current catalogue includes 57 solver adapters, a generic shtuka adapter and a trace recurrence adapter, bringing the total to 100.

This fixture tests replay, so the three objectives are `unspecified` and `objectives.complete` is false. To require a particular scope and conclusion, follow the [reviewer example](../companions/discovery/CASES.md#decide-what-the-calculation-must-establish). The [installed demonstration](research-continuity.md#reproduce-the-handoff) carries a separate objective through transfer and a change of initial state.

### Model limits

- **Gain.** Use ascending polynomials of degree at most eight, integral lane coefficients and one to eight admissibility slacks. Use reduced rational strings such as `"-1/2"`. On $s=o+hi$ with positive stride, prove $n-1\ge0$, $J-H-\mathrm{charge}-(B+\epsilon)n\ge0$ and all slacks nonnegative, with $\epsilon>0$. The proposer searches starting indices through $10^{12}$. The checker reconstructs each polynomial from $d+1$ points on this progression. A successful certificate covers all subsequent integer indices.
- **Lifts.** At most 32 cells, eight options per cell and 32 scenarios. An interval option is a sum of at most eight weighted closed intervals inside a rational band. With at most 16 distinct cuts across all options, testing each cut and each intervening midpoint is exact, even for signed contributions and singletons. The search visits at most 20,000 stack entries. A negative answer is accepted only after independent enumeration of at most 4,096 assignments.
- **Flags.** The [input contract and limits](beilinson-soule-investigation.md#how-to-run-the-test) distinguish a small optional solver from replay of a supplied certificate. The five-cube control needs all 120 simplices. Removing one produces a separator.

### How much search is needed?

**Gain.** Start at the first progression index with an available cap. Each forward difference at the next index equals its current value plus the next higher difference, taking zero above the degree. Once all differences are nonnegative, they stay nonnegative. This justifies doubling and bisection. The proposer keeps the successful endpoint, including its witness.

**Lifts.** Subtract each single-option contribution from every relevant threshold before search. Reinsert its original index when returning a positive witness. The reduced tree has $N$ leaves for $N$ assignments and at least two children per internal node. Thus it has at most $2N-1$ nodes. Even the largest problem eligible for exhaustive negative replay needs at most 8,191 visits, below the 20,000-visit cap. Larger searches can still return open.

The checker enumerates original assignments independently. It multiplies all rational entries by one positive common denominator, limited to 1,024 bits, before summing integers. This preserves strict failure at a scenario and equality at its threshold. See the [paired measurements](../verification/end-to-end-audit.md#paired-measurements) and [boundary tests](../verification/test_tensor_transfer.py).

## How the Encabulator found a shortcut in its own solver

The [self-study](../qa/integration/tensor-transfer/self_study.py) feeds the exact arithmetic meter and the solution entries back into `recurrence_route` using its Hankel method. For $k=1,\ldots,12$, the last unit vector is the right side, the diagonal is $-k$ and the superdiagonal is 1. The first ten coefficients suggest $x_{i+1}=kx_i$. The remaining six confirm it. The equation itself gives the general backward step $x_i=(x_{i+1}-b_i)/k$ with a zero boundary.

The first ten work counts at dimensions 3–12 give the following fits. All twelve further dimensions 13–24 agreed for each rate. The formulas also follow by counting arithmetic calls on this input family.

| Solver | Fitted recurrence coefficients | Work for $n\ge3$ | At $n=16$ |
| --- | --- | --- | ---: |
| Original Levinson | $(-1,3,-3,1)$ | $3n^2+3n-10$ | 806 |
| One-sided substitution | $(1,-2,1)$ | $3n-2$ | 46 |

The old loop starts with three divisions. Each nonfinal border of size $j$ costs $6j+10$ calls, and the last costs $2(n-1)+3$. Substitution uses one division and then three operations per row. The [fast path](../companions/discovery/strategy/displacement.py) also handles lower bidiagonals and signed right sides. It retains the old route under narrow bit limits. Dense matrix parsing and independent structure checks remain quadratic. The Rust coefficient API avoids that dense input entirely.

For a fresh comparison with a trusted baseline checkout, run the following in a Git clone containing the baseline commit. Choose an available CPU or omit `taskset`.

```sh
base=$(mktemp -d)
git archive d5c6fc410671c50657682a88e606fdebc527e5db | tar -x -C "$base"
taskset -c 4 python3 -IB qa/integration/tensor-transfer/self_study.py --base "$base" --pairs 16
```

The [16 alternating pairs](../qa/integration/tensor-transfer/paired.json) on Linux x86-64, AMD EPYC 9V74, CPython 3.12.16 used one warm-up per process. Each timed batch solves all twelve 16-row systems and independently admits their certificates. It excludes process startup, input generation and recurrence fitting. The baseline and candidate produced identical digests for certificates, replayed results and verification metrics.

The median paired elapsed speedup was **2.90×**, with 15 of 16 faster and a range of 0.77–10.71× on a shared host. The median paired CPU ratio was 2.90×. The two separate elapsed medians were 165.97 and 54.23 ms. Their ratio differs from the median of the paired ratios. The change includes the arithmetic shortcut and faster handling of canonical zeroes and ones during parsing and independent replay. These are measurements of this workload only.
