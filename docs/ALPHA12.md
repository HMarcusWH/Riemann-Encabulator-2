# Install and check alpha.12

**[Rust 2.0.0-alpha.12 and MCP 0.10.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.12)** · [Rust packages](GETTING_STARTED.md#install-from-cratesio) · [Linux bundle](../companions/mcp/README.md#use-the-tested-linux-bundle) · [Python wheel](../companions/mcp/README.md#install-the-wheel) · [Checksums](RELEASE_STATUS.md#published-downloads)

## Select the source

The [release commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c) is the merge of [PR #77](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/77). The tag `v2.0.0-alpha.12` identifies the same revision. Check the commit and tree against [the release evidence](RELEASE_STATUS.md#alpha12-release-evidence).

~~~sh
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git fetch origin 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
git checkout --detach 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/replay_profile_packages.py --check-manifest
~~~

Expect twelve matching manifests and lockfiles. The [package map](API.md#rust-packages-and-entry-points) covers the core, six profiles and five companions. The [native solver](../companions/solver/README.md) is a private consumer. Installing the core alone gives you the bounded operations.

## Try Rust from source

Install [Rust and a host linker](GETTING_STARTED.md#prerequisites). From the repository root, run the dependency-free example and the two commands. The companion builds may download locked dependencies.

~~~sh
cargo +1.100.1 run --offline --locked --example rational_arithmetic
cargo +1.100.1 run --locked --manifest-path companions/analytic-core/Cargo.toml -- hidden-rank 1000000000 100 100 100 1/100
cargo +1.100.1 run --locked --manifest-path companions/proof-verifier/Cargo.toml -- optimum-policy
~~~

Look for `5/6`, `999900` and the two optimum policy rules. For a separate application use [local path dependencies](GETTING_STARTED.md#install-from-a-local-checkout). For crates.io, pin direct dependencies together to `=2.0.0-alpha.12`, resolve the lockfile and [compare the verifier identity](RELEASE_STATUS.md#upgrading-a-rust-application).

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

## External Rust client

Download [solver-sdk.zip](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.12/solver-sdk.zip) and its [checksum](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.12/solver-sdk.zip.sha256). The SDK includes the Rust solver, a sample application and the F2 request. Install the [Python wheel](../companions/mcp/README.md#install-the-wheel) in a separate directory for the reviewer. Set `reviewer` to the absolute path of that environment's Python and `lean` to the absolute path of Lean 4.37.1. From the download directory run the following commands on Linux.

~~~sh
sha256sum -c solver-sdk.zip.sha256
unzip solver-sdk.zip -d solver-sdk
cd solver-sdk/application
cargo +1.100.1 fetch --locked
cargo +1.100.1 run --release --locked --offline -- "$reviewer" "$lean"
~~~

The application verifies F2 in Lean and replays the same receipt. [Public verification](RELEASE_STATUS.md#alpha12-release-evidence)
