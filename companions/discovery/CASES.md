# Portable research cases

A research case records what was established, which assumptions still carry it, and what changed since an earlier run. It is a caller-owned directory. Every check replays the evidence with an existing checker, so nothing recorded in a case is trusted as a verdict. This is U7 of [issue #52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52).

```bash
python3 -B companions/discovery/research_case.py pack --plan PLAN.json --out NEW_CASE [--cache DIR]
python3 -B companions/discovery/research_case.py check --case CASE --expect EXPECTED.json --out NEW_REPORT.json
python3 -B companions/discovery/research_case.py diff --old CASE_A --new CASE_B --expect-old EXPECTED_A.json --expect-new EXPECTED_B.json
python3 -B companions/discovery/research_case.py next --case CASE --expect EXPECTED.json
```

`check` exits with 0 when every requested output replays, 1 when one is unresolved, and 2 for an invalid case. The MCP tool `case_summary` takes the complete in-memory manifest, including its object table, and an expected statement. It checks producer versions, dependency order, roots, reference formats and byte lengths against the table. It returns an inventory and replays nothing. Only offline `check` reads the object files, verifies their digests and checks the contents of multi-file bundles.

## Replay through MCP

1. Call `case_adapters()` to list the 100 adapters, versions, goal fields, required bundle members, missing dependencies and available generators. Use `case_adapters(adapter="recurrence_route")` for one.
2. Keep the original problem as `goal`. For example, take the goal from [the recurrence example](examples/recurrence-route.json) and call `case_propose(adapter="recurrence_route", goal=goal)`. The 20 direct proposal routes check the evidence against the goal before returning it. For the 57 adapters marked `goal_solve`, inspect the [70 solver methods](../solver/data/catalogue.json), submit the same goal, objective, mode and limits to `goal_plan` and `goal_solve`, then check `objective_met`. The [Zeta campaign](../../docs/SOLVER_ZETA.md) demonstrates the distinction between finite evidence and open hypotheses. For a [calculus goal](../../docs/SOLVER_CALCULUS.md), retain `op`, exact rational strings, scale, evidence dependencies and any assumptions. Replay a shifted objective and a changed evidence field separately. An open proposal supplies no certificate. Replay-only adapters take evidence from a separate producer.
3. For an inline checked result, call `case_replay(nodes=[{"id":"law", "adapter":"recurrence_route", "goal":goal, "evidence":reply["evidence"]}])`. To require a particular result, supply `expected_conclusion` independently. Add only premises you accept to `allowed_assumptions`. A successful replay can describe a conditional result, a negative finding or a bounded search. Inspect each conclusion and the `established`, `conditional` and `unresolved` lists.
4. Compose up to 16 nodes with `parents` entries containing `id`, `conclusion` and `transformation`. Specify the desired root IDs as `requested`. A failed dependency cannot establish a child. Multi-file evidence uses a `files` object mapping the fixed names to parsed JSON documents. No local paths or commands are accepted.

Inline replay shares the offline checker. The limits include 100,000 work units, coverage windows through n = 6, pencil radius through 5 and partial scans of at most 50 assignments. Use the file commands above for larger inputs and full scans. Retain the expected statement independently in both modes. The [round-trip tests](../mcp/tests/test_case_proposals.py) give all 20 proposal inputs and [replay tests](../mcp/tests/test_research_math.py) include the 557- and 398-term lifts.

The [transfer walkthrough](../../docs/tensor-transfer.md#run-the-three-cases) exercises the three new adapters in a single offline case and explains the allowed assumptions.

## Decide what the calculation must establish

The [implementation plan and qualification record](../../docs/research-continuity.md) describe the acceptance tests for the full workflow.

Keep the question under the reviewer's control. A successful replay of a six-sample fit establishes a fact about those six samples. It can leave the question of an all-state law open. The field `objectives.complete` is true exactly when the request is nonempty and every requested objective has been met. A caller who leaves out an objective gets `unspecified`. Existing callers can still use the original replay statuses. Use `check --require-objectives` to make an unmet or missing objective fail the command.

For the [three-observation transfer example](../mcp/PLANNER.md), save this as `expected.json` before searching.

```json
{
  "format": "encabulator/research-case-expected-v1",
  "requested": ["orbit"],
  "nodes": {
    "orbit": {
      "adapter": "recurrence_route",
      "goal_sha256": "fe40d54d95370aaac2f6b82928c1bd4d69d13fead0c2f7ddb9f1024eb8a7c6e9",
      "parents": [],
      "allowed_assumptions": [],
      "objective": {
        "scope": "given_initial_state",
        "conclusion": {"status": "verified", "minimal": true},
        "allowed_assumptions": []
      }
    }
  }
}
```

The digest binds the original goal including the model, degree cap, format and scope. Compute it from the caller's goal with `rc.sha256(rc.canonical(goal))` in the research case module. This case encoding includes a final newline. The recurrence evidence uses its own format and digest. Keep the two separate.

- `scope` on an expectation can pin the human label. The objective uses `verified_scope` from the checked mathematics. Recurrences distinguish `samples`, `given_initial_state` and `all_states`. Lifts distinguish `finite_scenarios` from `closed_band`. Gain uses `integer_progression`, flags use `finite_dictionary` and solver goals use their checked method scope. Other adapters use `exact_goal` with the independently supplied goal digest.
- `conclusion` in the objective specifies exact fields to match. For example, `{"status":"no_common_lift"}` can satisfy a refutation request. For a model recurrence, `minimal` invokes an independent check of the first d shifted columns in the claimed scope. For an optimality question specify the adapter's checked optimal status or bound. A missing field cannot satisfy an objective.
- The outer `allowed_assumptions` admits a conditional replay. The objective's list separately limits which premises can remain at completion. Use an empty list for an unconditional result. Neither list supplies a missing mathematical premise.
- For MCP, the corresponding node fields are `expected_goal_sha256`, `expected_parents`, `expected_conclusion` and `objective`. Supply expectations from the original question. An inline replay otherwise binds the goal provided with the request.

### Check the relationship between results

A parent has an id, a conclusion type, a descriptive transformation and an optional role. Use `hint` for search guidance, `schedule` for ordering with a required successful predecessor, and `inference` with a registered rule for a mathematical premise. Hints and schedules transfer no assumptions. A legacy edge keeps its prior replay semantics and cannot satisfy an explicit objective until classified.

If an inference depends on an earlier unclassified edge, `unclassified_edges_at` names the nodes that still need roles. Classify those edges before claiming completion. A failed hint leaves independent proposals runnable, including during recovery. A schedule can delay a calculation but does not enter the mathematical inputs of a later export.

For an inference, independently specify the same ordered list under `parents` in the external expectation, or `expected_parents` on the MCP node. A missing or altered edge prevents promotion. Explanatory text alone cannot register a theorem. The [inference checker](../../verification/check_case_contract.py) supports the following rules.

| Rule | What the checker requires |
| --- | --- |
| `same_coefficients_v1` | At least two positive rational membership parents with identical ordered variables and one common solution. Stack their blocks in order and check the same solution at the root. |
| `boardman_exact_v1`, `boardman_target_v1`, `boardman_cycles_v1`, then `boardman_W_v1` or `boardman_crossing_v1` | The four ordered premises must establish exactness, conditional convergence to the requested target, vanishing of the cycle obstruction and the chosen whole-plane argument on exactly the same presentation. The checked child must apply 8.2 successfully. |
| `specialize_law` | Same matrix, output and law, moving from all initial states to a specified one. Minimality is checked again on request. |
| `gain_tail` | Same family, progression, cap, lanes, charge, prices and admissibility. The parent starts no later and proves at least the requested separation. The external cap implication remains a premise. |
| `weil_bracket`, `weil_export`, `lp_export` | The existing independent graph or portable proof adapter reconstructs the relationship from the indicated parent. |
| `signed_lift` | A `signed_full_lift` with `claim: "reconstruction"` must reproduce the exact signed chain from one `projected-solution` parent for the same cycle. A `direct_witness` can establish a filling independently. |

Inspect `inference_rules` in `case_adapters` for accepted parent conclusion types. A finite lift cannot supply a cap on an infinite progression. If the child holds on its own but the claimed inference fails, the reviewer can inspect `own_claim_only` and the missing relationship.

### Check an automatically selected derivation

Use [solver composition](../../docs/SOLVER_COMPOSITION.md) when the reviewer knows the question and permitted rules before the producer chooses the intermediate steps. Keep the [request](../solver/examples/composition.json) separately. The [composition checker](../../verification/check_composition.py) reconstructs the allowed graph from this request and the chosen rule and strategy. It checks ordered dependencies and witness identities. A changed valid witness can require fresh checks downstream even when a Boolean conclusion is unchanged.

From the repository root, an offline reviewer with the original request and the complete proof can run

```sh
python -IB companions/discovery/composition.py check --request REQUEST.json --proof NEW_DIR/proof.json
```

Add `--expect EXPECTATION.json` to compare a separately retained plan expectation and `--lean /installed/lean` for the formal route. The [opt-in MCP profile](../mcp/README.md#compose-several-checked-steps) accepts `composition_solve` with `action="check"`, `request` and `proof` for nonformal proofs. A verified refutation can leave the positive objective unmet.

Add `--handoff NEW_DIR/handoff.json` to check the [evidence contract and associated receipts](../../docs/COMPOSITION-HANDOFF.md). Successful positive applications of `q_sparse`, `same_coefficients_v1` and `boardman_8_2_v1` also export `case-request.json` and `case-expected.json`. These support case replay, inspection and handoff of the underlying goals. Check the original composition request separately to verify the selected strategy, subject construction and any required formal result. The producer's copy of an expectation cannot establish the reviewer's intent.

### Hand off a case and the next experiment

When an inline request sets `max_work`, pin the same positive integer in the independently prepared expectation. A missing or changed allocation stops handoff before packaging. The original solver and composition limits call this field `replay_work`. Legacy requests with no explicit allocation still accept the reviewer's chosen budget. For ordinary `check`, add `--require-objectives` when an affirmative goal must be met. A valid refutation can succeed in ordinary replay and fail that stronger completion requirement.

Save either the verified planner reply or the arguments to `case_replay` as `request.json`. Use the separate expected statement above for the planner example. For a general case supply matching node ids and independently written expectations. In an installed wheel replace the script path below with `-m encabulator_mcp._engine.companions.discovery.research_case`.

```bash
python3 -IB companions/discovery/research_case.py handoff --request request.json --expect expected.json --out first --source-revision demo-v1
python3 -IB companions/discovery/research_case.py check --case first --expect expected.json --require-objectives
python3 -IB companions/discovery/research_case.py method --case first --id orbit --out saved-method.json
```

The first command packs the supplied evidence even when its replay fails. Its exit status requires all requested objectives. The external expectation governs the check, including the work budget. The case may travel to another directory or machine. Only a planner reply containing a method has a hint to extract. The method is a separate content-addressed object, with its own integrity check. Supply it to the planner as `handoff`. The planner rechecks the source and recomputes the target. An altered hint cannot establish a claim. Use the [installed walkthrough](../mcp/tests/continuity_demo.py) to exercise all three steps.

### Recover incomplete work

All 20 direct proposals have an [offline generation and recovery route](CASE-PROPOSALS.md). A pack run keeps a private sibling directory named `OUT.incomplete-*`. It freezes file inputs and journals progress as each node finishes. Successful publication removes this temporary directory. If a bounded proposal stays open, independent proposals continue and the CLI returns exit 1 with a run directory. The final destination remains absent.

```bash
python3 -IB companions/discovery/research_case.py resume --run RUN --out NEW_CASE
python3 -IB companions/discovery/research_case.py resume --run RUN --plan REVISED.json --out REVISED_CASE
```

The run can move. Its `progress.json` lists checked proposal candidates, supplied evidence still needing replay, missing parents, work and next actions. Resume rechecks cached proposals and regenerates corrupt or incompatible candidates. A changed input needs a new independent expectation. The prior run is left intact. A journal describes activity and never serves as a proof.

Resume checks the frozen plan against `frozen_plan_sha256` when present and verifies each copied input against its content-addressed name. A changed snapshot stops recovery. Restore the original bytes or provide a separate revised plan with `--plan`. Older journals lack the frozen plan digest.

### Carry mathematical conventions explicitly

Use `convert_convention` with `{"convention":"observable_word","values":[0,1]}` to obtain chronological slots `[[1],[0]]`. The matrix product acts on a column from right to left. A slot with multiple alternatives cannot be represented by one word. For `monic_taps` the example `["6","-5","1"]` becomes oldest-first `recurrence_coefficients` equal to `["-6","5"]`. Retain the output convention with the values. Both conversions work in reverse.

## Contents of a case

- **Manifest.** `manifest.json` has format `encabulator/research-case-v1`, the source revision, the producer versions, the ordered nodes, the roots and an object table.
- **Objects.** Every goal, evidence and policy is a content-addressed file in `objects/`, with its length and declared formats. A multi-file bundle is a file set whose members are objects too.
- **Rejected on read.** Reading a case rejects any of the following:
  - a path that is not `objects/<sha256>`;
  - a changed, missing, extra or unreferenced object;
  - an unlisted top-level entry;
  - duplicate JSON keys and floats;
  - repeated node ids, missing parents and cycles;
  - unknown fields, adapters and mandatory versions.
- **Moving a case.** The case holds no absolute paths and can be moved.
- **Node.** Each node has an id, a registered adapter and its version, references to its goal, evidence and policy, a scope, allowed assumptions, ordered typed parents, parameters, and the fingerprint of the checker sources used when it was packed.
- **Expected statement.** `EXPECTED.json` is written independently of the evidence. It names the requested outputs. For each node it gives the adapter, the goal digest and the allowed assumptions, and optionally parts of the conclusion and an overall `max_work` budget.
  - A child that is reconstructed from its parent uses the goal digest `derived`.
  - Such a child counts as established only when its adapter rebuilds the child statement from the replayed parent.

## Adapters

Every adapter is a fixed entry in `ADAPTERS`. A case cannot name a command, a module or a path.

| Adapter | Replays with | Conclusion |
|---|---|---|
| [`gain_exclusion`](examples/gain-exclusion.json) | `check_tensor_transfer.check_gain` | Gain above the cap on a polynomial progression, conditional on the cap implication for that model. |
| [`simultaneous_lifts`](examples/simultaneous-lifts.json) | `check_tensor_transfer.check_lifts` | One selection for all scenarios or a [closed band](examples/interval-lifts.json), or exhaustive nonexistence. |
| [`flag_descent`](../../docs/beilinson-soule-investigation.md) | `check_flag_descent.check` | Filling or separator on the supplied chamber dictionary, subject to the geometric labels. |
| `weil_source` | `proof_graph.verify` on the canonical source leaf | The canonical Weil source at the given aperture |
| `weil_bracket` | `proof_graph.verify` on the source and the bracket | The finite spectrum bracket |
| `weil_portable` | `check_proof_v1.replay`, then `export_portable` from the parent | The rational positiveDefinite child, with its bridge to the parent |
| `linear_program` | `check_linear.check` on the `lp` certificate | The exact optimum or infeasibility |
| `linear_program_portable` | The statement rebuilt from the parent, then `check_proof_v1.replay` with the version 2 linear policy | The portable optimum |
| `linear_certificate` | `check_linear.check` on rank, solve, gap, reduce, exactness, affine_support or block_quotient certificates | The replayed summary |
| `descent_witness` | `check_descent.check`: prepend, reorientation and fixed-pencil witnesses of DESCENT §1–2 (B10) | Rule, status, highest output defect, remaining 3+1 terms; the named geometric premises are assumptions |
| `graph_periods` | `check_graph_periods.check`: closed walks, cycle basis, signed actions, sector projectors, equivariant periods, kernel coverage and AF5 descent (B4) | Sector, image and kernel dimensions, coverage, descent, target zero; dependencies of the polynomial-period rule |
| `integer_sum_window` | `check_integer_window.check`: the gap of a complete integer window by the fast formula, or by the matrix route when the window is incomplete (B5) | Sector, value, comparison; a formula value assumes the B5 derivation |
| `signed_cubical_trace` | `check_cubical.check` on a reduction trace whose input equals the goal's problem (B3) | Status, phase steps, collected support; the geometric premises become assumptions |
| `laurent_product` | `check_laurent.check`: a Laurent product or exact quotient multiplied back, with the requested symmetry checks (B2) | Term count, boxes and check results |
| `generator_enlargement` (B6) | `check_pencils.check_projected_discovery` | The projected solution over `cubic_pencils_221_v1` |
| `signed_full_lift` (B7) | `check_pencils.check_discovery` from the parent's files, or `check_bundle` for a direct witness | The signed filling with dY = z |
| `lift_cost_search` (B8) | `check_pencils.check_minimum` and `check_scan` | The B8 statements, with the policy's `scan_limit` giving an upper bound only |
| `relative_image_coverage` (B9) | `check_relative_image.check_window` with native rank certificates | Wanted, covered and missing for one window |
| `joint_face_cancellation` (B10) | `check_relative_image.joint_cancellation` | Require every relative cell in `x` and the changes `D` to have a column in `H`. Pin `reading` in the expected conclusion to distinguish the default `combinatorial` result from `geometric`, which retains five assumptions. |
| `disjoint_translate_rank` (B11) | `check_translate_rank.check_case` | The exact r_n. A class conclusion carries `closure-comparison-hypotheses`. Unspecified chain charts remain unavailable |
| `support_enlargement`, `pivot_trace`, `w3_trace` | `check_enlargement`, `check_pivot_trace`, `check_w3_trace` | Checked stages with dual pairings or a replay of the flattened trace |
| `pullback`, `symmetry`, `characters`, `substitution`, `lp_conflict` | `check_relation_maps` | The finite map, ledger or conflict for the supplied operands |
| `reduction_obligations` | `check_induction` | Finite seed checks with open general obligations |
| `law_min_support`, `distinguish_models`, `recurrence_route`, `operator_words` | Independent law and query checkers | The requested model or sample scope |
| `circle_quotient`, `relative_filling`, `signed_primitive_image`, `quadratic_dependency`, `good_place_ledger` | `check_affine_cases` | Finite dimensions, charged support or a dependency record |
| `cubical_lift` | `check_cubical_lift` | A residual or a reconstructed five-chain over the supplied dictionary |
| `graph_chain_translate`, `prime_transfer` | `check_graph_chain`, `check_prime_transfer` | Chart-specific matrices, ranks and remaining comparison obligations |

The finite adapters accept an independent goal and evidence with empty parameters. They use the closed registry of local checker functions. A checker can report `open`, `conditional_on` and `open_obligations`. Each item must be allowed in both the case and the external expectation and remains visible to `next`. See [the replay guide](../../docs/ISSUE-52.md) for executable examples.

## Statuses

- **check.** Each node is reported with one of the following statuses:
  - `replayed`;
  - `own_claim_only`, when a child replays in isolation but its bridge or prerequisite fails;
  - `blocked_parent`;
  - `rejected`, with the phase and the first failure;
  - `unavailable`, when a checker is missing or the work budget is spent.

  Outstanding assumptions follow mathematical premises and legacy edges. A node rejects any assumption that it, or the expected statement, does not allow.
- **diff.** The new case is always replayed. The old case is replayed too, unless `--old-report` gives a recorded check of it.
  - Current reports bind both the manifest and the independent expectations by digest. Older reports have only partial bindings. Omit `--old-report` to recompute the comparison from both cases.
  - **Statuses.** Each node is `unchanged_replayed`, `changed_replayed`, `needs_regeneration`, `blocked_parent`, `unavailable` or `rejected`.
  - **Changes.** The diff lists changed inputs and their dependents. It reports source revision, method and contract changes separately in `provenance`.
  - **Theorem and delivery.** It reports a changed conclusion separately from a lost delivery route. A replaced checker counts as a change.
- **next.** Lists unresolved nodes without an unresolved ancestor. They are ordered by the number of requested outputs they block, then by id. Missing requested nodes and unmet objectives have their own reasons. Adapter budget units remain backward compatible. Search and verification counters in `effort` carry separate units. Unknown work or remaining effort is null. The recommendation never compares unlike costs.

**Cache.** `pack --cache DIR` stores proposed evidence. Each key binds:

- the adapter and its version;
- the goal, policy and parameters;
- parent records, the mathematical parent conclusion digests and proposal options, including induction seeds and source revision;
- the checker fingerprint and the Python version.

A hit skips the proposal only. The cached evidence is replayed under the current goal, and a failed replay proposes afresh. Each pack, check or diff receives a fresh analytical graph session. Within one operation repeated nodes can reuse the loaded checker module. Each witness gets a separate check. The source, bracket and portable matrix adapters share one rebuilt canonical source within the operation. Every supplied transcript is still compared with it. A diff checks both cases in one session, even when only one source transcript is valid. The report records the source rebuild and shared proposal counts in `analytic_session`.

## The two bridges and the comparison test

The fixtures are in [`qa/integration/research-capabilities/cases/`](../../qa/integration/research-capabilities/cases/manifest.json), regenerated by its [`make.py`](../../qa/integration/research-capabilities/cases/make.py). The tests are in [`verification/test_research_case.py`](../../verification/test_research_case.py). The quick lane takes about 16 s.

| Change from the base case | Result |
|---|---|
| None, after moving the case | The bracket, the matrix, the LP and its proof are established. The translate case is conditional on `closure-comparison-hypotheses` |
| Lower endpoint 277429/10^32 → 277427/10^32, evidence kept | The source is `unchanged_replayed`. The bracket is `needs_regeneration`. The matrix is `blocked_parent`, its own claim replaying. The LP branch is unchanged |
| The same, regenerated | The source is reused. The bracket and the matrix are `changed_replayed`, with new bindings |
| One source channel corrupted | The source is rejected (transcript mismatch) and the bracket is blocked. The shifted matrix survives only as its own claim, without its bridge. `next` ranks the source first |
| Costs (1,2) → (2,1), old point with refreshed digests | The LP is rejected ("the primal and dual values differ"). Its proof is blocked. The Weil branch is unchanged |
| The same, regenerated | The value stays 1. The optimum moves from (1,0) to (0,1) |
| Policy tightened to one column | The LP is rejected by the policy. Its proof is blocked. The other answers remain |
| Required assumption removed | The translate node is rejected. The others are unchanged |
| Checker revision, and the proof-v1 runtime missing | The LP is `changed_replayed` with the same conclusion. Both portable children are `unavailable`: the route is lost, and the theorem is unchanged |

The Beilinson–Soulé case `bs10-11` replays B6–B11 over the [pinned PR 10 and 11 fixtures](../../verification/fixtures/bs10_11/README.md). The quick variant takes 3.6 s. It replays the first 25 scan records and reports "427 as an upper bound only (search incomplete)". With `RE2_BS_FULL=1`, the complete case replays all 625 records in about 19 s. It then reports "minimum 398 for this fixed solution and lift domain" and "398 as an upper bound for unrestricted full support".

Both plans use `signed_lift` for the B6 to B7 reconstruction. The [external expectation](../../qa/integration/research-capabilities/cases/expected/bs10-11.json) pins the edge and the original 557-term chain digest. Its `lift` objective can be checked on its own by setting `requested` to `["lift"]` in a copy. For MCP, include both `discovery` and `lift`, and pass the expected `parents` array as `expected_parents` on `lift`. The 398-term `winner` is a separate direct witness and cannot satisfy this reconstruction.

## Scope

A case reports only what its adapters replay. A replayed case proves no statement beyond each node's recorded scope. The B9 coverage holds for the stated finite windows only, and the B10 and B11 class readings remain conditional.

## Comparing installations

The installer writes `install-manifest.json` beside `self-test.json`. This identity is kept apart from any mathematical evidence, and it records:

- the kind and revision;
- the content digest of the installed package;
- the Python and dependency versions;
- the executables;
- the rule and policy files;
- the probe results.

To compare two installations, run:

```bash
python3 -I companions/mcp/install.py doctor --diff INSTALL_A INSTALL_B
```

- **What it does.** The command recomputes each description and reports the differences. It also reports drift since each manifest was written. It exits with 0 only when the two installations are equivalent.
- **What it ignores.** Moving an installation, its caches and `direct_url.json` count as no difference.
- **What it never does.** It never changes or activates an installation.
- **Tests.** [`test_install_manifest.py`](../mcp/tests/test_install_manifest.py) covers an equivalent reinstall and a changed dependency for source, bundle and wheel layouts.

## Finite shtuka evidence and trace recurrences

Keep `{"operation": name, "data": original_data}` as the goal for the version 1 `shtuka` adapter. Supply the complete returned `evidence` object independently. A finite objective uses scope `finite_shtuka`. It can require a particular operation, metric, decision or result digest. The example returned by `case_adapters(adapter="shtuka")` uses trace transport.

A case separates the local objective from the evidence level and the premises of a stronger result. `source_obligations` and `external_hypotheses` retain the original goal and evidence digests in `dependency_provenance`. Each checked inference transmits these facts. Schedule and hint edges contribute no proof. For a strict objective, set `allowed_hypotheses` and `allowed_source_obligations` to explicit lists. Empty lists require both sets to be empty. A translated whole-plane calculation can meet its local objective while still requiring theorem 8.2.

The registered inference `shtuka_lift_v1` checks the exact bands from `jets_lift` against `bands_profile`. The inference `trace_action_v1` binds a `trace_transport` result to the model below. For either inference, put `parent_digests` in the child goal, in the same order as the independently supplied `expected_parents`. Each item has `id`, `goal_sha256` and `evidence_sha256` using compact key-sorted UTF-8 JSON with a final LF. A parent needs `role="inference"`, its rule and `conclusion="shtuka"`.

Pass [the swap goal](examples/trace-recurrence.json) to `case_propose(adapter="trace_recurrence", goal=...)`. It observes $\operatorname{tr}(XZ)$ along $X\mapsto PXP^{-1}$. Matrices in the action and generators use columns. A word applies its listed generators in chronological order. The recurrence model uses row-major matrix units. The checker reconstructs that model from the original action after independently verifying the trace certificate. It clears denominators, checks an integral model, rescales the law and certifies minimality over the rationals. A word has at most 16 generators, matrices have size at most four, and degree is bounded by 16. The ordinary integral recurrence input limits still apply.

The swap gives $t^2-1$ for every start. Change the scope to `given_initial_state` and supply `initial=[["1","0"],["0","1"]]` to get $t-1$. To propose a product on a new start, set `memory` to the result of `trace_recurrence.remember(previous_goal, previous_evidence)`. The memory key binds the action, generators, word, probe, basis and coefficient domain. Replay checks the source again. A transferred product must pass both verification and minimality for the new target. If it fails, direct fitting remains available. The [measurement](../../verification/measurements/trace-routing/README.md) includes the cost of replaying the source.
