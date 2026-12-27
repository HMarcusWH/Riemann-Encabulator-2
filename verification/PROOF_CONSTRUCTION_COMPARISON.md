# Comparing proof construction on fixed targets

From the repository root, build the standalone verifier and run the six-case
comparison. Supply the executable with its `.exe` suffix on Windows.

```sh
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo +1.100.1 build --release --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
node verification/compare_proof_construction.mjs "$target_dir/release/encabulator-proof-verifier"
```

The command prints a JSON report. It exits unsuccessfully if any result differs
from the expected verdict in the checked-in corpus. The acceptance threshold
is zero unexpected verdicts over all 24 attempts. Timings are observations.
The six fixtures do not set a speed or generalization threshold.

| Route | What a successful check establishes |
| --- | --- |
| Direct | For a signed Gram matrix, expand the integer matrix and check the full quadratic energy at the target witness. For the affine example, check feasibility and minimize the original objective along the one-dimensional feasible line. |
| Manual | Replay the separately authored certificate for each input. Its affine kernel direction and minor selection differ from the planner's choices. |
| Planner | Build one DAG using the deterministic Node constructor, then replay it in native Rust. |
| Provider | Look up previously pinned manual evidence for the original input. The consumer checks the provider against the external goal before passing the proof to the same native verifier. |

The six inputs include two ordinary positive targets, two wrong-value
substitutions, a collinear Gram case and a one-unit replay budget. The
historical portable routes left the collinear case open. In this checkout
the two constructors and the expanded provider bank use the new coordinate
rule. They replay the first unit vector with quadratic value −9 against the
same external goal. The direct evaluator agrees. The original determinant
rule still requires strictly positive determinant. Each portable route now
establishes three targets, rejects both altered targets and exhausts the
one-unit budget. This is a new policy and provider inventory.

Every attempt receives the same input and independently authored target for
its case. Construction runs in a fresh Node process with one attempt and a
10-second wall-clock limit. Each portable proof receives a separate 10-second
native verifier process and its own frozen work budget. The tightly budgeted
case expects actual native work exhaustion. The direct evaluator uses integer
arithmetic on the fixed 2D inputs and produces no portable proof.

The report includes target, input and policy digests, expected and observed
verdicts, checked proof bytes, unique steps, premise edges, and the number of
steps after recursively expanding every reference. Construction timings
measure route execution inside the worker. Native replay timings include
verifier process startup. Worker peak resident memory includes Node startup
and loaded modules. Successful native receipts supply work usage, the
verifier source identity, and the closed registry identity. The comparison
uses the local pinned-provider interface. External OPICA search is a
separate possible producer.

## Source results on 27 December 2026

The [alpha.9 replay](measurements/alpha9/samples/proof.json) reproduced the [PR 58 follow-up](measurements/2026-12-27-followup/parallel.json) and matched all 24 expected outcomes. Across the four routes, 13 attempts established the requested claim, eight rejected a wrong target and three reached the intended native work limit. No wrong target was accepted.

The collinear case accounts for the change in coverage. The [earlier run](measurements/2026-12-27/proof/construction.json) left it unresolved on all three portable routes. Each new proof has five steps, four premise edges and a native replay cost of 37 units. The manual and provider packets are identical at 1,156 bytes. The planner packet is 1,200 bytes. All three establish the same coordinate witness and energy. The [Lean check](measurements/2026-12-27-followup/lean.json) covers the rational coordinate identity and non-PSD implication. Its hypotheses include the matrix and negative entry. Parsing and coordinate selection remain outside that lemma.

## Historical alpha.2 results

On the alpha.2 source at `e4eb516`, all **24 attempts matched their expected verdicts**.
Direct evaluation established four targets and rejected two. Each of the other
three routes established two, rejected two, left the frontier case open and
reported the expected work limit once. No route accepted a wrong target.

## Node proof runtime

