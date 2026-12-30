# Release candidate for Rust 2.0.0-alpha.12 and MCP 0.10.0

Build the [twelve packages](../verification/release-packages-alpha12.json), the private native worker and the MCP distribution from one commit. Keep the candidate separate from the [published alpha.11 downloads](RELEASE_STATUS.md#alpha11-release-evidence). The source contains the [integrated finite calculations](INTEGRATED-48.md). The published MCP 0.9.0 binary predates them.

## Test the installed client path

Use a fresh checkout. Follow the [MCP installation guide](../companions/mcp/README.md#install-from-source) for the full Linux environment. Build the wheel through the source distribution with `python -m build`. Install that exact wheel with its test dependencies into an isolated environment. Keep the matching executables, source and Lean 4.37.1 configured as in [MCP CI](../.github/workflows/mcp.yml). A system Python without the executables can only test the portable subset.

~~~sh
set -eu
python -IB -m encabulator_mcp --version
for profile in full solver-composition solver linear laws analysis formal; do
  python -IB -m encabulator_mcp --profile "$profile" --check-full > "check-$profile.json"
done
MCP_REQUIRE_ALL_TOOLS=1 ENCABULATOR_STUDIES_ALL=1 python -IB -m unittest discover -s companions/mcp/tests -v
~~~

| Check | Acceptance criterion |
| --- | --- |
| Catalogue | 157 default tools, 160 distinct across all profiles. The other six profiles list 12, 9, 27, 30, 27 and 18 tools in the order above. |
| Discovery | Every advertised prompt, resource and example resolves. Completions return at most 100 values and report the full count. A partial modern request cannot inherit a legacy session. |
| Failure handling | Check all eight failure codes per command and all 56 registered routes. Remove external engines, call every unavailable example and send malformed arguments to every tool. Preserve the original scope. No automatic retries. |
| Finite replay | Solve all 50 catalogue examples and check them on a producer-free installation. Reject altered inputs. Inspect each batch item separately. |
| Composed replay | Use the [joined calculation](INTEGRATED-48.md#running-a-joined-calculation) with the pinned compiler. Preserve operation, data, child proofs and objectives. Inspect unresolved criteria and outstanding obligations. |
| Delivery | Rebuild the Linux bundle and test it outside the checkout. Compare its identities to the release wheel, worker, compiler and source. Test both stdio and loopback HTTP. |

The protocol checks follow the official [per-request fields](https://modelcontextprotocol.io/specification/2026-07-28/basic), [transport headers](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), [tool results and errors](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) and [completion rules](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion). The [installed release tests](../companions/mcp/tests/test_release_contracts.py) exercise the worker boundary. The [route tests](../companions/mcp/tests/test_recovery.py) verify mathematical preconditions.

## Refresh the measurements

Follow the [candidate benchmark instructions](../verification/measurements/alpha12/README.md#reproduce) for changes to native kernels, batching, serialization or tool routing. Keep the measured commit with the samples. Compare input and expanded witness digests before using timings. Update the [performance guide](PERFORMANCE.md), [MCP batch table](../companions/mcp/README.md) and [integrated panel](INTEGRATED-48.md#local-comparison) together. Keep earlier records at their original revisions.

## Rehearse the Rust release

1. Run the [local archive audit](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) on a clean commit. Compare each normalized manifest, package guide, embedded target and installed command. Test an isolated consumer on Rust 1.85.0 and 1.100.1.
2. Run `python -B verification/replay_integration.py --shard delivery` with the [delivery prerequisites](../verification/research/delivery.py). Compare the nine filters on the native, WASI and Python consumers. Keep the old source identity with its original evidence.
3. Reconstruct the [production-3 selection](../verification/epochs/README.md#additive-production-epochs) from the reviewed alpha.10 predecessor. The 207 bounded contracts do not certify every research tool. Record the independent E6 review separately.

## Publication gates

1. Select the reviewed protected main commit. A merge creates a fresh archive identity. Rebuild and reconcile Linux, Windows and macOS packages for that same commit and attempt using [staging](../.github/workflows/profile-packages.yml). Check the summary with the [offline procedure](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate).
2. Bind [production qualification](../.github/workflows/production-qualification.yml) and the complete research integration replay to the candidate and reviewed staging attempt. Record any missing platform evidence.
3. Obtain the owner's publication decision for those exact attempts. The [publisher](../.github/workflows/publish-crates.yml) checks the source, dependencies and uploaded checksums. A local rehearsal never authorizes publication.
4. Verify the tag, twelve registry downloads, installer, wheel, source distribution, Linux bundle, solver SDK and checksums from clean consumer environments. Update the published download links and release evidence only after verification.
