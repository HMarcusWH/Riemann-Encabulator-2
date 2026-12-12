# Comparing proof construction on fixed targets

From the repository root, build the standalone verifier and run the six-case
comparison. Supply the executable with its `.exe` suffix on Windows.

```sh
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo +1.85.1 build --release --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
node verification/compare_proof_construction.mjs "$target_dir/release/encabulator-proof-verifier"
```

The command prints a JSON report. It exits unsuccessfully if any result differs
from the expected verdict in the checked-in corpus. The acceptance threshold
is zero unexpected verdicts over all 24 attempts. Timings are observations.
The six fixtures do not set a speed or generalization threshold.

| Route | What a successful check establishes |
| --- | --- |
| Direct | For a signed Gram matrix, expand the integer matrix and check the full quadratic energy at the target witness. For the affine example, check feasibility and minimize the original objective along the one-dimensional feasible line. |
| Manual | Replay the independently authored six-step certificate. Its affine kernel direction and minor selection differ from the planner's choices. |
| Planner | Build one DAG using the deterministic Node constructor, then replay it in native Rust. |
| Provider | Look up previously pinned manual evidence for the original input. The consumer checks the provider against the external goal before passing the proof to the same native verifier. |

Both positive targets, both wrong-value substitutions, a true collinear Gram
frontier case, and the one-unit verification budget appear in every route's
denominator. In the frontier case the matrix has an explicit negative
direction while the canonical independent-vector Gram rule has zero
determinant. The direct evaluator establishes the supplied target. Both
constructors and the frozen provider bank report it unresolved.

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