The alpha.2 checkout at `e4eb516` passed **240 runtime tests, 2 artifact
tests and 11 spectral discovery tests** with no skips. The spectral suite
included independent Python replay. On the same host, `v2.0.0-alpha.1`
(`488b503`) passed its 217 runtime tests and 2 artifact tests. That tag
predates the spectral discovery suite.

On the [96 linear programs with repeated column directions](../companions/proof-runtime/domains/linear-program.md),
alpha.2 checked 90 certificates within eight solves with column reduction
enabled and 26 with it disabled. At 32 solves the counts were 96 and 51.
These counts compare two modes of the same version on the same inputs.

The [Node comparison](compare_node_proofs.mjs) measures six fixed
dimension-24 problems in one process. Every shared problem produced
byte-identical canonical proofs that both runtimes accepted. Planning
includes the planner's internal verification. The separate replay column
measures `verifyProof` on an in-memory proof against its recorded statement.
Both timings include any internal statement serialization. They exclude
startup and the separate operations that encode and decode a full proof.
The times below are medians of nine batches, expressed per call.

| Problem | Proof bytes | Plan α.1 (ms) | Plan α.2 (ms) | Replay α.1 (ms) | Replay α.2 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spectral shift, dense rational core | 85,107 | 1,260.65 | 1,149.10 | 479.80 | 411.46 |
| Affine quadratic, 10 constraints | 50,728 | 197.14 | 159.20 | 127.28 | 94.77 |
| Positive definite, LDL | 36,224 | 66.94 | 67.19 | 40.14 | 39.31 |
| Positive definite, supplied shifted factor | 29,629 | 24.20 | 16.55 | 27.20 | 10.01 |
| Signed Gram | 25,627 | 10.41 | 8.79 | 6.66 | 5.69 |
| Whole-complement budget, 12 core columns | 41,569 | unavailable | 28.28 | unavailable | 22.06 |

Replay of the supplied shifted factor took **63.2% less time** by the
median of the nine paired time ratios (alpha.2 divided by alpha.1).
It was faster in all nine pairs. The spectral planner illustrates why
the medians alone can mislead. Its alpha.2 median was lower, yet it was
faster in only four pairs. LDL planning also improved in just four pairs.
Timings on this shared host varied substantially across batches.

### Reproduce the Node measurements

Run in Bash from the repository root with the alpha.1 tag and the tested
alpha.2 commit available locally. The [recorded samples](measurements/alpha2/node.json)
give proof sizes, calls per batch, per-call times and medians. Each stage
uses two warm-up batches and nine measured batches. The runtimes alternate
order, starting the measured batches with alpha.2. This run used Node.js
22.24.0 on one logical CPU of a shared AMD EPYC 7763 Linux host and
Python 3.12.16.

```sh
(
set -euo pipefail
baseline=$(mktemp -d)
candidate=$(mktemp -d)
git archive v2.0.0-alpha.1 companions/proof-runtime companions/proof-verifier | tar -xf - -C "$baseline"
git archive e4eb516643ceeae2cd2cce9cced053bfd22baafe | tar -xf - -C "$candidate"
cp verification/compare_node_proofs.mjs "$candidate/verification/"
cd "$candidate"
for root in . "$baseline"
do
  (cd "$root/companions/proof-runtime" && node --test --test-concurrency=1)
  (cd "$root/companions/proof-verifier" && node --test --test-concurrency=1 artifact.test.mjs)
done
(cd companions/discovery && ENCABULATOR_SPECTRAL_PYTHON="$(command -v python3)" node --test --test-concurrency=1 spectral.test.mjs)
node --max-old-space-size=96 verification/compare_node_proofs.mjs "$baseline"
)
```

For this run, `taskset -c 6` pinned Node to one CPU.
`NODE_OPTIONS=--disable-warning=UNDICI-EHPA` suppressed the host's
experimental proxy warning so the CLI test could check for empty
standard error.
