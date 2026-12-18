# Riemann Encabulator 2 over MCP

Run exact calculations, discover recurrence laws, check proofs and query six research studies from a Model Context Protocol client. The server bundles the relevant Encabulator sources. The base installation gives **31 Python tools**. Six more use optional runtimes. Use `--check` to see the full catalogue and the requirements for each tool.

## Start in a checkout

Use a revision containing this page. From the repository root with [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, try

```sh
uvx --python 3.12 --from . encabulator-mcp --check
uvx --python 3.12 --from . encabulator-mcp --example rule90_intersection
```

The check runs four actual computations and exits. The second command finds 4 sites, `[-11,-9,9,11]`, with overlap `1/4` relative to the first row. The [project configuration](../../.mcp.json) launches the server from the checkout root. Approve only a checkout you trust. Without a checkout, use the [wheel installation](#install-the-wheel) or a pinned Git source.

To install directly from Git, use the full commit hash of a revision containing this package in place of `REVISION`. This requires Git and network access on first use.

```sh
uvx --python 3.12 --from git+https://github.com/HMarcusWH/Riemann-Encabulator-2.git@REVISION encabulator-mcp --check
```

### Install the wheel

Use Python 3.11 or later. These examples use 3.12. Download the tested wheel from the [MCP workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/workflows/mcp.yml) or build it from source. From its download directory run

```sh
python -m venv .venv
.venv/bin/python -m pip install ./riemann_encabulator_mcp-0.1.0-py3-none-any.whl
.venv/bin/encabulator-mcp --check
```

On Windows use PowerShell in the same directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\riemann_encabulator_mcp-0.1.0-py3-none-any.whl
.\.venv\Scripts\encabulator-mcp.exe --check
```

In a checkout you can pass `.` instead of the wheel filename to pip. Installation resolves Python dependencies. The installed server runs calculations offline. It has its own version and ships separately from the Rust crates. No PyPI publication is assumed.

## Connect a client

**Standard input and output** are the default. Start the server through the client. A terminal launch waits for newline-delimited MCP requests. Only protocol messages go to stdout. Never add `--check` or `--example` to the server command.

For clients with an `mcpServers` configuration, set an absolute path to the executable from the preceding installation. On Windows choose the executable under `Scripts` and use forward slashes or escaped backslashes.

```json
{
  "mcpServers": {
    "encabulator": {
      "command": "/absolute/path/.venv/bin/encabulator-mcp",
      "args": []
    }
  }
}
```

For [VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers) put the entry under `servers` in `.vscode/mcp.json` and add `"type": "stdio"` to the server object. For [Codex](https://developers.openai.com/codex/mcp/) use the following entry in your configuration.

```toml
[mcp_servers.encabulator]
command = "/absolute/path/.venv/bin/encabulator-mcp"
args = []
```

**Streamable HTTP** is an alternative for clients on the same host. Run the installed command with

```sh
encabulator-mcp --transport http --port 8765
```

Set the client URL to `http://127.0.0.1:8765/mcp`. The server binds to IPv4 loopback only. A browser GET returns 405 by design. A Streamable HTTP client sends POST requests with both JSON and event-stream media types in Accept. Responses here use JSON. Set `ENCABULATOR_MCP_TOKEN` to a random secret of at least 32 visible non-space ASCII characters before launch to require `Authorization: Bearer <secret>`. The token is optional on a single-user machine. Keep secrets out of project files and tool arguments. A legacy SSE endpoint, hosted service and OAuth provider are outside this package. A cloud client cannot reach your laptop's loopback address.

## Try a mathematical workflow

Ask the client to run the `first_calculation` prompt, or ask it to call `exact_arithmetic` with `{"operation":"add","operands":["1/2","1/3"]}`. The result is `{"value":"5/6"}`. Each successful call provides a structured object and matching JSON text. A rejected witness can be a successful tool execution. Read the mathematical status separately from MCP's `isError`.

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

Every name below has a JSON input schema in `tools/list` and runnable arguments at `encabulator://examples/{name}`. Use `encabulator-mcp --example NAME` to run a sample without a client. Supply reduced rational strings such as `"-3/5"`. Some exact tools also accept bounded integers. Floating-point approximations cannot replace exact inputs.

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

- **Node.js 22+** on the server PATH enables `build_goal`, `show_goal`, `plan_proof` and `admit_proof`. The included JavaScript planner covers 11 families. It needs no npm installation. Keep the planner input and original goal separate.
- **Rust** enables `verify_native` when the operator sets `ENCABULATOR_VERIFIER` to the absolute path of a trusted [proof verifier](../proof-verifier/README.md). Build the matching source or install the alpha.6 executable. The default, filter, bounds, complement and conditional policies are distinct. Complement restricts admission to three finite matrix rules. A conditional proof retains the allowed assumptions. For Python replay the available policies are default, filter and bounds.
- **Linux with NumPy and SciPy** enables `replay_stability`. Run `python -m pip install ".[stability]"` in the checkout with the server environment active, or install `numpy==2.3.5 scipy==1.17.0` into that environment. The optional numerical search proposes witnesses for exact replay.

Optional tools stay visible and return a tool error if their runtime is unavailable. The remaining tools work independently. The server never downloads or installs a runtime in response to a tool call.

## Protocol and limits

The server implements [per-request discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) and [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) with JSON responses. It accepts the legacy initialization handshake for 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05 over stdio. Modern requests carry version and client capabilities in their metadata. HTTP also checks method, name and version headers. The two transports share the same tool registry. The server advertises only the supported features.

- Read `encabulator://catalog` for groups, runtime indicators and limits. Read `encabulator://kits/{key}` with one of `archive`, `finite`, `graphs`, `overlap`, `spectral` and `stability` for the six study notes. Request completion on the name in the example URI template. Resources are read-only.
- The four built-in prompts are `first_calculation`, `discover_law`, `audit_proof` and `challenge_pairwise`. Clients can invoke the same tools directly.
- A request is limited to 256 KiB. Each computation runs in a fresh worker with a 25-second deadline, two workers at a time and at most 512 KiB of serialized worker output. The MCP response also includes the JSON text copy. On Linux the worker has additional memory, CPU and file limits. Workers run with the operating-system permissions of the launcher. For larger receipts split batches or use the corresponding repository CLI.
- Do not expose the local listener directly to other networks. Host and Origin checks allow the configured loopback endpoint. No user arguments select executables. The optional native binary and the Node installation are part of the operator's trust boundary.

## Reproduce the installation tests

From a clean checkout in a virtual environment with Node 22+, build a wheel and run the installed client tests. The checks use the Python MCP SDK for the initialized protocol and separate raw requests for the 2026 protocol.

```sh
python -m pip install build
python -m build
python -m pip install "dist/riemann_encabulator_mcp-0.1.0-py3-none-any.whl[test]"
python -IB -m unittest discover -s companions/mcp/tests -v
```

The [workflow](../../.github/workflows/mcp.yml) checks the source distribution and installed wheel on Linux, macOS and Windows. Linux also builds the trusted Rust verifier, provisions the stability extras and tests the project and Git launch commands. Optional integration tests skip when their backend is unavailable. The source distribution is a runtime extract. Use the checkout for the complete development tests.
