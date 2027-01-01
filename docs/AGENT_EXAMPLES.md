# Running a mathematical investigation with an MCP client

[Project](../README.md) · [Guides by task](README.md) · [Complete document index](DOCUMENT_INDEX.md)

[Install the server](../README.md#run-as-an-mcp-server) and connect a client. Start with a workflow or [try a complete prompt](#give-an-agent-a-research-problem). To pick up work from another machine, [continue a saved case](#continue-a-research-campaign).

## Choose a workflow from the connected client

Start with `engine_status` and no arguments to check which backends are available. For a smaller response, call it with the arguments below. A client with resource support can also read `encabulator://guide`.

| Task | Arguments to `engine_status` | What to do next |
| --- | --- | --- |
| Find a workflow | `{"guide":"start"}` | Choose a task in the active profile and inspect its review step. |
| Check whether the same coefficients solve two blocks | `{"guide":"solver:q_sparse"}` | Keep the returned `arguments`. Send them unchanged to `goal_plan` and `goal_solve`. The example verifies a negative answer. |
| Try the automatic fallback | `{"guide":"solver:auto_chain_exact"}` | Keep the goal unchanged. One attempt leaves the example open. A second attempt certifies a gap. |
| Compress filtered cochains | `{"guide":"composition:integral_schur"}` | With `--profile solver-composition`, plan, solve and check the full proof against the retained request. One pair cancels and the order-two obstruction survives. |
| Check a compressed tower | `{"guide":"shtuka:compressed_tower"}` | Keep the arguments, solve and check the evidence. Compare both schedules and inspect outstanding obligations. |

In the current checkout, call `engine_status` with `{"guide":"shtuka:compressed_tower"}` to run a [finite absolute shtuka comparison](../companions/mcp/README.md#finite-absolute-shtukas). The `shtuka` tool connects the filtered page schedule to condition discovery, integral Schur compression and translated Boardman towers. Build the matching wheel and native binary from this checkout.

The default profile has 157 tools. The [composition profile](../companions/mcp/README.md#compose-several-checked-steps) has twelve, including `composition_plan`, `composition_solve` and `linked_review`. Start it with `./.mcp-local/venv/bin/encabulator-mcp --profile solver-composition` or append `"--profile", "solver-composition"` to the generated client arguments. A review-only installation can check a computational proof even without the Rust producer. For a Lean certificate, follow the [offline workflow](INTEGRAL-COMPRESSION.md#run-and-replay).

## Give an agent a research problem

The graph experiment works with either installation. Paste this into a connected client.

> Call `engine_status`. Use `graph_stack` at width 11 to test each pair of masks from `[5, 199, 341]`. Before testing all three, state the conjecture suggested by the pair results. Then test the triple. If it fails, give the exact sequence of masks, the number of layers and the signed count. Remove each mask in turn and explain the scope of each positive result. Save the inputs, outputs and the claim that survived.

[Compare your result](DISCOVERY_EXAMPLES.md#can-every-pair-work-while-the-triple-fails) · [Browse the tool reference](../companions/mcp/README.md#tool-reference)

<details>
<summary>Reproduce the hidden-state experiment</summary>

> Call `discover_quotient` with the input below. Keep the original problem and pass it with the returned `evidence` to `check_quotient`. Call `discover_recurrence` with the operator as `matrix` and the target as `output`, omitting `initial`. Report the smallest recurrence valid for every start.
>
> `{"problem":{"kind":"observable","dimension":3,"operators":[[["2","1","1"],["0","3","0"],["0","0","3"]]],"rows":[["1","0","0"],["2","1","1"]],"rhs":["1","6"],"target":["1","0","0"],"word":[0,0]},"route":"quotient"}`
>
> Change only the bottom-right matrix entry from `"3"` to `"4"` and repeat. If the third observation becomes ambiguous, use the returned point and direction to construct two compatible initial states with different predictions.

</details>

<details>
<summary>Classify every possible next integer after 730</summary>

> Call `prefix_continuations` with `{"prefix":[2,6,19,45,110,282,730],"taps":[-4,-2,0,-2,1],"target":1861}`. Repeat with target 2091. Report the full set of possible next integers and explain both verdicts.

[Check the answer](DISCOVERY_EXAMPLES.md#which-integers-can-follow-730)

</details>

<details>
<summary>Transfer a law to another model with the full installation</summary>

> Call `engine_status`. Then call `native_transfer` with the following input. Explain what the doubling law removes from the target sequence. Report the new factor, the verified recurrence and whether it is minimal for this starting state.
>
> `{"taps":["-2","1"],"target":{"matrix":[["2","0"],["0","3"]],"output":["1","1"],"initial":["1","1"]},"method":"filter","count":6,"max_order":1}`

The target is $y_n=2^n+3^n$. It begins `2, 5, 13, 35, …`. Subtracting twice each term from the next leaves `1, 3, 9, …`. This cancels $2^n$. The tool finds the tripling factor `["-3","1"]` and verifies the minimal law $y_{n+2}=5y_{n+1}-6y_n$ on this orbit.

</details>

[Try a Python-only workflow](../companions/mcp/README.md#try-a-mathematical-workflow) · [Check a changed observation with Lean](../companions/mcp/README.md#exercise-the-full-installation) · [Current tool reference](../companions/mcp/README.md#tool-reference) · [Recorded examples for MCP 0.3.0](https://allfatherbi.com/research/riemann-encabulator/)

## Continue a research campaign

After the [full installation](../README.md#run-as-an-mcp-server), run the [doubling and tripling experiment](DISCOVERY_EXAMPLES.md#what-changes-when-you-reuse-a-method) from the repository root. No AI client is needed.

```sh
./.mcp-local/venv/bin/python -IB companions/mcp/tests/continuity_demo.py
```

Look for `planner_only`, a complete replay of the moved case, `nonminimal` on the changed target and `prior_miss_on_same_input` on the repeat. To test a separate reviewer installation, append `--reviewer /path/to/base/bin/python`. The [handoff guide](research-continuity.md) explains the checks.

1. **Keep the original goal.** Set the [scope, conclusion and allowed premises](../companions/discovery/CASES.md#decide-what-the-calculation-must-establish) before searching.
2. **Generate and check evidence.** Discover the available routes with `case_adapters`. Use `case_propose` where supported and `case_replay` with your goal. Inspect `objectives.complete` and the remaining assumptions. A conditional result can meet a conditional objective.
3. **Check the argument.** Distinguish a [checked inference](../companions/discovery/CASES.md#check-the-relationship-between-results) from a search hint. Change a premise and see which conclusions survive.
4. **Preserve the case.** [Move or resume it offline](../companions/discovery/CASES.md#hand-off-a-case-and-the-next-experiment), compare revisions with `diff` and use `next` to identify outstanding work. Save the method separately to try it on another model.

## Try a negative decision, then a linked proof

Two panels require the same rational coefficient to equal 1 and 2. Subtract the first row from the second. The left side is zero and the right side is one. That contradiction **completes a decision** about existence. A request to exhibit a common coefficient remains unmet. [Read the four possible objectives](READING-RESULTS.md).

With the MCP 0.12.0 wheel installed, run `python -IB verification/measurements/workflows/tasks.py` from the repository root. It also checks an all-level result for a two-state weighted shift, then changes one coefficient to confirm that the original proof no longer applies. For a linked derivation, [follow J01](LINKED-WORKFLOWS.md) and require the same vector on both panels. [Browse the 107 workflow resources](../companions/mcp/README.md#get-guidance-inside-a-client) or ask `engine_status` for `find:one vector for all panels`.
