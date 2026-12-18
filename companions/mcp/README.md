# Riemann Encabulator 2 over MCP

Run exact calculations, discover recurrence laws, check proofs and query six research studies from a local Model Context Protocol client. The base install runs **31 of 37 tools**. Six tools use [optional runtimes](#optional-runtimes). The server works offline after setup.

[Install](#install-from-source) · [Connect a client](#connect-a-client) · [Test a proof](#try-a-mathematical-workflow) · [Tool reference](#tool-reference) · [Troubleshooting](#troubleshooting)

## Install from source

Use [Python](https://www.python.org/downloads/) 3.11 or later with pip and venv, plus internet access for the initial download. Python 3.12 is a good starting point. The base install needs no Rust, Node.js, API key or administrator access. The MCP companion has its own version, **0.1.0**. The Rust tag `v2.0.0-alpha.6` predates it.

1. [Download the current source ZIP](https://github.com/HMarcusWH/Riemann-Encabulator-2/archive/refs/heads/main.zip) and extract it to a permanent folder. Open a terminal in the folder containing `pyproject.toml` and `companions`. If you prefer Git, use the commands below from a fresh directory.

   ```sh
   git clone --depth 1 --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git encabulator-mcp
   cd encabulator-mcp
   git rev-parse HEAD
   ```

2. Run the [installer](install.py) for your operating system. Choose **one** command.

   **Windows PowerShell** with the Python launcher and Python 3.12

   ```powershell
   py -3.12 -I companions/mcp/install.py
   ```

   **macOS or Linux**

   ```sh
   python3 -I companions/mcp/install.py
   ```

3. Look for **37 tools listed. 4 self-tests passed.** The installer creates a private environment under `.mcp-local/venv`, checks dependencies and writes `.mcp-local/self-test.json`. It checks exact addition, Rule 90, recurrence discovery and proof replay. No client settings change. Keep the installation in place because the generated snippets use absolute paths.

4. [Register the server](#connect-a-client), then ask for the [first calculation](#try-a-mathematical-workflow). The self-test runs inside the server. A successful tool call confirms that the client can reach it.

## Connect a client

For **stdio**, the client starts and stops the server. Choose one row. Open the corresponding file inside `.mcp-local`. If you already have a configuration, merge only the `encabulator` entry or TOML block. Preserve the other servers and avoid duplicate entries. The dot folder may be hidden in your file browser.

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

## Try a mathematical workflow

Use the `first_calculation` prompt or paste this into a connected client.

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

For a proof, preserve the original goal independently. Read `encabulator://examples/verify_proof` and call `verify_proof` with that object. The first example establishes positive definiteness of the matrix `[["1"]]`. Keep the proof fixed and replace the goal matrix with `[["2"]]`. The checker rejects that proof even though the changed matrix is also positive definite.

## Tool reference

Every name below has a JSON input schema in `tools/list` and runnable arguments at `encabulator://examples/{name}`. Use the installed executable with `--example NAME` to run a sample without a client. Supply reduced rational strings such as `"-3/5"`. Some exact tools also accept bounded integers. Floating-point approximations cannot replace exact inputs.

| Area | Tools | Scope |
| --- | --- | --- |
| Exact finite calculations | `exact_arithmetic`, `exact_interval`, `exact_polynomial`, `exact_matrix`, `threshold_determinant`, `signed_mobius_sums` | Python rational arithmetic, elimination, observation witnesses, intervals and finite sums. Polynomial coefficients run from constant upward. |
| Discovery | `discover_recurrence`, `check_recurrence`, `fit_recurrence`, `forecast_recurrence` | Minimal laws for a finite model, sample proposals, reuse and conditional forecasting. |
| Strategy | `solve_strategy`, `check_strategy` | Inline models including quotient, observability, structured polynomials, block decomposition, ordered words and positive-real filters. A checked filter optimum can also supply a portable proof. |
| Analytical receipts | `analytical_examples`, `prove_analysis`, `verify_analysis` | Twenty goal kinds. Use one supplied example or a batch, and replay the evidence against the retained goal. |
| Rank and positivity | `hidden_rank`, `signed_comb`, `trace_rank`, `trace_rank_bound`, `psd_budget` | Finite certificates or conditional bounds. The billion-dimensional example returns a minimum rank of 999,900 using only five scalar inputs. |
| Enclosures | `signed_sum`, `gaussian_weights`, `eigenvalue_bracket` | Finite weighted sums, interval weights and smallest-eigenvalue bounds. |
| Portable proofs | `verify_proof`, `build_goal`, `show_goal`, `plan_proof`, `admit_proof`, `verify_native` | Python replay, optional Node construction and admission, optional Rust receipts. |
| Six research kits | `rule90_intersection`, `rule90_spectrum`, `stern_moments`, `graph_stack`, `prefix_continuations`, `spectral_tail_rank`, `stability_certificate`, `replay_stability` | Exact queries, witnesses and checks. A stored constant is labelled `lookup_only` until replayed. |

These are bounded operations over the [discovery code](../discovery/README.md), [proof runtime](../proof-runtime/README.md), [verifier SDK](../python-sdk/README.md) and [research kits](../../research/kits/README.md). Portable arithmetic runs in Python. Use the [Rust libraries](../../docs/API.md) for lower-level operations and embedded targets. The server cannot execute arbitrary Rust, Lean, Python, shell commands or client-selected files. An open search, conditional bound or sampled recurrence carries only its stated scope.

### Optional runtimes

| Runtime on the server | Tools enabled | Test with `--example` |
| --- | --- | --- |
| Node.js 22+ on PATH | `build_goal`, `show_goal`, `plan_proof`, `admit_proof` | `plan_proof` |
| Trusted [Rust verifier](../proof-verifier/README.md#install-the-verifier) configured by absolute path | `verify_native` | `verify_native` |
| Linux with NumPy and SciPy | `replay_stability` | `replay_stability` |

For all 37 tools, use Linux with Python 3.12, Node.js 22+, rustup and a host linker. Run these commands in Bash from the source checkout after the base installation.

```sh
node --version
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 build --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir .mcp-local/native
export ENCABULATOR_VERIFIER="$PWD/.mcp-local/native/debug/encabulator-proof-verifier"
./.mcp-local/venv/bin/python -m pip install --only-binary=:all: numpy==2.3.5 scipy==1.17.0
./.mcp-local/venv/bin/encabulator-mcp --example plan_proof
./.mcp-local/venv/bin/encabulator-mcp --example verify_native
./.mcp-local/venv/bin/encabulator-mcp --example replay_stability
```

For stdio, set `ENCABULATOR_VERIFIER` in the MCP client's server environment to the same absolute executable path. A desktop app may have a different PATH and environment from the terminal. For HTTP, start the listener from that shell. The included JavaScript planner covers 11 families and needs no npm installation. The Rust verifier supports default, filter, bounds, complement and conditional policies. Complement restricts admission to three finite matrix rules. A conditional proof retains the allowed assumptions. Python replay supports default, filter and bounds.

The catalogue reports presence checks. Run the examples above to test execution. Optional tools stay visible and return a tool error if their runtime is unavailable. The remaining tools work independently. Tool calls never install software.

## Other installation options

### Start in a checkout

For a quick trial with [uv](https://docs.astral.sh/uv/getting-started/installation/), run from the root of a current checkout.

```sh
uvx --python 3.12 --from . encabulator-mcp --check
uvx --python 3.12 --from . encabulator-mcp --example rule90_intersection
```

The example finds `[-11,-9,9,11]` and an overlap of `1/4` relative to the first row. The [project configuration](../../.mcp.json) uses uvx from the checkout root. Approve it only for a trusted checkout. If you already registered the private environment, keep just one entry. For a direct Git trial with uv and Git, use the command below. Replace `main` with a reviewed full commit hash for reproducibility.

```sh
uvx --python 3.12 --from git+https://github.com/HMarcusWH/Riemann-Encabulator-2.git@main encabulator-mcp --check
```

### Install the wheel

Sign in to GitHub and open a successful **main** run in the [MCP workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/mcp.yml). Under **Artifacts**, download `encabulator-mcp-<commit>` for the revision you trust. Extract the archive and open its folder. Compare the wheel and installer hashes with the SHA-256 values in the Linux job log. Use the included `install.py` with the wheel from the same run.

```powershell
Get-FileHash .\install.py -Algorithm SHA256
Get-FileHash .\riemann_encabulator_mcp-0.1.0-py3-none-any.whl -Algorithm SHA256
py -3.12 -I install.py --wheel .\riemann_encabulator_mcp-0.1.0-py3-none-any.whl
```

```sh
shasum -a 256 install.py riemann_encabulator_mcp-0.1.0-py3-none-any.whl
python3 -I install.py --wheel ./riemann_encabulator_mcp-0.1.0-py3-none-any.whl
```

Continue with [client configuration](#connect-a-client). If the artifact or installer is unavailable, [install from source](#install-from-source). For an existing isolated environment, its Python can install the wheel via `python -m pip install ./riemann_encabulator_mcp-0.1.0-py3-none-any.whl`. This manual pip route skips snippet generation. No PyPI publication is assumed.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing file or `pyproject.toml` | Open the extracted repository root. The alpha.6 tag and Rust crates lack the MCP source. |
| Python launcher missing or venv fails | Use your Python 3.11+ executable in place of `py -3.12` or `python3`. Install pip and venv for that interpreter. Check network access to the Python package index. |
| Installer says the directory already exists | It refuses to overwrite an installation. Append `--dest .mcp-next` for a new folder. Substitute that folder for `.mcp-local` throughout this guide. |
| No tools after reload | Confirm the absolute Python path exists on the client host. Check the JSON key or TOML block, server approval and startup log. An idle stdio process waits for input. |
| Server exits immediately | Run the exact generated command and arguments with `--check` added only for diagnosis. Expect four passes. Remove the flag for normal service. |
| HTTP fails | Check the port and `/mcp` path. Check bearer credentials for 401, Host and Origin for 403 and both accepted media types for 406. |
| A tool fails while the others work | Read `encabulator://catalog`, confirm the optional runtime, then compare the input with `encabulator://examples/{name}`. A busy worker can be retried. |

To **upgrade**, install a reviewed checkout or wheel to a fresh directory, rerun the example and replace the old server entry with the new one. To **uninstall**, stop the listener or disable the stdio entry, remove only that entry from the client and delete the dedicated installation folder after checking its contents. No global service is installed.

## Protocol and limits

The server implements [per-request discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) and [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) with JSON responses. It accepts the legacy initialization handshake for 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05 over stdio. Modern requests carry version and client capabilities in their metadata. HTTP also checks method, name and version headers. The two transports share the same tool registry. The server advertises only the supported features.

- Read `encabulator://catalog` for groups, runtime indicators and limits. Read `encabulator://kits/{key}` with one of `archive`, `finite`, `graphs`, `overlap`, `spectral` and `stability` for the six study notes. Request completion on the name in the example URI template. Resources are read-only. Relative links and reproduction commands in the study notes refer to the [complete research checkout](../../research/kits/README.md).
- The four built-in prompts are `first_calculation`, `discover_law`, `audit_proof` and `challenge_pairwise`. Clients can invoke the same tools directly.
- A request is limited to 256 KiB. Each computation runs in a fresh worker with a 25-second deadline, two workers at a time and at most 512 KiB of serialized worker output. The MCP response also includes the JSON text copy. On Linux the worker has additional memory, CPU and file limits. Workers run with the operating-system permissions of the launcher. For larger receipts split batches or use the corresponding repository CLI.
- Do not expose the local listener directly to other networks. Host and Origin checks allow the configured loopback endpoint. No user arguments select executables. The optional native binary and the Node installation are part of the operator's trust boundary.

## Reproduce the installation tests

From a clean checkout in a virtual environment with Node 22+, build a wheel and run the installed client tests. The checks use the Python MCP SDK for the initialized protocol and separate raw requests for the 2026 protocol.

```sh
python -m pip install build
python -m build
python -m pip install "dist/riemann_encabulator_mcp-0.1.0-py3-none-any.whl[test]"
python -IB companions/mcp/tests/installed_client.py -v
python -IB -m unittest discover -s companions/mcp/tests -v
```

The installer test needs network access or a populated package mirror. It starts the generated configuration from another working directory and replays the walkthrough. The [workflow](../../.github/workflows/mcp.yml) checks the source distribution and installed wheel on Linux, macOS and Windows. Linux also builds the trusted Rust verifier, provisions the stability extras and tests the project and Git launch commands. Optional integration tests skip when their backend is unavailable. The source distribution is a runtime extract. Use the checkout for the complete development tests.
