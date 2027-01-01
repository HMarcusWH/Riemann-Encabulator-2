# Riemann Encabulator 2 over MCP

> Use the [Alpha 15 checkout](../../docs/ALPHA15.md#select-the-source) to test locally. For versioned downloads and registry installs, check [publication](../../docs/RELEASE_STATUS.md#alpha15-release-evidence) first. [Alpha 13 downloads](../../docs/RELEASE_STATUS.md#alpha13-release-evidence) remain available.

**Candidate · [MCP 0.13.0 and Rust 2.0.0-alpha.15](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15)** · [Linux bundle](#use-the-tested-linux-bundle) · [Python installer](#install-the-wheel) · [Build from source](#install-from-source) · [Checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/SHA256SUMS)

[Check a compressed tower](#finite-absolute-shtukas) · [Compare timings and peers](../../verification/measurements/alpha13/README.md) · [Release checks](../../docs/ALPHA15_RELEASE_CHECKLIST.md)

To check a minimum over a projective boundary matrix, call `engine_status` in the linear or full profile with `{"guide":"projective:81:projection"}`. Send the returned `arguments` to `linear_affine_support`. The [six examples](LINEAR.md#projective-support-examples) show how to replay the evidence independently. The [complete census](../../docs/ISSUE-84.md) supplies the separate upper bound.

Use the twelve-tool `solver-composition` profile for single goals, linked review and [finite shtuka calculations](../../docs/INTEGRATED-48.md). The seven profiles expose 160 distinct names.

In the `solver-composition` profile, ask `engine_status` for `composition:contracted_convergence` to inspect automatic pivot selection, or `composition:variable_lag` for the changing-rank example. Save the original request, plan, proof and verification. Check them with a separate installation. The [campaign records](../../verification/measurements/alpha11/README.md) include fresh-session examples and deliberate stops.

Use an AI client to ask a mathematical question, try a method and check the returned evidence. Choose an installation based on which steps you need to run locally.

| What you need | Start here | Check |
| --- | --- | --- |
| Construct and replay proofs on Linux x86-64 or WSL2 | [Linux bundle](#use-the-tested-linux-bundle) · [Source installer](#install-from-source) | All 157 default tool examples must pass `--check-full`. |
| Review saved evidence on Windows, macOS or Linux | [Python installer ZIP](#install-the-wheel) · [Python base](#base-installation-on-windows-macos-or-linux) | 60 tools run with Python alone. Ask `engine_status` which backends are available. |
| Solve a single goal or join several premises | [Solver workflow](#solver-workflow-in-this-checkout) | The `solver` profile has nine tools. Choose `solver-composition` to add `composition_plan`, `composition_solve` and `linked_review` in this checkout. |

[Connect a client](#connect-a-client) · [First calculation](#try-a-mathematical-workflow) · [Workflow guide](#get-guidance-inside-a-client) · [Tool reference](#tool-reference) · [Troubleshooting](#troubleshooting)

## Install from source

Use **Linux x86-64** or a Linux environment such as **WSL2** on Windows. The full CI target is Ubuntu x86-64 with Python 3.12. Use Python 3.11–3.13 with pip and venv, a C linker (`cc`), standard Linux utilities and internet access. Allow 4 GB of free space for Lean plus space for the build, inputs and Python packages. Work in a directory you can keep. The full setup creates `.mcp-local` in the current directory.

For MCP 0.13.0, use the [release checkout](../../docs/ALPHA15.md#select-the-source). From the repository root, run the installer. It builds the worker and server from the same source.

```sh
python3 -I companions/mcp/install.py --full
```

<details>
<summary>Install the release from GitHub without a checkout</summary>

This [uv](https://docs.astral.sh/uv/getting-started/installation/) example uses the same commit for the installer and source. Set `REVISION` to the full 40-character commit SHA from the [Alpha 15 release](../../docs/RELEASE_STATUS.md#alpha15-release-evidence).

```sh
uv run --no-project --python 3.12 "https://raw.githubusercontent.com/HMarcusWH/Riemann-Encabulator-2/$REVISION/companions/mcp/install.py" --full --from-main --revision "$REVISION"
```

</details>

Add **`--codex`** to either command for automatic registration with an installed Codex CLI. It checks for an existing server named `encabulator` and refuses to replace it. Otherwise the installer leaves client settings alone and prints paths to four [configuration snippets](#connect-a-client).

The installer copies the engine and research inputs, provisions Python packages, builds seven executables, finds or installs Node.js 22+ and Lean 4.37.1, then runs **every full-profile example** and compares the results with [expected values and verdicts](src/encabulator_mcp/probes.json). It reuses Rust 1.100.1 when available or downloads a temporary private toolchain. If Node is missing or fails a check in the worker environment, setup installs a checksum-pinned private Node 24.19.0 wheel for compatible Linux systems. The official Lean ZIP is about 1 GB and is checked against a pinned SHA-256 digest. Keep any reused Node and Lean installations in place. The service needs no API key or running build process.

**Check success.** For this checkout expect **157 tools listed. 157 self-tests passed.** In `.mcp-local/self-test.json`, expect `ready` to be true and `unavailable` to be empty. Use these commands for another complete check and a native regression run.

```sh
./.mcp-local/venv/bin/encabulator-mcp --check-full
./.mcp-local/venv/bin/encabulator-mcp --example core_replay
```

<a id="use-the-tested-linux-bundle"></a>

### Compare independent Linux builds

The [release build](../../docs/ALPHA15_RELEASE_CHECKLIST.md#rebuild-the-linux-programs) uses Rust 1.100.1 with the `x86_64-unknown-linux-musl` target. With `ENCABULATOR_REPRODUCIBLE=1` the installer compiles the seven programs with the bundled linker, normalizes paths and checks the original Cargo locks. A second build in a separate directory must match byte for byte. Regular source installations use the host target. A matching program digest does not cover the Python environment, Lean installation or outer ZIP.

## Use the tested Linux bundle

After publication the MCP 0.13.0 bundle includes all 157 default tools, including `shtuka`. Use the separate [alpha.11 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.11) to reproduce an older 0.9.0 installation.

Download [`encabulator-full-linux-x86_64-0.13.0.zip`](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/encabulator-full-linux-x86_64-0.13.0.zip). Compare its SHA-256 with the [release checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/SHA256SUMS) before extracting it.

On a compatible x86-64 Linux system, open the extracted directory containing `bundle.json`. Check its revision against the [released commit](../../docs/RELEASE_STATUS.md#alpha15-release-evidence) and verify the files against the hashes listed in `bundle.json`. Keep `source.zip` compressed. Run the following command.

```sh
python3 -I install.py --bundle .
```

Use the installer included in the selected bundle. The bundle contains the tested native binaries and source. Python dependencies and missing Node and Lean runtimes still need an initial download. Use `--dest /path/to/a/new/folder` to put the installation elsewhere. Start the client in the Linux environment that owns the installation.

To reproduce the 154-tool alpha.9 environment, download the [MCP 0.7.0 Linux x86-64 bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.9/encabulator-full-linux-x86_64-0.7.0.zip). Compare its SHA-256 with the [distribution record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/mcp-distribution.json) and extract the ZIP. From the extracted 0.7.0 directory run `python3 -I install.py --bundle .`.

### Base installation on Windows, macOS or Linux

In a [release checkout](../../docs/ALPHA15.md#select-the-source), use Python 3.11+ with pip and venv. For PowerShell run `py -3.12 -I companions/mcp/install.py`. For macOS or Linux run `python3 -I companions/mcp/install.py`. The base installer provides 60 tools with Python alone and checks four calculations. All tool schemas remain discoverable. **Call `engine_status` to see which tools can run**. Use the full path above for native research and fresh Lean verification. The alpha.8 tag predates the planner and convention converter. The alpha.7 tag has MCP 0.5.0 with 134 tools.

## Connect a client

If you used `--codex`, restart Codex and check `codex mcp list`. The CLI registers the command and arguments. For long research or Lean runs, add `tool_timeout_sec = 480` inside the existing `[mcp_servers.encabulator]` block in your Codex configuration and restart. The full installer includes this setting in its manual `codex.toml` snippet. Other clients should allow at least eight minutes for the longest calls.

To use composition from the same installation, add `"--profile", "solver-composition"` at the end of the generated arguments array and reconnect. Verify the change with `engine_status`. For HTTP add `--profile solver-composition` to the server command. The twelve-tool session includes the single-goal solver and case reviewer. Keep the default session available if you also need analytical or recurrence tools.

For **manual stdio setup**, the client starts and stops the server. Choose one row. Open the corresponding file inside `.mcp-local`. If you already have a configuration, merge only the `encabulator` entry or TOML block. Preserve the other servers and avoid duplicate entries. The dot folder may be hidden in your file browser.

| Client | Generated file | Where to put the entry |
| --- | --- | --- |
| [Codex CLI or IDE](https://developers.openai.com/codex/mcp) | `codex.toml` | Add the `[mcp_servers.encabulator]` block to `~/.codex/config.toml` or the trusted project's `.codex/config.toml`. On Windows the default user directory is `$HOME\.codex`. Check with `codex mcp list`. |
| [VS Code with Copilot](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) | `copilot.json` | Add the entry to `mcpServers` in `~/.copilot/mcp-config.json` or in the workspace root's `.mcp.json`. Use the Copilot home override if configured. |
| Other clients with an `mcpServers` object | `mcp.json` | Add the entry under `mcpServers` in the client's local MCP configuration. |
| VS Code editor-managed Local configuration | `vscode.json` | Use the `servers` object in `.vscode/mcp.json` only if your existing setup uses that format. |

Restart the client or reload its MCP servers. Approve the local command after reviewing it. Select the **encabulator** tools in your session. Install in the same operating system or remote workspace as the client process. A web-only chat cannot read a local configuration file.

For a **manual configuration**, the generated command is the absolute path to `.mcp-local/venv/bin/python` on macOS and Linux, or `.mcp-local\venv\Scripts\python.exe` on Windows. Set the arguments to `["-IB", "-m", "encabulator_mcp"]`. Keep the command and each argument separate, including when a path contains spaces. Leave off `--check` and `--example` because both exit after a single run.

### Streamable HTTP on the same machine

For a client that accepts a URL, start the server yourself from the directory where you installed it. Leave that terminal open. Stop with Ctrl+C.

```powershell
.\.mcp-local\venv\Scripts\encabulator-mcp.exe --transport http --port 8765
```

```sh
./.mcp-local/venv/bin/encabulator-mcp --transport http --port 8765
```

Choose Streamable HTTP and enter `http://127.0.0.1:8765/mcp`. Test with the same calculation below. The listener binds to IPv4 loopback. A cloud service cannot reach it. This package provides no hosted endpoint, OAuth provider or legacy SSE endpoint.

On a shared machine, prefer stdio or set `ENCABULATOR_MCP_TOKEN` to a random secret of at least 32 visible non-space ASCII characters **before** launching HTTP. Supply the same secret as a bearer token in the client. Keep it out of project files, URLs and tool arguments. A client without the required token receives HTTP 401. An authenticated or unprotected browser GET returns 405. A Streamable HTTP client sends POST requests accepting both JSON and event-stream media types.

## Get guidance inside a client

A client that lists tools eagerly can open `tools/list` and choose `engine_status`. A host with deferred tool loading can search its own tool inventory for the same name. The host search is optional. For a tools-only client, ask `engine_status` for `find:one coefficient vector for every block`, then for `workflow:W17`. The latter returns the same workflow as `encabulator://workflows/W17`. If a tool is absent, reconnect to the appropriate profile and list tools again. The focused `solver` profile covers this example.

Both stdio and Streamable HTTP report the active profile at initialization or discovery. Read `encabulator://guide` or call `engine_status` with `{"guide":"start"}` for a short list of workflows, checks and recovery steps. The guide works in clients that can only call tools.

| Request to `engine_status` | Result |
| --- | --- |
| `{}` | Live backends, tool availability, limits and possible fallback routes. |
| `{"guide":"start"}` | Active workflows, their call order and what to verify. `tools_by_group` lists every advertised tool. Solver profiles include a method index and inline input caps. The composition profile adds the subject kinds. |
| `{"guide":"case_replay"}` | The selected tool's exact example `arguments`, requirement, runtime availability, independent check and offline route where available. Any advertised tool name works. |
| `{"guide":"workflows"}` | Browse 70 mathematical guides, eight convergence guides and eight linked investigations. The index separates tasks in this profile from handoffs. |
| `{"guide":"find","query":"How do I review a stored parametric certificate?"}` | Get at most three matches and a link to the stored example. Use the indicated profile. If the task is ambiguous, supply the missing inputs before choosing a theorem. |
| `{"guide":"review:parametric"}` | In `solver-composition`, check a complete stored proof with the producer absent. Send the returned arguments unchanged to `composition_solve`. Try a separate copy with `q[0]` changed from 2 to 3. Rejection leaves the changed question open. |
| `{"guide":"read:composition_solve"}` | Locate the claim and success flags in solve and check replies. A field guide or summary cannot replace the original proof. See [reading results](../../docs/READING-RESULTS.md). |
| `{"guide":"workflow:W12"}` | Keep original row labels, check the conflict, then verify the repair as a separate question. |
| `{"guide":"analysis:spectral-complement"}` | In `analysis` or `full`, get a runnable `prove_analysis` request. Use `analysis:<kind>` for any of the 20 analytical leaf types. Save the original goal for `verify_analysis`. |
| `{"guide":"graph:positivity"}` | Check strict positivity on a subinterval of a pencil that changes sign. Use `graph:<rule>` for any of the nine implications. Replay the original graph with `check_analysis_graph` and `scope=true`. |
| `{"guide":"graph:moment"}` | Join two adjacent energy windows in order and derive a literal moment. Retain the graph and its ordered parent IDs. |
| `{"guide":"graph:weil"}` | Rebuild a finite canonical source and check both spectral bounds. An optional portable proof covers only the shifted rational matrix. |
| `{"guide":"journey:J02"}` | Move from a sequence guess to a checked recurrence and its tail. The old `sequence:S02` alias still works. [Replay the original eight paths](../../docs/LINKED-WORKFLOWS.md). |
| `{"guide":"condition:parametric"}` | In `solver-composition`, derive a condition on two integer weights. See [family checks](../../docs/CONDITION-DISCOVERY.md) for all ten examples. |
| `{"guide":"solver:q_sparse"}` | A complete single-goal request, its adapter and the selected provider's prerequisites. The `full`, `solver` and `solver-composition` profiles cover 70 routes across 57 goal kinds. |
| `{"guide":"solver:auto_chain_exact"}` | A matrix exactness example with no pinned method. Try the two-attempt fallback below. |
| `{"guide":"composition:integral_schur"}` | A wrapped composition request, applicable rules, separate solve and check availability and the offline commands. Requires `solver-composition`. |

Send the returned `arguments` object to the named `tool`. Keep a separate copy before solving. For a new problem, replace the example data and set your own objective before seeing the output. A plan records possible operations. A checked negative result can meet a decision objective and leave a positive claim open. An exhausted budget leaves the question open.

Download the [searchable catalogue](../../docs/workflows/RE2_workflows.html) and its [JSON index](../../docs/workflows/RE2_workflows.json) from this revision. To rebuild both, run `python -IB companions/mcp/render_workflows.py --out NEW_DIR`
from this checkout with the matching wheel installed. Open `RE2_workflows.html` in a browser.
The accompanying `RE2_workflows.json` includes the live profile names. Tool guides probe the
selected dependencies. Use `engine_status` without arguments for the complete diagnostic.

The client can read `encabulator://workflows` or `encabulator://workflows/W17` when resources are available. With tools alone use `guide="workflows"` or `guide="workflow:W17"`. Use the `resume_investigation` prompt or `workflow:W60` to restore the original question, independent expectation, remaining budget and outstanding obligations. A profile change requires a new tool listing. Check-only examples cover all 42 composition subjects at computational scope. A formal request keeps its original evidence requirement throughout.

The [alpha.10 development measurements](../../verification/measurements/workflows/README.md) compare tool definition sizes, routing, worker costs and profile coverage. F07 and F08 describe offline proof requirements. Neither automatically turns finite data into an all-index result.

The catalog distinguishes installed executables from tested results. For example, `native_configured` checks the configured executable path. Use `--check-full` to run a mathematical example for every tool in the selected profile. In `case_adapters`, compare `generator_access` with each adapter's `generator_missing` and `missing` lists. They describe profile visibility, construction dependencies and replay dependencies respectively.

On a tool error inspect `recovery`. A suggested alternative still needs the applicable inputs and its own check against the original question. If the tool is outside the profile, reconnect with the suggested profile. If its backend is missing, use a supported independent checker with existing evidence or the listed offline command. A rejected proof requires investigation. Changing the objective or dropping a premise cannot validate it.

### Calculus workflows and linked questions

The catalog contains 88 W workflows, eight F entries and eleven J journeys. Completion returns at most 100 results per prefix. If `hasMore` is true, narrow the prefix to `W`, `F` or `J` to retrieve the remaining IDs. S names are aliases for guidance. They share the original J resources. See the [rendered directory](../../docs/workflows/RE2_workflows.html) for the full list and the [mathematical examples](../../docs/SOLVER_COMPOSITION.md#calculus-compositions) for independent requests.

| Ask `engine_status` for | What to do next |
| --- | --- |
| `workflow:W68` | In `solver-composition` follow `linked:J07` to check LP feasibility on the selected support. Minimality remains a separate claim. The generic `linked_review` example still uses J06. |
| `workflow:W71` through `workflow:W76` | Compare two energy conventions, check a spectral pair, bound a Green quotient, or join analytic and spectral evidence. W76 uses a common window. |
| `workflow:W77` through `workflow:W88` | Combine the new operations with moment, recurrence, tensor and linear methods. W87 and W88 include a formal child and require Lean. |
| `linked:J09`, `linked:J10` or `linked:J11` | Inspect the ordered common-window, strip or pole questions. Pass the original question and the checked prefix to `linked_review`. Keep missing obligations visible when changing sessions. |

Use `solver-composition` for the three composition and linked tools. Other profiles direct you to the matching profile. The `full`, `solver` and `solver-composition` profiles all expose 57 solver goal resources covering 70 methods. The [62 calculus operations](../../docs/SOLVER_CALCULUS.md) use the existing `goal_plan`, `goal_solve` and `case_replay` tools. Across all profiles, `case_adapters` lists 100 adapters. Check each entry for actual producer and reviewer availability.

## Finite absolute shtukas

Use the [Linux bundle](#use-the-tested-linux-bundle) or build the Python wheel and native executable from the same alpha.15 checkout. The `full`, `solver` and `solver-composition` profiles all expose `shtuka`. Python alone supports catalogue, planning, finite checks and evaluation of supported finite page evidence. A composed bundle goes through review, including the pinned compiler for formal checks. Look up `actions.solve` for the availability of the matching Rust producer.

1. Call `shtuka` with `{"action":"catalogue"}` for all 50 operations, or call `engine_status` with `{"guide":"shtuka:compressed_tower"}` for a runnable example.
2. Keep the returned `arguments`. Pass them to `shtuka` and read `evidence.result`. The example cancels one integral pair. The original rational block has differentials on pages 0 and 3. The reduced block has one on page 3. Both stabilize at page 4 and the original integral image test fails.
3. Pass the original `operation` and `data`, the complete returned `evidence` and `"action":"check"` to a separate installation. The reviewer reconstructs the source, the compression, both schedules, both crossing potentials and the translated tower checks. Each tower retains its theorem 8.2 obligation.

For the selected operation, inspect the guide’s `actions` and `capability.evaluate_composed`. A compatible runtime still needs the applicable handoff or schedule for the actual input. For a joined proof use `action="compose"` on the same input. Keep the bundle for `action="review"`. Use `action="evaluate"` for new objective lists and `action="plan"` for size and chunk estimates. The [integration guide](../../docs/INTEGRATED-48.md) covers chunk retries, partial selection, coverage and the exact Lean proof boundary.

For a separate formal follow-up, take each entry in `handoffs` from the independent check. Pass it unchanged to `composition_plan` and `composition_solve` under `solver-composition` with the pinned Lean compiler. The original and reduced differential laws and the integral contraction have separate proof requests. The `family_pages` request binds the chosen direct or crossing route to the registered filtered source. Verify the returned proof with `composition_solve` using `action="check"` and the retained request. Look for both `formal=true` and `objective_met=true`. These proofs have their own scopes.

Use a `batch` array for up to eight independent calls. Results keep their input order, including per-item failures. The [finite model guide](../../research/kits/shtuka/KIT.md#run-through-mcp) covers candidate selection, data limits, the registered indexed family and the distinction between page schedules and actual lifts.

## Solver workflow in this checkout

The [installed-client benchmark](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) produced 48 checked answers through the ten-tool `solver-composition` profile. A separate base-only installation reproduced all 48 receipts. Each stored pair supplies the original `request` and the complete `proof` for `composition_solve` with `action="check"`. [Compare transport timings](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#current-solver-and-transport-clocks).

Build the matching server and native executable from the same commit. The published 0.7.0 artifacts predate this workflow. The new `solver` profile advertises nine tools. A client with no native binary can still inspect the goals and independently replay another installation's evidence.

1. Call `case_adapters` with `{"adapter":"relation_member"}` or read `encabulator://solver/v1/relation.member`. Keep the original question and choose a success criterion.
2. Start with `encabulator://examples/goal_plan`. The two blocks require the same variable to equal both one and zero. Inspect the row and column counts.
3. Pass the same arguments to `goal_solve`. The finite decision succeeds with `member=false`. Add `"member":true` to the objective's `conclusion` and retry. The obstruction still checks and `objective_met` becomes false.
4. For inline delivery, send the original goal, expected digest, objective and returned evidence to `case_replay`. For offline delivery, reproduce the answer locally with the matching CLI and check its digest before portable replay. Check `objectives.complete` separately from the evidence check. The [solver guide](../../docs/SOLVER.md) includes the offline file workflow, all methods and verification boundaries.

For automatic exactness, send the arguments from `solver:auto_chain_exact` to both `goal_plan` and `goal_solve`. With `limits.max_attempts=1` the minor search is inconclusive. With the example's two attempts the solver can use `gap_witness` under the same work budget. Replay with `adapter="chain_exact"` and the original goal **without** adding a method. The witness establishes a one-dimensional gap. A failed minor search alone gives no such conclusion.

### Compose several checked steps

Start the matching server with `--profile solver-composition`. This opt-in profile adds `composition_plan`, `composition_solve` and `linked_review` to the nine solver tools. It has separate examples and probes. The analytical `composition` tools in the `analysis` profile retain their original contracts.

Read `encabulator://composition/v1` for the installed subject contracts, permitted rules, examples and the solver method IDs that have a `case_adapters` entry. A rule in this inventory still requires its premises and a successful replay. The `strategies` field in a `composition:<kind>` guide distinguishes alternatives for a single rule, including the direct and crossing routes for Boardman 8.2.

Compare `actions` (runtime availability) with `request_actions` (MCP actions for the sample's evidence level). The `composition:filtered_family` example requests formal evidence. Use `composition_plan` on MCP, inspect missing premises, and keep `formal=true`. The two offline commands in that guide already include `--lean`. Substitute the pinned compiler path. An installed translator still requires a successful kernel check.

1. Read `encabulator://examples/composition_plan`. Save the nested `request` independently as `REQUEST.json`. This example asks for a single vector satisfying both $u+v=1$ and $v=1$ over the rationals. A valid answer must use $u=0$, $v=1$ in both rows.
2. Call `composition_plan` with that example. Inspect the permitted operations and missing obligations. The attempt, byte and work estimates guide method selection. The plan makes no mathematical claim.
3. Call `composition_solve` with the same `request` and `"action":"solve"`. For a checked answer inspect `verification.rule`, `scope`, `assumptions` and `objective_met`. An open search reports missing obligations. A successful replay can still leave the requested objective unmet.
4. To check a result in another installation, call `composition_solve` with `"action":"check"`, the retained `request` and the complete returned `proof`. This action uses the Python checker without the native solver. Inspect `actions.check` and `actions.solve` separately in `encabulator://capabilities`. The top-level availability of the tool and the example probe refer to construction. `case_replay` checks individual research cases. The composition checker also reconstructs the permitted graph from the original question.

Use the `compress_integral` prompt for a guided example. For [integral compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) use `examples.integral_schur` from `encabulator://composition/v1`. The sample reduces a two-by-two integer matrix to multiplication by two. The solve response has `objective_met=true` and `verification.conclusion.image_member=false`. The independent check returns `conclusion.image_member=false` directly. Use `action="check"` for the separate computational review. To request a Lean certificate, set `objective.formal` before solving and run the offline commands in the guide. The native capability probe requires the installed registry digest to match the server.

### Interacting periods, quotient maps and towers

For each of these `engine_status` guides, use the returned `arguments` verbatim for `composition_plan`, then for `composition_solve`. The `compare_assemblies` prompt walks through changing the assembly and keeping the proofs separate.

| Guide | What to check |
| --- | --- |
| `composition:causal_complex` | All-zero pivot ranks ask for scalar then block selection. After compression, reversible polynomial shears can expose a delayed target. If compression fails, read `pivot_obstruction` and any `projected_target` separately. |
| `composition:presented_map` | A lift of the given element need not extend to a section. Check `member`, `surjective` and `section_status` separately. |
| `composition:integral_tower` | Report the stabilization time in whole periods. A nonzero derived-limit witness belongs to this tower. |

Use a wheel and native worker from the same checkout. The worker must advertise `block_pivot`, `shears` and `projection` in `causal_evidence`. An older worker can share the registry digest and still lack these operations. The independent Python review path remains available without the worker.

The [worked examples](../../docs/CAUSAL-COMPRESSION.md) include a completed product, a direct sum and a nonsplit extension. In the causal example, change only `assembly` to `direct_sum` and keep `objective="strong"`. The projected order-two classes obstruct completeness. The original `convergence` remains null. Asking for `compression` on that sum instead reports the infinite inverse of the selected pivot. Retain each request with its own proof.

Even when replay succeeds, respect `verification.conclusion.status`. Only `certified` meets the objective. Preserve the precise failure for `obstructed` and leave `unknown` open. If the plan lists `formal_instance` as missing, an offline retry cannot supply that translator. Keep the requested evidence level.

### What fits in the next replay call

A worker request and the serialized JSON-RPC message each have a 262,144-byte cap. A proof that fills the worker cap cannot fit its transport. For example, a 262,144-byte `composition_solve` worker payload needs 262,219 bytes with minimal legacy framing or 262,332 bytes with minimal modern framing. Before offering a replay inline, the solver reserves another 1,024 bytes above the larger template for client metadata, ID growth and encoding differences. The actual incoming message can use the entire cap.

Set `include_transport=true` on `goal_solve` or the solve action of `composition_solve` for `delivery.transport`. It gives the next tool, worker and client byte counts, available extra bytes, the replay argument digest and an offline command. Templates use numeric ID 0, compact UTF-8 and empty modern client capabilities. The digest covers key-sorted compact replay arguments with a final newline. The flag is a display option. Leave it out of saved solver CLI inputs and check calls. A compact offline receipt may omit the sizing details when the result budget is small.

Use the actual final body for a client check. With the retained composition request and complete proof, the installed helper builds a replay like this.

```python
from encabulator_mcp.limits import client_call

replay = {"action": "check", "request": request, "proof": proof}
body = client_call("composition_solve", replay, request_id="audit-✓",
                   metadata={"example.org/trace": "run-17"})
```

Send these bytes unchanged as the HTTP body or append a single newline on stdio. Modern HTTP clients also send the matching version, method and name headers. For a legacy initialized session pass `modern=False`. If a client serializes its own envelope, call `encabulator_mcp.limits.check_message(final_bytes)` after adding all metadata and before adding the line delimiter. If it raises a size error, use the offline command with the original inputs and compare digests. Never shorten the proof to force it through.

### Inline limits and offline replay

The inline limits are 16 nodes, depth 16, 32 attempts, 10 million construction units, 100,000 replay units and 65,536 bits. The request and the next proof replay each need to fit 256 KiB with their envelopes. The result can use up to 512 KiB. Smaller declared limits apply. Keep distant indices intact and use offline verification for large probes, a delivery receipt with `status: offline`, or a formal request. The receipt alone cannot establish the result.

Run the profile checks and the equivalent file workflow in a matching checkout. Replace the solver path with the installed executable. Keep `REQUEST.json` independent of the output directory.

```sh
encabulator-mcp --profile solver-composition --check-available
encabulator-solver compose-plan --request REQUEST.json
python -IB companions/discovery/composition.py solve --request REQUEST.json --out NEW_DIR --solver /installed/encabulator-solver
python -IB companions/discovery/composition.py check --request REQUEST.json --proof NEW_DIR/proof.json
```

For a formal request supply the trusted `--lean /installed/lean` option to both Python commands. Check the named theorem and its scope before drawing a conclusion about another presentation.

## Try a mathematical workflow

Use the `first_calculation` prompt in the default full profile or paste this into a connected client.

> Call the Encabulator tools. Add 1/2 and 1/3 with exact_arithmetic. Find the common live sites for times 15, 23 and 27 with rule90_intersection. Show both tool results.

Look for two real calls. The inputs are `{"operation":"add","operands":["1/2","1/3"]}` and `{"times":[15,23,27]}`. Expect **5/6** and **four sites at −11, −9, 9 and 11** for single-seed Rule 90 on the infinite line. Each successful call provides a structured object and matching JSON text. A rejected witness can be a successful tool execution. Read the mathematical status separately from MCP's `isError`.

For a complete recurrence example, give `discover_recurrence` the following input.

```json
{
  "matrix": [["1","1"],["1","0"]],
  "output": ["1","0"],
  "initial": ["0","1"]
}
```

1. Check for `verified`, order 2, coefficients `["1","1"]` and seed `["0","1"]`. The scope here is a single specified starting state.
2. Call `check_recurrence` with the original input and coefficients. Change one coefficient to `"2"` to see rejection. Omit the initial vector when seeking a law for all starts.
3. Call `forecast_recurrence` with the original coefficients, seed and `steps` set to 4. The next values are `["1","2","3","5"]`. Forecasts assume the supplied law. Fitting a sample alone leaves that law provisional.

For a sample without a model, `fit_recurrence` uses exact rational Berlekamp–Massey and checks the proposed law against every available residual. A match has scope `sample_only`. When a model law has a seed too large for the forecast input, the result reports `seed_omitted`. The verified law still holds in the reported scope.

For a proof, preserve the original goal independently. Read `encabulator://examples/verify_proof` and call `verify_proof` with that object. The first example establishes positive definiteness of the matrix `[["1"]]`. Keep the proof fixed and replace the goal matrix with `[["2"]]`. The checker rejects that proof even though the changed matrix is also positive definite.

### Test whether a saved law helps

With the native engine in the `laws` or `full` profile, try this request in a connected client.

> Read encabulator://examples/native_plan_recurrence. Keep a copy of the target and degree cap. Set count to 3, fit_budget to 4 and compare to true. Call native_plan_recurrence. Compare its goal with the saved question. If verified, pass its node as the sole entry in the nodes array of case_replay. Report the two search results, the scope and whether replay met the objective.

Expect `comparison.outcome` to be `planner_only`. The saved doubling law helps recover taps `["6","-5","1"]` from three observations. Replay should report `objectives.complete` for a minimal law on the given initial state. The [planner walkthrough](PLANNER.md) changes that state to expose a failed transfer. For independent review, [save the expected goal and objective before the search](../discovery/CASES.md#decide-what-the-calculation-must-establish).

### Exercise the full installation

1. Call `core_contracts` with `{"query":"Schur"}`. Use a returned `id` as `contract_id` for `core_replay`. With `"all"` the harness executes the 110 distinct mapped regression tests for all 207 core contracts. This checks finite fixtures. Read `binding.relation` to distinguish a supporting reference from a proved theorem.
2. Run `core_cookbook` with `{}`, then use a listed recipe. The native executable contains all 65 compiled examples. It compares actual output with the guide.
3. Call `domain_call` with `{"domain":"finite","operation":"expectation","args":[["1/3","2/3"],["1","4"]]}`. Expect an exact result of 3.
4. Send `lean_recurrence` the matrix and output row above with `"coefficients":["1","1"]` and no initial state. Check for `kernel_checked` equal to true. Change a coefficient and expect rejection.
5. Call `replay_study` with `{"suite":"kits"}` and inspect the six checks in the receipt. Allow up to seven minutes for long suites.

For a repeatable experiment from the **checkout root**, run the [full client test](tests/full_client.py) against a trusted installation. Adjust `--dest` if you installed elsewhere. Use a new filename for the optional report.

```sh
python3 -IB companions/mcp/tests/full_client.py --dest .mcp-local --save recurrence-check.json
```

The client starts the generated server from a temporary directory. For one four-state matrix, changing the observation from `[1,-1,2,0]` to `[1,-1,2,1]` raises the shortest law from order 3 to order 4. Discovery checks minimality. The independent Rust calculation agrees with 16 direct terms for each observation. Lean checks validity for every integer starting state. Both recurrence tools reject reuse of the short law on the changed observation before a new proof could be issued.

## Exact alternatives after a tool error

A failed tool call returns `isError: true`, readable `content[0].text` and a `structuredContent` object over both stdio and HTTP. The object contains `tool`, `code`, `message`, `mathematical_status: "undetermined"`, `recovery` and `alternatives`. Protocol errors such as an unknown tool still use JSON-RPC errors. A completed mathematical check can still reject a witness with `isError: false`.

Every registered tool has a recovery procedure. Read `recovery.action` and `instruction` for the failure, then `check` for the conditions specific to the tool. The object also names the required runtime, an example URI and, for a recognized domain operation, its positional signature. The catalogue exposes the same `recovery_actions` and per-tool `recovery_check` before a call.

1. Inspect `alternatives` on the **specific failed call**. An empty list means no route was established. Optional `blocked` entries explain failed checks. The `fallback_routes` list in `engine_status` and `encabulator://catalog` describes registered possibilities only.
2. Check `requires`, `can_establish` and `preserves_native_certificate` against the original goal. If you need native factors, a counts-only route is insufficient.
3. Issue the indicated exact calls yourself. Keep the original inputs, check each result and stop on failure. The server never retries, switches to floating point or returns a replacement proof in an error.

| Code | Interpretation |
| --- | --- |
| `ARITHMETIC_CAPACITY_EXCEEDED` | A typed arithmetic limit was reached. The optional `stage` identifies where it happened. |
| `INVALID_INPUT` | A schema or explicit input check failed. Correct the input. |
| `RUNTIME_UNAVAILABLE` | Check installation and backend availability. |
| `BUSY`, `TIMEOUT`, `RESOURCE_LIMIT` | A concurrency, time or resource limit interrupted the call. |
| `CERTIFICATE_REJECTED` | An internal certificate check failed. No alternative is inferred. |
| `TOOL_ERROR` | Unclassified failure, including text-only native errors from older installations. |

The catalogue lists 56 routes across 29 source tools. They apply only to specific arithmetic overflows or missing runtimes. For example, [inertia counts](CORE.md#recover-inertia-counts-after-overflow) can be recovered by leading minors or symmetric block pivots. A recurrence check must keep the original quantifier over initial states. A sample fit remains a proposal. A portable proof replay requires the same goal and a supported policy and supplies no Lean artifact.

A route checks its premises and the target request. The follow-up can still exhaust its own budget. If no route covers the goal, follow the recovery instructions and leave the question open. Install matching native and Python components for typed native errors.

For a new command, add its postcondition to [recovery.py](src/encabulator_mcp/recovery.py). To add a route, register a source tool, typed failure code, target tool and bounded checker in [fallbacks.py](src/encabulator_mcp/fallbacks.py). Check the premises in [reductions.py](src/encabulator_mcp/reductions.py) before returning instructions and certificate scope. Raise `Blocked` when they fail or cannot be decided within budget. Test the original failure, a successful follow-up and disqualifying cases. Never dispatch from error text.

## Tool reference

Every name below has a JSON input schema in `tools/list` and runnable arguments at `encabulator://examples/{name}`. Use the installed executable with `--example NAME` to run a sample without a client. Supply reduced rational strings such as `"-3/5"`. Some exact tools also accept bounded integers. Floating-point approximations cannot replace exact inputs.

| Area | Tools | Scope |
| --- | --- | --- |
| [Finite flags](#finite-absolute-shtukas) | `shtuka` | Exact flag geometry, jets, division, transport, conditions, tower and compression comparisons. |
| Installation and coverage | `engine_status`, `core_contracts`, `core_replay` | Availability, scope, mapped references and native tests. |
| [Finite Rust core](CORE.md) | `core_linear`, `core_schur`, `core_cookbook` and related tools | Parameterized calculations, checked witnesses and compiled examples. |
| [Six Rust profiles](PROFILES.md) | `arbitrary_*`, `finite_*`, `complex_*`, `multivariate_*`, `validated_*`, `lattice_*` | Large integers, combinatorics, exact complex arithmetic, polynomials, enclosures and integral modules. |
| [Native laws and memory](LAWS.md) | `native_*`, `historical_capability` | Discover, challenge, transfer and recheck models and snapshots. |
| [Recurrence planning](PLANNER.md) | `native_plan_recurrence` | Recheck a saved method, reserve a direct fallback and return independently replayable evidence for a verified law. |
| Conventions | `convert_convention` | Convert between matrix products and chronological singleton slots, or between ascending monic taps and recurrence coefficients. |
| [Proof domains](DOMAINS.md) | `domain_catalog`, `domain_call` | 149 entries across 37 modules. Request a domain for its signatures and example. |
| [Analysis and composition](COMPOSITION.md) | `compose_analysis`, `check_analysis_graph`, `discover_quotient`, `search_strategy` and related tools | Composition, scoped assumptions, exact quotient and dense strategy checks. |
| [Formal checks](FORMAL.md) | `lean_recurrence`, `lean_replay`, `lean_export`, `lean_receipts` | Fresh kernel checks for generated recurrences and named groups. Portable Mathlib/Zeta work supports export and archived receipts. |
| [Research archive](STUDIES.md) | `study_records`, `recheck_theorem`, `replay_study`, `screened_recurrence` | Inspect records, run named replays and submit new recurrence problems. |
| [Certified linear and polynomial algebra](LINEAR.md) | `linear_*`, `polynomial_*`, `parametric_solve` | Rank, kernels, solutions, relative gaps, batch reductions, block quotients with minimum slot supports, Smith form, LLL, minimum supports, bounded support exclusions and linear programs at research scale, plus factorization, gcd, resultants and parametric elimination over Q. Each answer is checked exactly before it is returned. |
| Linear conflicts | `linear_conflict` | An inclusion-minimal inconsistent row set in the original labels, with a deletion point per row, and the allowed one-edit repairs: excluded by a witness, or a forced value with uniqueness evidence. See [CONFLICTS.md](../discovery/CONFLICTS.md). |
| Exact finite calculations | `exact_arithmetic`, `exact_interval`, `exact_polynomial`, `exact_matrix`, `threshold_determinant`, `signed_mobius_sums` | Python rational arithmetic, elimination, observation witnesses, intervals and finite sums. Polynomial coefficients run from constant upward. |
| Discovery | `discover_recurrence`, `check_recurrence`, `fit_recurrence`, `forecast_recurrence` | Minimal laws for a finite model, sample proposals, reuse and conditional forecasting. |
| Simplest laws and next measurements | `law_min_support`, `distinguish_models` | The monic law with fewest taps, then lowest degree, with every cheaper support excluded; and the cheapest or most informative next observation between surviving candidates. See [LAWS-AND-OBSERVATIONS.md](../discovery/LAWS-AND-OBSERVATIONS.md). |
| Strategy | `solve_strategy`, `check_strategy` | Inline models including quotient, observability, structured polynomials, block decomposition, ordered words and positive-real filters. A checked filter optimum can also supply a portable proof. |
| Analytical receipts | `analytical_examples`, `prove_analysis`, `verify_analysis` | Twenty goal kinds. Use one supplied example or a batch, and replay the evidence against the retained goal. |
| Rank and positivity | `hidden_rank`, `signed_comb`, `trace_rank`, `trace_rank_bound`, `psd_budget`, `psd_budget_batch` | Finite certificates or conditional bounds. The billion-dimensional example returns a minimum rank of 999,900 using only five scalar inputs. |
| Enclosures | `signed_sum`, `gaussian_weights`, `eigenvalue_bracket` | Finite weighted sums, interval weights and smallest-eigenvalue bounds. |
| Affine matrix families | `affine_matrix_bound` | Positive definiteness of H(t) + E − cI over a whole parameter box, keeping shared parameters. Every vertex is certified by LDL, a weighted diagonal bound or sign corners; a failure returns a point, a remainder and a direction. See [AFFINE.md](../discovery/analysis/AFFINE.md). |
| Portable proofs | `verify_proof`, `build_goal`, `show_goal`, `plan_proof`, `admit_proof`, `verify_native` | Python replay, optional Node construction and admission, optional Rust receipts. |
| Six research kits | `rule90_intersection`, `rule90_spectrum`, `stern_moments`, `graph_stack`, `prefix_continuations`, `spectral_tail_rank`, `stability_certificate`, `replay_stability` | Exact queries, witnesses and checks. A stored constant is labelled `lookup_only` until replayed. |
| [Portable research cases](../discovery/CASES.md) | `case_summary`, `case_adapters`, `case_propose`, `case_replay` | [Generate and replay evidence](../discovery/CASE-PROPOSALS.md) with typed parents and explicit assumptions. Check `objectives.complete` separately from `replayed`. The first two calls only describe inputs and capabilities. |
| [Exactness and sparse proofs](LINEAR.md) | `linear_exactness`, `verify_sparse_linear` | Complementary minors or an explicit rational gap, and independent sparse replay with a retained goal and policy. |

These are bounded operations over the [discovery code](../discovery/README.md), [proof runtime](../proof-runtime/README.md), [verifier SDK](../python-sdk/README.md) and [research kits](../../research/kits/README.md). Portable arithmetic runs in Python. Use the [Rust libraries](../../docs/API.md) for lower-level operations and embedded targets. The server cannot execute arbitrary Rust, Lean, Python, shell commands or client-selected files. An open search, conditional bound or sampled recurrence carries only its stated scope.

### Batch independent requests

| Tool | Limits per request | Interpretation |
| --- | --- | --- |
| `exact_arithmetic_batch` | 1–128 `items` with `operation` and `operands` | `values` follows input order. |
| [`linear_program_batch`](LINEAR.md#exact-lp-conclusions-and-transport-limits) | 1–8 LPs | Each row has its own certificate and admission result. |
| [`native_plan_recurrence_batch`](PLANNER.md) | 1–64 targets | A shared source is admitted once. Every target requires a separate check. |
| `psd_budget_batch` | 1–128 unique IDs | An invalid premise is local to that item. |
| `goal_solve` | 1–8 complete requests in `batch` | Each goal keeps its objective, mode and limits. Identical native proposals can be reused. Each item runs independent replay. |
| `case_replay` | 1–8 cases in `batch`, each with up to 16 nodes | Each case keeps its own parents, assumptions, requested IDs and work limit. Works without a native producer. |

For the last two tools, pass only `{"batch":[…]}` with the usual single-call arguments as each entry. Read `items` in original order. Each row has a zero-based `index`, a `request_sha256` for the submitted entry, and either `result` or `failure`. A malformed item leaves its neighbours intact. Inspect `objective_met` or `objectives.complete` even when the item returns a result. Each row has an equal share of the 512 KiB response allowance. Retry a large item individually. See [independent batch replay](../../docs/SOLVER.md#independent-batches) for examples.

The worker enforces a single deadline and the ordinary request and reply size limits across the batch. Split an oversized batch. A malformed arithmetic or LP request fails the entire call. An open mathematical result remains open. Run `python -IB companions/mcp/tests/benchmark_checked_batches.py` from the repository root with the installed wheel to compare single calls and batches.

The [MCP 0.10.0 worker measurements](../../verification/measurements/alpha12/checked_batches.json) compare three alternating sweeps of the same examples. Each request starts one isolated worker. Every batch reply must match the single-call reference.

| Example | Median single call | Batch size | Median time per item in batch |
| --- | ---: | ---: | ---: |
| Exact arithmetic | 96.52 ms | 128 | 0.81 ms |
| Linear program | 106.79 ms | 8 | 15.96 ms |
| PSD budget | 112.93 ms | 128 | 0.88 ms |

Use batches to spread worker startup across independent inputs. The client waits for the entire reply. For example, the eight LPs took a median 127.71 ms together, longer than the single LP. These timings exclude MCP transport.

### Optional runtimes

The full installer records only server-owned paths in `venv/encabulator.json`. The ordinary command and both transports load those paths automatically. The base wheel has no bundled native executables or Lean distribution. A locally available Node.js 22+ enables proof planning and domain calls. The `stability` extra supplies NumPy and SciPy for certificate replay, including on systems without the Unix `resource` module. An operator can set `ENCABULATOR_VERIFIER` to an absolute path for the independent Rust verifier. Use `--check` for four base examples. Use `--check-full` to require every backend and exercise every example.

For a partial installation, run `encabulator-mcp --check-available` or narrow the test to a family with `encabulator-mcp --profile analysis --check-available`. Compare `passed` with `available_tools`. The report lists each unavailable tool and missing backend. A successful subset can still have `ready: false`.

The base count covers tools with a Python entry point. Some requests need additional engines. Consult `case_adapters` before selecting a generator. For example, generating support enlargement needs Rust, while replaying the supplied stage certificates uses Python. See [bounded LP and exact replay](LINEAR.md#exact-lp-conclusions-and-transport-limits) for the SciPy and native fallback conditions.

MCP supports bounded operations for each engine family. It does not expose every low-level Rust signature as a separate user-programmable function. It runs neither unrestricted source code nor historical performance campaigns. Research results distinguish stored evidence, fresh rechecks and new inputs.

## Other installation options

### Start in a checkout

For a quick trial with [uv](https://docs.astral.sh/uv/getting-started/installation/), run from the root of a current checkout.

```sh
uvx --python 3.12 --from . encabulator-mcp --check
uvx --python 3.12 --from . encabulator-mcp --example rule90_intersection
```

The example finds `[-11,-9,9,11]` and an overlap of `1/4` relative to the first row. The [project configuration](../../.mcp.json) uses uvx from the checkout root. Approve it only for a trusted checkout. If you already registered the private environment, keep just one entry. For a direct Git trial with uv and Git, the command below selects the alpha.15 tag after publication.

```sh
uvx --python 3.12 --from git+https://github.com/HMarcusWH/Riemann-Encabulator-2.git@v2.0.0-alpha.15 encabulator-mcp --check
```

### Install the wheel

Download the [Python installer ZIP](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/encabulator-mcp-0.13.0.zip) and compare its SHA-256 with the [release checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.15/SHA256SUMS). Extract it into a new directory. Inside that directory compare the installer, wheel and source archive with the enclosed `SHA256SUMS`. Run the commands for your platform. You can also build a wheel with `python -m build` at the release checkout root.

```powershell
Get-FileHash .\install.py -Algorithm SHA256
Get-FileHash .\riemann_encabulator_mcp-0.13.0-py3-none-any.whl -Algorithm SHA256
py -3.12 -I install.py --wheel .\riemann_encabulator_mcp-0.13.0-py3-none-any.whl
```

```sh
shasum -a 256 install.py riemann_encabulator_mcp-0.13.0-py3-none-any.whl
python3 -I install.py --wheel ./riemann_encabulator_mcp-0.13.0-py3-none-any.whl
```

To reproduce MCP 0.8.0, use the [alpha.10 installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/companions/mcp/README.md#install-the-wheel) and its [release checksums](../../docs/RELEASE_STATUS.md#alpha10-release-evidence).

Continue with [client configuration](#connect-a-client). If the artifact or installer is unavailable, [install from source](#install-from-source). For an existing isolated environment, its Python can install the wheel via `python -m pip install ./riemann_encabulator_mcp-0.13.0-py3-none-any.whl`. This manual pip route skips snippet generation. No PyPI publication is assumed.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing file or `pyproject.toml` | Open the extracted repository root. The Rust crates and tags before alpha.7 lack the MCP source. |
| Python launcher missing or venv fails | Use your Python 3.11+ executable in place of `py -3.12` or `python3`. Install pip and venv for that interpreter. Check network access to the Python package index. |
| Installer says the directory already exists | It refuses to overwrite an installation. Append `--dest .mcp-next` for a new folder. Substitute that folder for `.mcp-local` throughout this guide. |
| No tools after reload | Confirm the absolute Python path exists on the client host. Check the JSON key or TOML block, server approval and startup log. An idle stdio process waits for input. |
| Server exits immediately | Run the exact generated command and arguments with `--check` added only for diagnosis. Expect four passes. Remove the flag for normal service. |
| Full setup stops | Check free space, `cc`, package access, GitHub releases and the first failed self-test. On Linux, setup attempts to remove its own failed installation. Retry the same command if the folder is gone. If it remains, inspect it and use a fresh `--dest`. |
| Codex registration fails after installation | The tested installation and snippets remain. Check `codex mcp list` and use the manual setup above. Avoid adding a duplicate server. |
| Long calls stop early | Increase the client tool timeout. The full Codex snippet uses 480 seconds, which covers the 420-second study limit plus startup. |
| Full installation but only base features appear | Use the generated absolute command. The repository’s uvx shortcut starts a separate base environment. Check `engine_status` from the client itself. |
| HTTP fails | Check the port and `/mcp` path. Check bearer credentials for 401, Host and Origin for 403 and both accepted media types for 406. |
| A tool fails while the others work | Read `encabulator://catalog`, confirm the optional runtime, then compare the input with `encabulator://examples/{name}`. A busy worker can be retried. |

To **upgrade**, install a reviewed checkout or wheel to a fresh directory, rerun the example and replace the old server entry with the new one. To **uninstall**, stop the listener or disable the stdio entry, remove only that entry from the client and delete the dedicated installation folder after checking its contents. No global service is installed.

## Protocol and limits

Both transports publish structured output schemas for all 160 distinct tools. Validate successful replies against the selected tool's result shape. For a tool failure inspect the error code and recovery information. Preserve a checked `objective_met=false` reply as a mathematical result.

The default admits two running workers and returns `BUSY` when both are occupied. Pass `--queue` at server startup to admit up to two additional waiting calls in arrival order. A fifth simultaneous call can still return `BUSY`. Cancelling a waiting call removes it from the queue. A running slot remains occupied through worker cleanup. Use bounded retries and include the wait when measuring latency. The [load comparison](../../verification/measurements/alpha13/README.md) records completed calls, retries, proof equality and memory.


The server implements [per-request discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) and [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) with JSON responses. It accepts the legacy initialization handshake for 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05 over stdio. Modern requests carry version and client capabilities in their metadata. HTTP also checks method, name and version headers. The two transports share the same tool registry. The server advertises only the supported features.

- Read `encabulator://catalog` for groups, runtime indicators and limits of the advertised tools. Read `encabulator://kits/{key}` with one of `archive`, `finite`, `graphs`, `overlap`, `spectral` and `stability` for the six study notes. Request completion on the name in the example URI template. Resources are read-only. Relative links and reproduction commands in the study notes refer to the [complete research checkout](../../research/kits/README.md).
- **Profiles.** Start the server with `--profile solver`, `solver-composition`, `linear`, `laws`, `analysis` or `formal` to advertise one family. The default `--profile full` lists the stable inventory of 157 tools. Use `--profile solver-composition` for `composition_plan`, `composition_solve` and `linked_review`. A profile filters `tools/list`, prompts, completion, examples, `engine_status`, the catalog and its fallback routes the same way on both transports. When you call a tool outside the active profile, the server refuses the call and returns `implemented: true` with a suggested profile that advertises it. Each profile keeps `engine_status` and its family's checker. `--example`, `--check`, `--check-available` and `--check-full` honor the selected profile. The quick check runs four probes. The available check skips missing engines and lists them. The full check requires every advertised backend.

  | Profile | Advertised tools | Python base | Prompts |
  | --- | ---: | ---: | --- |
  | `full` | 157 | 60 | `audit_proof`, `challenge_pairwise`, `discover_law`, `first_calculation`, `resume_investigation`, `review_solver` |
  | `solver` | 9 | 7 | `first_calculation`, `resume_investigation`, `review_solver` |
  | `solver-composition` | 12 | 8 | `compare_assemblies`, `compress_integral`, `first_calculation`, `resume_investigation`, `review_solver` |
  | `linear` | 27 | 13 | `first_calculation`, `resume_investigation` |
  | `laws` | 30 | 15 | `discover_law`, `first_calculation`, `resume_investigation` |
  | `analysis` | 27 | 27 | `first_calculation`, `resume_investigation` |
  | `formal` | 18 | 9 | `audit_proof`, `first_calculation`, `resume_investigation` |

- Regenerate the table from the installed registry with `./.mcp-local/venv/bin/python -IB companions/mcp/tests/listing_benchmark.py guide`.
- **Capability summary.** `encabulator://capabilities` gives each advertised tool's group, backend, availability, scope, time limit, check, typed-output flag and offline route.
- **Typed outputs.** `linear_support`, `linear_exclude`, `linear_program` and `native_orbit` advertise a typed `outputSchema`: their success shape, including partial results such as an open exclusion or a failed proof admission, or the structured failure. The same contract covers `native_plan_recurrence`, `convert_convention`, `case_adapters`, `case_propose`, `case_replay`, `linear_exactness`, `verify_sparse_linear`, `goal_plan`, `goal_solve`, `composition_plan` and `composition_solve`. Measure the current listing size with `./.mcp-local/venv/bin/python -IB companions/mcp/tests/listing_benchmark.py typed`, and with `unconstrained` for the comparison.
- `review_solver` follows a shared-coefficient example through independent case replay. `compress_integral` checks a torsion-preserving reduction. `first_calculation` uses an example from the selected family. The other prompts appear when all required tools are advertised. Check runtime availability before using optional engines. Every profile includes `engine_status`, `convert_convention` and the four research case tools. The laws and formal profiles also include the portable fallback targets for `native_filter` and `lean_recurrence` respectively.
- A stdio client can stop a pending call with `notifications/cancelled` and its request ID. Closing stdin after the last request lets pending results finish. Disconnecting an HTTP request cancels its pending computation.
- A request is limited to 256 KiB. At most two fresh workers run concurrently, each returning up to 512 KiB. Most calls allow 25 seconds. Polynomial calls and `parametric_solve` allow 60 seconds. Linear tools, `case_propose`, `case_replay`, `verify_sparse_linear` and `composition_solve` allow 90 seconds. The screened, record and judgment tools allow 45 seconds, Lean kernel checks 180 seconds and study replays 420 seconds. Increase your client timeout for long calls. The MCP response also includes the JSON text copy. On Linux the worker has additional memory, CPU and file limits. Workers run with the operating-system permissions of the launcher. For larger receipts split batches or use the corresponding repository CLI.
- Do not expose the local listener directly to other networks. Host and Origin checks allow the configured loopback endpoint. No user arguments select executables. The optional native binary and the Node installation are part of the operator's trust boundary.

## Reproduce the installation tests

From a clean checkout in a virtual environment with Node 22+, build a wheel and run the installed client tests. The checks use the Python MCP SDK for the initialized protocol and separate raw requests for the 2026 protocol.

```sh
python -m pip install build
python -m build
python -m pip install "dist/riemann_encabulator_mcp-0.13.0-py3-none-any.whl[test]"
python -IB companions/mcp/tests/installed_client.py -v
python -IB -m unittest discover -s companions/mcp/tests -v
```

The installer test needs network access or a populated package mirror. It starts the generated configuration from another working directory and replays the walkthrough. The [workflow](../../.github/workflows/mcp.yml) checks the source distribution and installed wheel on Linux and Windows. Run [Apple silicon compatibility](../../.github/workflows/macos-compatibility.yml) separately for macOS. Linux also checks both full installers, every tool through both transports, the research replays, and the project and Git launch commands. Optional integration tests skip when their backend is unavailable. The source distribution is a runtime extract. Use the checkout for the complete development tests.

To measure call latency, run `./.mcp-local/venv/bin/python -IB companions/mcp/tests/benchmark.py` from the checkout root. It warms eight representative tools once each, then times five serial calls per tool and verifies each result. The median covers 40 samples including worker startup and serialization. Server startup and transport time are excluded. Compare runs on the same host and interpreter under similar load. For a split by stage, run `./.mcp-local/venv/bin/python -IB companions/mcp/tests/stage_benchmark.py`. It times cold service start, interpreter start, single and batched `psd_budget` calls, and the stages of `linear_program`; see [Request stages and batching](../../docs/PERFORMANCE.md#request-stages-and-batching).
