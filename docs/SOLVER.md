# Solve a finite question and replay the evidence

[Replay the original 52 method guides](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#reproduce) · [Check all 48 original requests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs)

[Alpha 15 and MCP 0.13.0](ALPHA15.md) extend the bounded workflows from [issue #63](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/63). Use a matching checkout, wheel and native executable. Alpha.11 added [kernel projection](adr/kernel-projection.md) to the [four graded operations](../verification/scope_fragments/solver-bounded-core.json) introduced in alpha.10. The [solver](../companions/solver/README.md) builds separately with private Rust dependencies. The full MCP distribution includes the native solver executable. Installing the core Rust crate alone gives access to the bounded operations.

For inverse systems, unrolled couples and recurrence-based obstructions see the [Boardman specification](BOARDMAN.md). The executable presentations are finite descriptions of potentially infinite objects.

For filtered integer cochains choose [independent blocks](INTEGRAL-COMPRESSION.md) or [interacting periods](CAUSAL-COMPRESSION.md). Both use the composition interface, as do the [presented map and cyclic tower examples](SOLVER_COMPOSITION.md#compare-three-integral-questions). The original 52 methods remain available. The [finite flag and page rank methods](SOLVER_HOMOLOGICAL.md#finite-flag-and-page-ranks) bring the inherited total to 54. [Certified calculus](SOLVER_CALCULUS.md) adds 16 methods with 62 operations, for 70 methods in all. Use `flag_joint` for two ordered bases, `filtered_page_ranks` for a full finite schedule and `filtered_lifts` for representative vectors.

For a goal that depends on several answers, start with [composition](SOLVER_COMPOSITION.md). Its request fixes one shared subject, the order of quantifiers and any required route. An independent checker reconstructs the obligations and checks the chosen witnesses. The twelve-tool `solver-composition` profile adds two composition calls and `linked_review` to the nine-tool `solver` profile. Both include `shtuka`.

## Start with one shared unknown

The [example request](../companions/solver/examples/request.json) asks for one rational number `u`. The boundary block requires `u = 1`. The side condition requires `u = 0`. Each block has a solution on its own. Stacking the rows preserves the common variable. Subtracting the second row from the first cancels its coefficient and leaves a target of one. This is a certificate of impossibility on the supplied dictionary.

A request for a decision succeeds. A request for a positive witness leaves `objective_met=false`. [Add a second column](../companions/solver/fixtures/examples/04-repaired.json) and solve again. This changes the dictionary and the hash of the question. An old obstruction cannot decide the new problem.

## From question to portable case

Run this from a clean checkout with Cargo and Python 3.12. After fetching dependencies it works offline.

```sh
set -eu
manifest=companions/mcp/native/Cargo.toml
cargo fetch --locked --manifest-path "$manifest"
cargo build --offline --locked --release --manifest-path "$manifest"
bin="${CARGO_TARGET_DIR:-companions/mcp/native/target}/release"
solver="$bin/encabulator-solver"
request=companions/solver/examples/request.json
case_tool=companions/discovery/research_case.py
work=$(mktemp -d)
"$solver" expect --request "$request" > "$work/expected.json"
"$solver" plan --request "$request"
"$solver" solve --request "$request" --out "$work/result"
"$solver" check --case "$work/result" --expect "$request"
python3 -IB "$case_tool" handoff --request "$work/result/replay.json" \
  --expect "$work/expected.json" --source-revision "$(git rev-parse HEAD)" \
  --out "$work/portable"
python3 -IB "$case_tool" check --case "$work/portable" \
  --expect "$work/expected.json" --require-objectives
```

Keep the original request and expected file independently. The native checker compares the full answer to the request. The Python reviewer rebuilds the case from source inputs with [separate arithmetic](../verification/check_solver.py). It needs a compatible copy of the checker files. To move a case, copy the portable directory and deliver the expected file independently. The [continuation guide](../companions/discovery/CASES.md) covers changes, dependency invalidation, diff and replay.

### Resume an open request

When `solve --out NEW` returns `open`, the new directory contains `request.json` and `checkpoint.json`. Keep the JSON printed on standard output separately as the open receipt. It includes the checkpoint digest. Without `--out` the solver leaves no files. The following example uses the variables above to interrupt assembly and then restore the original budget.

```sh
python3 -IB - "$request" > "$work/small.json" <<'PY'
import json, sys
with open(sys.argv[1]) as source:
    request = json.load(source)
request["limits"]["construct_work"] = 1
print(json.dumps(request))
PY
"$solver" solve --request "$work/small.json" --out "$work/partial" > "$work/open.json"
"$solver" resume --case "$work/partial" --receipt "$work/open.json" \
  --request "$request" --out "$work/retried"
"$solver" check --case "$work/retried" --expect "$request"
```

Only `limits` may change. The solver checks the retained receipt, the previous request and its limits, the stop reason and missing step, the CLI version and the provider catalogue. Digests bind canonical compact JSON with a final newline. They detect changes relative to the independently retained receipt and do not authenticate its sender. A changed dictionary, mode or objective needs a fresh solve.

Resume runs the single unresolved root again using the caller's revised limits. There are no independently checked children or suspended arithmetic state to restore in this file format. Use a fresh output directory outside the checkpoint. If the retry is still open, keep its new receipt for the next retry. A checked retry writes the usual `answer.json` and `replay.json`. Regenerate the independent expectation from the revised request before portable handoff if the replay budget changed.

## Rust, CLI and MCP

Use the [Rust entry points](../companions/solver/README.md) directly or run `encabulator-solver catalogue`. The native bridge provides `plan`, `solve`, `check` and `capabilities`, each with a fixed dispatch path. The file CLI also provides `expect`. It refuses to overwrite a case directory.

For an [installed MCP server](../companions/mcp/README.md#solver-workflow-in-this-checkout), choose `--profile solver` or the default `full`. Read `encabulator://solver/v1/relation.member` for examples, objectives and obligations. Use `case_adapters` with an adapter name for a method list. There are 70 routes for 57 goal kinds, including [finite flag and page ranks](SOLVER_HOMOLOGICAL.md#finite-flag-and-page-ranks). The other 43 case adapters include generic shtuka and trace recurrence replay. A client can check the server's actual installed providers with `engine_status`.

| Call | What to keep | What the response establishes |
| --- | --- | --- |
| `goal_plan` | Original goal, objective, mode and limits | Candidate methods and obligations. A domain-specific applicability value of `unknown` defers the exact tests to construction. |
| `goal_solve` | Request, conclusion, evidence and both hashes | Rust constructs and checks. The server independently replays the source and recomputes the objective before returning a checked answer. |
| `case_replay` | Expected goal digest, objective and parents from the independent problem definition | The reviewer checks evidence without the native solver. Inspect each node, verified scope, outstanding assumptions and `objectives.complete`. |
| `case_summary` | Portable record | A summary for navigation. It cannot replace replay. |

The `solver` profile also includes `case_propose`, `case_adapters`, `convert_convention` and `engine_status`. Planning and construction require an operator-configured native executable with solver v1. A previous native installation can continue serving its previous tools.

If a client cannot read resources, call `engine_status` with `{"guide":"start"}`. Pick a method in `solver.methods_by_goal`, then request its template, for example `{"guide":"solver:q_sparse"}`. Pass the returned `arguments` directly to `goal_plan`. Replace the sample goal and objective together for a new problem. For a rule joining multiple premises, follow the [composition workflow](END_TO_END.md#check-a-solver-connection). Its arguments wrap the question in `request`.

### Independent batches

To check several independent questions in one isolated worker, pass `batch` alone to `goal_solve` or `case_replay`. Supply 1–8 complete single-call argument objects. For example, with `first` and `second` obtained from the solver guide, inspect each item separately.

```python
reply = call("goal_solve", {"batch": [first, second]})
for item in reply["items"]:
    if "failure" in item:
        print(item["index"], item["failure"]["code"])
    else:
        answer = item["result"]
        print(item["index"], answer["status"], answer["objective_met"])
```

Here `call` denotes a client returning the tool's structured content. The zero-based index and SHA-256 digest identify each submitted entry. The digest covers compact, key-sorted UTF-8 JSON with a final newline. Verify the goal, objective and parents against the original question as usual.

For `case_replay`, submit a list of independent objects with `nodes`, optional `requested` and optional `max_work`. Preserve the full graph inside each entry. A parent cannot refer to a different batch item. A rejected witness can produce a normal replay report with an unresolved node. Check both `replayed` and `objectives.complete`. A malformed argument yields an item-level failure.

All items share one worker deadline and the 256 KiB input allowance. The 512 KiB response allowance is split evenly with space reserved for the envelope. Each entry keeps its arithmetic limits. Installed checker code and identical native proposal bytes may be shared inside the call. Each item rechecks its evidence in a fresh case session. No result or proposal persists to the next call. Use `relation.batch` when several right-hand sides actually share the same matrix reduction. See the [paired worker measurements](SOLVER_PERFORMANCE.md#independent-mcp-batches).

### Input and mathematical meaning

- Use `format = "encabulator/solver-goal-v1"`. Choose a [goal example](../companions/solver/examples) and the corresponding [scope and prerequisites](../companions/solver/data/catalogue.json). The [example assertions](../companions/solver/data/expected.json) are regression expectations. Choose a fresh objective for a new question. No assumed premises are accepted by the standalone solver.
- In `relation.member` each block has a unique `id`, one column per entry of `variables` and a `target`. A term is a row name and a canonical nonzero rational string. An empty list denotes zero. Use lowercase ASCII identifiers beginning with a letter, followed by at most 63 lowercase letters, digits, hyphens or underscores. The union of block and row names is formed before summing terms. A target-only row and a row whose terms cancel both survive. Entries use sorted zero-based row indices.
- A rational leaf proves either $Ax=b$ or $y^TA=0$ and $y^Tb\ne0$. For `ring="Z"` a Smith transform yields an integral solution or an obstruction with these two tests modulo a positive integer. Modulus zero means exact equality. For `relation.batch` use `targets` of the same length across all blocks. Each target has its own vector. A single shared reduction is checked against every original target.
- In `direct` mode the default rational method is sparse elimination. Explicit `q_prepared` requires a rank certificate with a nonsingular minor and coefficients expressing all omitted columns. The checker verifies both lower and upper rank bounds. The current prepared method handles one target. Use `shared_reduction` for a batch. In `auto` mode disconnected supports can select `q_components`. Isolated target rows still participate. Original coordinates are checked after recombination.
- For `chain.exact` with `shape`, `incoming` and `outgoing`, omit `method` in `auto` mode to try `minor_pair` followed, if inconclusive, by `gap_witness`. Both attempts use one construction budget. With one attempt an inconclusive search returns `open`. With two attempts a checked nonzero gap refutes exactness. Malformed inputs and rejected certificates terminate the call. The constructor records an inconclusive minor in `trace`. This is search history. Only the replayed gap witness establishes the dimension. A forced method stays fixed, and both construction and replay must have enough work left to read the matrices before an automatic second attempt.
- Use `same_coefficients_v1` only on a complete ordered tuple of rational `relation_member` premises. A positive conclusion requires the same variable order and the same solution in each premise and the joint node. The exact ordered concatenation of the premises' blocks must be the joint goal. Edge declarations are independently expected. A failed bridge leaves only the node's own checked claim.

### Limits and recovery

The native file interface caps each JSON document at 64 MiB. The server limits a complete worker request to 256 KiB and a result to 512 KiB. If the full result passes independent verification but the next replay request would be too large, `goal_solve` returns a summary of at most 2 KiB with `delivery.status="offline"`. If the original request, native result, computation or verifier exceeds its own limits, the server cannot provide this summary. Run the file CLI in that case. No server tool accepts a file path or a command from a client.

For offline delivery, keep the exact argument object as `REQUEST.json`. Follow the fixed local reproduction command in `delivery.route`. Compare the returned `request_sha256` and `answer_sha256` to the canonical digests of the request and reconstructed `NEW/answer.json`. Use the same rule for `evidence_sha256` and `conclusion_sha256` on those two fields of the answer. The encoding is compact UTF-8 JSON with sorted keys, unescaped non-ASCII characters and a final line feed. Then check the case against the independent request and use the portable procedure above. A summary cannot serve as replay evidence. The server stores no handle or files. See the [64-target example](../companions/solver/tests/test_delivery.py).

MCP limits are 10,000,000 construction units, 100,000 replay units, 65,536 bits and 32 attempts. The file interface permits up to one billion work units per phase and 131,072 bits. Each provider enforces additional size and arithmetic bounds. Work units measure provider-specific operations. The Python case budget separately counts structural work. Neither is elapsed time. There is no promise that an allowed input fits a worker deadline. Inline energy replay is limited to prefix level 5 and signed-window level 8 with further budget checks. Larger levels use the offline campaign.

`open` carries a missing task and no proof. A malformed question, an unavailable provider, a time or size limit and a failed replay have separate error paths. A checked conclusion may be negative or explicitly conditional. Check the actual conclusion fields. A recorded dependency on a Lean declaration is checked against pinned source bytes and an offline kernel run. The server never executes Lean supplied by a caller.

## Implementation and qualification map

| Stage | Implemented path | Evidence and limits |
| --- | --- | --- |
| P01 | Compatibility fixtures and source pins | [Seven frozen calls](../companions/solver/fixtures/examples), [Zeta sources](../companions/solver/tests/zeta_sources.json), [elliptic reference digests](../companions/solver/tests/elliptic_references.json) |
| P02 | Shared labelled equations | [Rust solver tests](../companions/solver/tests/solver.rs) and [MCP controls](../companions/mcp/tests/test_solver.py) cover objectives, target rows and altered evidence. |
| P03 | Alternative methods, budget stops, tuple inference, portable cases | [Planner](../companions/solver/src/api.rs), [case contract](../verification/check_case_contract.py) and [checkpoint controls](../companions/solver/tests/test_solver_resume.py). The planner tries documented alternatives, without arbitrary theorem search. |
| P04 | Degrees, matrices, finite homology | [Bounded core specification](adr/solver-bounded-core.md) and [reference vectors](../tests/fixtures/graded-core.tsv) |
| P05 | Homotopy, cone, tensor and exact sequences | [Shared complex examples](SOLVER_HOMOLOGICAL.md) include parity and connecting maps. |
| P06 | Signed arrays and joint columns | [Source replay](../companions/solver/tests/elliptic_replay.py) covers 27 baseline systems and six follow-ups. |
| P07 | Symbol identities, plane tests, specialization and divisor diagnostics | [Elliptic input conventions](SOLVER_ELLIPTIC.md). Unaccounted zeros or a missing field witness restrict the conclusion. |
| P08 | Finite subtraction, order-six coordinates, terminal flags and enlargement | [Elliptic controls](../companions/solver/tests/test_elliptic.py). Global representative transfer and unrestricted class vanishing remain open. |
| P09 | Quantified suppliers and declared ancestry | [Zeta guide](SOLVER_ZETA.md) distinguishes six main endpoints from the separate seven-endpoint snapshot. |
| P10 | Finite signed windows and repaired moments | [Campaign](../companions/solver/tests/zeta_campaign.py) reproduces 28 published entries and the 98-value prefix. Uniform estimates remain separate. |
| P11 | Presentations, rational field coordinates, Milnor calculations and higher comparison data | [K-coordinate rules](../companions/solver/lean/KCoordinates.lean). A supplied diagram alone does not compute a higher Quillen group. |
| P12 | Normalized Barratt–Eccles operations | [Finite actions](../companions/solver/src/homological/operad.rs) certify only the given arity and degree range. |
| P13 | Filtered lifts, exact couples, page maps and products | [Shared-data journeys](../companions/solver/tests/test_homological.py) compare the delayed differential and reject missing support. |
| P14 | Bounded and degreewise translated families, tower checks and failure controls | [Lean tower rules](../companions/solver/lean/FilteredTowers.lean). The optional `compute_W` check computes the obstruction for the translated family. See the [indexed providers](BOARDMAN.md) for whole-plane criteria and supported presentations. |
| P15 | Method inventory, disabled providers, differential checks and timing | [Measurements](SOLVER_PERFORMANCE.md) and [dependency mutations](../companions/solver/tests/solver_coverage.py) against both installed manifests |
| P16 | Wheel, CLI, case and native integration | [Installed server walkthrough](../companions/solver/tests/end_to_end.py) and [offline CI](../.github/workflows/solver.yml). Production qualification and release require their own review. |

## Rerun the qualification

The [workflow](../.github/workflows/solver.yml) stages the dependencies once, then runs the installed CLI, server, independent checkers, Lean 4.37.1 and the full arithmetic campaign. In an environment with these dependencies installed, set `ENCABULATOR_NATIVE` to the absolute path of `encabulator-mcp-native` beside `encabulator-solver`. Run the following in addition to the portable case above.

```sh
cargo test --locked --offline --test graded_core --test graded_reference
cargo test --locked --offline --release --manifest-path companions/solver/Cargo.toml
python3 -IB companions/solver/tests/test_lean.py lean
python3 -IB companions/solver/tests/test_homological.py "$solver"
python3 -IB companions/solver/tests/test_elliptic.py "$solver"
python3 -IB companions/solver/tests/elliptic_replay.py "$solver"
python3 -IB companions/solver/tests/zeta_campaign.py "$solver" --full
python3 -IB companions/boardman/tests/test_lean.py lean
python3 -IB companions/solver/tests/test_boardman.py "$solver"
python3 -IB companions/solver/tests/test_solver_resume.py "$solver"
python3 -IB companions/solver/tests/test_delivery.py "$solver"
python3 -IB companions/solver/tests/end_to_end.py "$solver"
```
