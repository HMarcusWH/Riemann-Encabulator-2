# Riemann Encabulator 2 · Integrated analysis build

Integrated source candidate · 12 December 2026 · 2.0.0-alpha.2

## Run the build

Start from the [current source checkout](docs/END_TO_END.md#1-check-out-the-candidate-and-build-the-core). Use Bash at the repository root and Python 3.12 or later. Substitute `python` for `python3` if needed. The first command audits the analytical fixtures and runs a hidden-rank example with a changed target. The second adds the analytical, discovery and strategy tests. A successful run ends with `Build checks passed`.

~~~sh
python3 -B check_build.py
python3 -B check_build.py --tests
~~~

To compare Python results with the optional native checker, build the dependency-free Rust executable. The explicit target directory keeps the executable path the same even if you have set `CARGO_TARGET_DIR`.

~~~sh
cargo +1.85.1 build --offline --locked --manifest-path companions/analytic-core/Cargo.toml \
  --target-dir companions/analytic-core/target
checker=companions/analytic-core/target/debug/analytic-core
if [ -f "$checker.exe" ]; then checker="$checker.exe"; fi
python3 -B check_build.py --native "$checker"
~~~

To include the installed proof tools on Linux, run the [proof runtime preflight](CONTRIBUTING.md#check-the-proof-tools-and-documentation). Follow [step 2 of the end-to-end guide](docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) to create `$work`, fetch the locked dependencies and test the proof. Then run the first block in step 3 to build the verifier from the Cargo archive and the SDK wheel from its source distribution. Keep the same shell for this combined check.

~~~sh
: "${work:?Run steps 2 and 3 of the end-to-end guide first}"
python3 -B check_build.py --tests --native "$checker" --native-delivery "$work/native"
~~~

## Replay a hidden-rank certificate

The [sample](qa/analysis/samples/29-hidden-rank.goal.json) gives aggregate measurements for a four-dimensional problem. Keep the original question separate from the proposed proof. The proof writer requires a fresh filename.

~~~sh
run_dir=$(mktemp -d)
analysis=companions/discovery/analysis
goal=qa/analysis/samples/29-hidden-rank.goal.json
python3 -B "$analysis/analysis_cli.py" prove "$goal" "$run_dir/fresh.proof.json"
python3 -B "$analysis/analysis_cli.py" verify "$goal" "$run_dir/fresh.proof.json"
~~~

Both reports should say `established`. The first entry in `results` has `feasible` set to `true`, `minimum_rank` equal to 3 and `excluded_through_rank` equal to 2. This is the least rank compatible with the supplied aggregate data. A particular signal can have higher rank.

To reproduce the larger sample, rank and policy studies, run the following command and inspect `$run_dir/new-run/summary.json` alongside the CSV measurements.

~~~sh
python3 -B "$analysis/qualify.py" "$run_dir/new-run"
~~~

The [analytical guide](companions/discovery/analysis/README.md) describes the exact domains, limits and failure modes. The default audit checks the digests of the 31 historical goal, proof and result triplets. It constructs and replays current goals for literal ramp moments, automatic spectral routing and the canonical Weil source. Every covered kind has adverse controls. The build prints the current rule count from the dispatch registry and the executed test counts when using `--tests`. The [coverage manifest](qa/analysis/coverage.json) binds the fixture identities. The [Rust sidecar](companions/analytic-core/README.md) checks the supplied scalar inequality while Python binds the measured inputs. The [earlier build instructions](qa/base/README.md) cover the original Rust core, optional profiles, JS runtime and native verifier.

## What is new in this candidate

The checkout stages **nine Rust packages at 2.0.0-alpha.2**. The previously released version is alpha.1. The source checkout also supplies the Python analysis and discovery tools and the Node proof planner. Only the finite decision and scalar subset described in [analytic-core](companions/analytic-core/README.md) is in the new Rust crate. See [crate preparation](docs/RUST_CRATE_PREPARATION.md) for the offline consumer, archive checks and publication boundary.

The following smoke test uses a new directory for the proof files. It exercises both decisions in the native executable, generates a checked negative result for the Fourier problem and prints a per-node scope report for the sharper spectral bound.

~~~sh
(
set -eu
work=$(mktemp -d)
analysis=companions/discovery/analysis
cargo +1.85.1 build --release --locked --offline --manifest-path companions/analytic-core/Cargo.toml --target-dir "$work/native"
binary="$work/native/release/analytic-core"
if [ -f "$binary.exe" ]; then binary="$binary.exe"; fi
"$binary" signed-comb 8 16
"$binary" signed-comb 8 17
"$binary" hidden-rank 4 1 3 12 84
"$binary" hidden-rank 4 1 3 12 83
printf '%s\n' '{"kind":"signed-comb","spacing_inverse":8,"gap_steps":17,"query":"feasibility/1"}' > "$work/comb.json"
python3 -B "$analysis/analysis_cli.py" prove "$work/comb.json" "$work/comb.proof"
python3 -B "$analysis/analysis_cli.py" verify "$work/comb.json" "$work/comb.proof"
plan="$analysis/examples/graph-weil-sharp.goal.json"
python3 -B "$analysis/proof_graph.py" prove "$plan" "$work/sharp.proof"
python3 -B "$analysis/proof_graph.py" scope "$plan" "$work/sharp.proof"
python3 -B "$analysis/power_windows.py" prove "$work/windows.proof"
python3 -B "$analysis/power_windows.py" verify "$work/windows.proof"
)
~~~

The native answers are `1`, `0`, `3` and `-1` in order. The negative comb proof shows that a degree-30 polynomial would need 33 distinct roots. Its decision is established and its `feasible` field is false. The graph covers one finite matrix. The window report covers two intervals and leaves the uniform tail open.

### Research decisions and experiments

The identifiers follow the December mathematical study. Each link gives the input domain and the evidence required before using the result.

| Study | Feature in this build | Boundary or decision |
| --- | --- | --- |
| E01 | [Positive factor span](companions/discovery/analysis/RANKBOUND.md) | Request `positive_cap: "span-v1"` to check a rational factorization before shrinking the positive-index bound. |
| E02 | [Multiplicity-constrained minimum rank](companions/discovery/analysis/OPTIMALITY.md) | Supply divisibility of individual positive eigenvalue multiplicities as an explicit premise. The general Hermitian reduction remains a written mathematical argument. |
| E03 | [Prime-window audit](companions/discovery/analysis/POWER-WINDOWS.md) and [Weil source](companions/discovery/analysis/WEIL-SOURCE.md) | No infinite conclusion follows from either profile. Formal refinement of the source evaluator remains open. |
| E04 | [Per-node scope report](companions/discovery/analysis/GRAPH.md#inspect-a-checked-claim) | Runtime source dependencies and conditional premises are distinct from an elaborated Lean theorem and its axiom closure. |
| E05 and E08 | [Three-way strategy comparison](companions/discovery/ABLATION.md) | Count ordered attempts and underlying inputs separately. The existing seeds measure regressions. Unseen-family performance remains unmeasured. |
| E06 | [Interval spectral bounds](companions/discovery/analysis/GRAPH.md) | Check positive diagonal weights or enumerate up to 256 sign patterns. The latter has no single portable matrix. |
| E07 | [Shared graph proposals](companions/discovery/analysis/GRAPH.md#evidence-and-reuse) | Count shared nodes separately from persistent hits. Recheck each proof against its own ordered parents. |
| E09 | [Scored polynomial refinement](companions/discovery/strategy/PRODUCT.md) | Optional `refine-scored` can recover a split under a tight map cap at higher work cost. |
| E10 | [Signed Fourier comb](companions/discovery/analysis/COMB.md) | Exact constructions cover all ten feasible inputs. Use `feasibility/1` to obtain the 20 negative decisions. |
| E11 | [Linear program reduction](companions/proof-runtime/domains/linear-program.md) | Verify lifted solutions in the original coordinates. The old search remains available. |
| E12 | [Rational sums of squares](companions/proof-runtime/domains/square-proposal.md) | An optional degree-eight proposal may return no witness. The caller can still supply explicit squares. |
| E13 | [Dyadic Laplace proposals](companions/discovery/analysis/LAPLACE.md) | Exact support checks certify the bounds. Reduced solve counts can come with wider intervals. |
| E14 | [Repeated ordered products](companions/discovery/MOTIFS.md) | The optional study compares repeated motifs with direct and balanced schedules at different reuse counts. |
| E15 | [Modular pencil proposals](companions/discovery/analysis/MODULAR-PENCIL.md) | The existing exact checker validates reconstructed coefficients. Rational fallback remains available. |
| E16 | [Fused Gram kernels](docs/API.md#current-gram-evaluation) | One traversal. Signed-weight, ordered-accumulation and overflow controls run in the [Rust tests](tests/gram_schedule.rs). |
| E17 | [Pivot order comparison](verification/PIVOT_POLICIES.md) | Alternative choices lose some bounded cases. The native pivot order stays unchanged. |

## Analytical composition


The composition extension adds caller-owned analytical graphs, same-target spectral fallback, robust Laplace search and a source-to-spectrum check for the complete nine-dimensional canonical Weil matrix at aperture $49/4$. The check regenerates 18,855 prime-power events, builds 19 channel enclosures, includes the full pole, and proves $2.77429\times10^{-27}<\lambda_{\min}<2.77430\times10^{-27}$ in centered Euclidean coordinates. The rational positive-definiteness child replays under the standard Python and Node checkers. This is a finite computational result. Lean verifies the composition principle and algebraic transport given authenticated entry enclosures. Formal refinement of the source evaluator and the cofinal RH implication remain open. [Proof graph](companions/discovery/analysis/GRAPH.md) · [Source derivations](companions/discovery/analysis/WEIL-SOURCE.md)

The build exposes the analytical leaf requests listed in the coverage manifest, 8 typed graph rules, optional discovery policies and four checked-arithmetic Rust functions. The analytics companion sits beside the earlier exact strategy system. It takes independent requests and proof files, checks source identity, groups shared proofs, and exposes the remaining assumptions in the result. Existing proof-v1 callers keep their original languages. The source package continues the earlier local alpha.2 strategy candidate on the published alpha.1 base.

The most useful new result concerns **what can be known about the rank of a hidden positive matrix when only aggregate information is available**. With dimension $n$, a cap $p$ on the number of positive eigenvalues of $B$, and the three measurements

$$
A\succeq0,\qquad \operatorname{tr}A\le a,\qquad
\operatorname{tr}(A+B)\ge T,\qquad \|A+B\|_F^2\le F,
$$

the candidate calculates the exact minimum possible rank of $A$. It can also prove that the measurements are inconsistent. For $T>0$, the least feasible integer $r$ is the first capacity from $0$ through $n-p$ for which

$$
\min_{0\le x\le\min(a,T)}
\left(\frac{x^2}{r}+\frac{(T-x)^2}{p}\right)\le F .
$$

An empty block can carry only zero trace. An attaining diagonal construction and a separate strict inequality excluding every smaller rank make replay independent of the search. The underlying decomposition uses positive compression on a nonpositive subspace for $B$. The proof covers general finite Hermitian matrices. The executable input is bounded rational data. [Derivation, boundary cases and limitations](companions/discovery/analysis/OPTIMALITY.md)

With $n=4,p=1,a=3,T=12,F=84$, the fixed source lemma certifies zero as a lower bound. Optimizing its common scale certifies two. Optimizing the relative weight certifies three. The diagonal blocks of sizes three and one attain three. Every rank at most two needs at least $85.5$ units of squared Frobenius norm. The strict gap is $1.5$. Changing $F$ to $83$ makes this full set of measurements infeasible. Case 31 treats a dimension of one billion using only scalar inputs and witnesses. There is no billion-dimensional matrix construction in that calculation.

## What the measurements show

The seeded comparison uses three seeds, dimensions 4, 8 and 12 and eight cases per family and dimension per seed. The complete 216 rows include input digests, times and certificate sizes. The first comparison column counts improvements over the source inequality after its common scale was already optimized.

| Family | Stronger rank guarantee | Aggregate minimum equals actual factor rank | Median construction + replay | Median direct factor rank |
|---|---:|---:|---:|---:|
| Orthogonal separated factors | 51 / 72 | 72 / 72 | 1.129 ms | 0.092 ms |
| Mixed signed factors | 15 / 72 | 1 / 72 | 1.595 ms | 0.098 ms |
| Complete cancellation | 0 / 72 | 0 / 72 | 1.068 ms | 0.103 ms |

Direct elimination was faster when the factor rows were available. It answers the rank of that specific signal. The new optimum answers what every pair with the stated aggregate data must satisfy. The large discrepancy on mixed data shows how much information the measurement model loses. Complete cancellation lets even a nonzero signal share all the bounds with the zero pair. Tightening the certificate beyond the optimum requires stronger source information.

These are local exploratory timings on small inputs and test families selected to expose boundary behavior. The repeated inputs and seeded examples are regression data. The work establishes neither a speed ranking for general mathematics nor an AI research productivity comparison. [Raw rank rows](qa/analysis/rank.csv) · [Per-case costs and Python allocation peaks](qa/analysis/samples.csv) · [Policy controls](qa/analysis/policies.csv)

## Integration across the research programme

| Roadmap item | Working capability | Remaining mathematical or engineering boundary |
|---|---|---|
| EA01 | Rational-order power energies, literal prime-ramp energies through integer endpoint 125 and checked finite first-moment transport | Weighted character centering, general real-order integration, asymptotic and cofinal transfer |
| EA02 | Complete compact interval inertia for bounded rational polynomial matrices, algebraic transitions, zero-contact orders, fixed-metric block discovery, verified cover and restriction, joint residual and successive compression | Arbitrary moving frames, full crossing labels and continuous operator families beyond the declared classes |
| EA03 | Complex Gaussian-rational confluent jets, sharp delayed projection and robust primal–dual bounds | General complex node boxes and analytic-source conversion |
| EA04 | Full verified source enclosure and exact spectral transport at aperture 49/4, plus conditional directional bounds for supplied channels | General apertures, Lean refinement of the source evaluator and cofinal positivity |
| EA05 | Closed-form construction, degree obstructions and cyclotomic replay at periods 16 and 64 | The real-line Poisson and signed-mass implication is recorded separately as conditional. Arbitrary continuous signed measures remain open |
| EA06 | Rational Schur response germs and reciprocal-exponential ray sign or exact cancellation certificates | General meromorphic symbolic quotients and whole complex region zero counts |
| EA07 | Causal exponential Volterra trials, exact error and two independent upper bounds, observable lower witnesses | General infinite kernels and convergence outside the admitted model |
| EA08 | Caller-owned targets, bounded proof graph, typed edges, inherited assumptions, checked persistent reuse and Lean composition principles | Full executable refinement and distributed admission |

On one dense pencil a verified rational metric decomposition exposes three scalar sectors. A second pencil reuses one sector certificate twice. The mixed-sign comb now uses an explicit endpoint polynomial for each period. Its verifier retains the 2,048-bit coefficient ceiling and rejects invalid gap or sign evidence. The adaptive nonlinear policy found the late interaction with two coefficients on each of three related controls. The fixed six-coefficient prefix left all three open. The final full-field verifier checks both paths.

~~~text
python -B companions/discovery/strategy_cli.py companions/discovery/strategy/examples/late-coupling.json --policy refine
~~~

## Research sources and attribution

The August 2026 Anthropic zeta paper supplies the rank–trace starting point. Its coefficient parameter already allows a common rescaling, which the comparison includes. The Zeta23 Lean source explicitly records the provenance. The relative weighting, independent scalar optimum and constructive opposing witnesses in this build have separate derivations. Related public work includes a stability refinement of the trace inequality. No historical priority is claimed. [Paper, Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf) · [Zeta23 RankTrace](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean) · [Related stability work](https://github.com/learademacher/ai-refines-ai-zeta-bound/blob/main/paper/riemann.tex)

Google DeepMind’s AlphaEvolve and AlphaProof Nexus research motivates bounded search with explicit evaluation, calibration and strong simpler baselines. The new refinement policy uses an exact counterexample to choose the next Jacobian coefficient. The comb verifier independently expands the proposed coefficients. These are deterministic implementations. The build does not invoke external AI models. [AlphaEvolve, May 2026](https://deepmind.google/blog/alphaevolve-impact/) · [AlphaProof Nexus, May 2026](https://arxiv.org/abs/2605.22763)

The November 23 DeepMind work on formalized algorithm search uses verified results shared across teams. Meta's AutoformBot and the Prove2Me work emphasize task dependencies and theorem statements. Those ideas inform the use of identical-goal proof sharing, independently checked children and theorem commitments. The earlier proof DAG architecture already supplied part of this functionality. The November work is a reference for verification practice and contributes no quantum algorithm to this package. [DeepMind, 23 November](https://deepmind.google/blog/finding-faster-quantum-algorithms-with-agents-and-formal-verification/) · [AutoformBot](https://ai.meta.com/research/publications/autoformbot-formalizing-mathematics-at-scale/) · [Prove2Me](https://arxiv.org/abs/2608.28433)

The OpenAI mathematics repository practice of publishing formalizations with information about attempts and compute motivates the separate evidence and timing files. Anthropic's Fermat formalization motivates explicit intermediate theorem types and axiom closure checks. Reports of other large formalizations were reviewed for workflow ideas. None grants automatic proof authority to the local checker or changes the project’s mathematical admission status. [OpenAI, 6 October](https://openai.com/index/sharing-ai-progress-in-mathematics/) · [Anthropic, 4 September](https://www.anthropic.com/research/formalizing-fermats-last-theorem)

## Earlier verification record

These counts describe the earlier integrated snapshot. The current build prints its actual regression counts. The expanded release checks also test the new profiles and both installed Rust binaries.

| Check | Result |
|---|---|
| Analytical CLI | 31 receipts replayed, including 29 established primary results and two conditional Weil directions. Each sample also rejected an unknown field |
| Python | 50 analytical tests passed in ordinary and optimized modes. 65 inherited and updated discovery/strategy tests passed |
| Lean | 11 new general theorems compiled with fatal warnings and passed stock leanchecker replay. The previous ten strategy statements received an archived evidence audit |
| Rust | 362 core, 93 optional-profile, six proof-verifier, four discovery-helper and four new scalar tests passed |
| Native agreement | 48 trace-rank and 48 scalar-compression cross-checks plus three typed refusal checks passed. Existing verifier replay established 25 portable proofs and rejected 19 controls |
| Node | 217 runtime, two artifact and ten spectral tests passed |
| Previous strategy suite | 51 earlier answers recomputed against the independent oracle with 51 altered witnesses rejected |

The original test-discovery invocation for the Python strategy suite lost package-relative imports. The packaged check uses fully qualified module names. A preliminary Lean receipt copy was taken before the final kernel replay completed. The completed receipts were copied again and all three new module audits passed. Native cross-runtime tests establish agreement on the tested instances. The formal modules cover mathematical principles and scalar inequalities, including zero capacities. The complete matrix-to-scalar reduction, source integrations and executable checker refinement remain outside those general Lean proofs. [Analytical proof audit](companions/discovery/analysis/formal/README.md) · [Optimization proof audit](companions/discovery/analysis/optimality-lean/README.md) · [Inherited suite](qa/base/README.md)

## Provenance and outstanding work

| Source | Git commit | Git tree |
|---|---|---|
| [Encabulator 2](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) | 488b503371d1d573824d6c4b9493afd468dec7fa | 24cbf774bccb938875b2f7c09977b2480762d5e1 |
| [Zeta23](https://github.com/HMarcusWH/zeta-23-lean/tree/f6471f0e2027e2aaaca1315e0768826ee01e5840) | f6471f0e2027e2aaaca1315e0768826ee01e5840 | 89aef9e06243f00bd8c904f26c28a6906a3539d9 |

The build also uses the preceding local Strategy source archive with SHA-256 4908f6ea01784c6ae17971deaf8c7cfa150a12f0a84a9ec27fec78bd3d5474b9. The 202 upstream contract rows and package versions describe the original alpha.1 release. Analytical rules have their own explicit dispatch and documentation. The original proof runtime and verifier retain their registered theorem inventory. Existing earlier studies and dormant research branches provide context only.

The alpha.2 candidate uses the active Serde 1.0.230 family for the proof verifier. The analytical integration workflow runs on Windows, Linux and macOS. Publication requires a separate release decision and current release evidence. [Rust crate preparation](docs/RUST_CRATE_PREPARATION.md)
