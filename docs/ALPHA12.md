# Alpha.12 from source

Rust **2.0.0-alpha.12** and **MCP 0.10.0** are release candidates. Use the same revision for the source, wheel, native executables and proof verifier. The [published alpha.11 downloads](RELEASE_STATUS.md#published-downloads) support earlier workflows. They lack the `shtuka` tool.

## Select the source

In a new directory, fetch the [guide revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b8695f0f80224e29d7a28995f56e26c64f0dea01) of the [candidate PR](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/77). To try a later candidate, replace both hashes with the same reviewed commit. Record the commit and tree below.

~~~sh
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git fetch origin b8695f0f80224e29d7a28995f56e26c64f0dea01
git checkout --detach b8695f0f80224e29d7a28995f56e26c64f0dea01
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/replay_profile_packages.py --check-manifest
~~~

Expect twelve matching manifests and lockfiles. The [package map](API.md#rust-packages-and-entry-points) covers the core, six profiles and five companions. The [native solver](../companions/solver/README.md) is a private consumer. Installing the core alone gives you the bounded operations.

## Try Rust before publication

Install [Rust and a host linker](GETTING_STARTED.md#prerequisites). From the repository root, run the dependency-free example and the two commands. The companion builds may download locked dependencies.

~~~sh
cargo +1.100.1 run --offline --locked --example rational_arithmetic
cargo +1.100.1 run --locked --manifest-path companions/analytic-core/Cargo.toml -- hidden-rank 1000000000 100 100 100 1/100
cargo +1.100.1 run --locked --manifest-path companions/proof-verifier/Cargo.toml -- optimum-policy
~~~

Look for `5/6`, `999900` and the two optimum policy rules. For a separate application use [local path dependencies](GETTING_STARTED.md#install-from-a-local-checkout). After publication switch direct dependencies together to `=2.0.0-alpha.12`, resolve the lockfile and [compare the verifier identity](RELEASE_STATUS.md#upgrading-a-rust-application).

## Check a compressed tower

For construction, follow the [full installer prerequisites](../companions/mcp/README.md#install-from-source) on Linux x86-64 or WSL2. Start in the checkout root with a fresh destination.

~~~sh
python3 -I companions/mcp/install.py --full
mcp=./.mcp-local/venv/bin/encabulator-mcp
"$mcp" --version
"$mcp" --profile solver-composition --check-full
~~~

Expect MCP 0.10.0 and twelve passing examples in this profile. [Connect a client](../companions/mcp/README.md#connect-a-client) using the generated configuration. The default profile and the smaller `solver` profile also support this calculation.

1. Call `engine_status` with `{"guide":"shtuka:compressed_tower"}`. Save the original `arguments` before handing them to the producer. Inspect `actions` for the installed capabilities.
2. Call `shtuka` with the saved arguments and `"action":"plan"`. Inspect the work estimate. Submit the original example for `solve`. Keep the complete evidence.
3. On a separate installation call `shtuka` with `"action":"check"`, the saved `operation` and `data`, and the returned `evidence`. One integral pair cancels. The rational schedules both stabilize on page 4. The integral image test fails.
4. For a joined proof use `compose` on the original input and `review` on its bundle with Lean 4.37.1. Use `evaluate` to test [additional objectives](INTEGRATED-48.md#running-a-joined-calculation). Check the scope of each child and all remaining obligations. Both translated towers still require theorem 8.2.

The [finite catalogue](../research/kits/shtuka/KIT.md#run-through-mcp) covers 50 operations. The [integration index](INTEGRATED-48.md) connects condition discovery, Boardman checks and Schur compression to the evidence each route returns. The [proof boundary](INTEGRATED-48.md#proof-boundary) explains which implications reach Lean.

## Choose a recovery path

| What you see | Next step |
| --- | --- |
| The tool is absent | Check the profile. Reconnect with `solver-composition` for `linked_review` and the two composition calls. |
| Construction is unavailable | Check the backend and the operation’s actions. The [Python base](../companions/mcp/README.md#base-installation-on-windows-macos-or-linux) can replay finite evidence. Formal review needs the pinned compiler. |
| An error proposes a route | Check its prerequisites and promised conclusion against your saved input. Only use the proposed arguments for the stated scope. No route runs automatically. |
| Evidence is rejected or an objective remains open | Check identity, input, premises and proof scope before trying another method. Keep the negative or unresolved outcome in the record. |
| A batch is partial | Read each item and preserve its original index. Retry only the indicated items and inspect unresolved rows separately. |

[Recovery reference](../companions/mcp/README.md#exact-alternatives-after-a-tool-error) · [Measurements and reproduction](../verification/measurements/alpha12/README.md) · [Release checklist](ALPHA12_RELEASE_CHECKLIST.md) · [Publication status](RELEASE_STATUS.md)
