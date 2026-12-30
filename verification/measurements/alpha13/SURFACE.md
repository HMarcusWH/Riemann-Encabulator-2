# Which public operations were exercised?

[Results](RESULTS.md) · [Repair ledger](AUDIT.md) · [Reproduction](README.md) · [Observation index](samples.json)

The Windows audit compares named operations and cases against the [normalized Alpha 12 inventory](samples/surface/prior.json). That inventory includes the original comparison archive’s SHA-256 and the digests of the source lists. The [build identities](samples/surface/builds.json) separate [the first build](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/1303772f6a00354ecd8839708681c8974f7b1d2b) and [the polynomial repair](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/da01f1c5bb0130352234783ed3ebb6b39654c884).

| What was compared | Alpha 12 | Alpha 13 | How to read the difference |
| --- | ---: | ---: | --- |
| [Public Rust functions and methods](samples/surface/rust.csv) | 1,055 | 1,069 | All previous declarations retained. Every current declaration recorded a function entry. |
| [Rust test identities](samples/surface/tests.json) | 861 | 870 | All previous tests retained across 16 manifests. Four ignored tests ran separately. |
| [Rust documentation examples](samples/surface/tests.json) | 23 | 28 | The five additions cover scale, ramp, prime modes and secant actions. |
| [Command-line fixtures](samples/surface/cli.csv) | 1,141 | 1,341 | The 200 additions cover 16 routes and 18 compositions. Six earlier CLI outcomes changed. |
| [Python SDK bindings](samples/surface/python-api.json) | 35 | 40 | Every previous binding kept its kind. The wheel exports 25 names at the root. |
| [Node callable bindings](samples/surface/node-exports.csv) | 232 | 228 | Four internal bindings are private. Every remaining binding returned at least once. |
| [Node constants](samples/surface/constants.json) | 13 | 13 | All values were read in the installed package. |
| [MCP action and mode choices](samples/surface/mcp-actions.csv) | 27 | 27 | All 31 primary and fallback calls succeeded at the protocol level. Four returned an open mathematical outcome. |
| [Other MCP selector cases](samples/surface/variants.csv) | 98 | 98 | All 48 enum values, 29 last-row checks, 11 snapshots, four all-length checks and six deliberate refusals passed. |

## Rust

The audit paired rustdoc declarations with LLVM entry counts by file, start line and column. The comparison across revisions uses manifest, source file, callable name and `const` status, ignoring line movement. It checks every local public function in the audited rustdoc lists that has a source span. It does not measure branch coverage, every monomorphization or semantic equivalence of arbitrary inputs.

Rust 1.100.1 ran the tests on Windows x86-64 GNU. The profiling build used matching LLVM 23 tools and an external compiler-rt profile runtime. The ordinary tests covered 1,024 entries. External consumers exercised the other 45. They included an independent 90-term enclosure of log 2, all six ramp endpoints, the exact work boundary, malformed events, a changed proof dependency and two Lean reviews. The comparison preserves tests with the same name in different binaries. Documentation examples use the item path and multiplicity so that a moved line does not count as a new example.

## Command-line compatibility

The identity of a case includes the executable, operation, fixture and arguments after normalizing temporary paths and directory separators. The driver uses the version 2 module names for the solver and composition worker. Each new solver route contributes eight calls across the CLI and worker. Each new composition contributes four planning and solving calls. The [semantic campaign](RESULTS.md) separately checks the proofs.

For the matrix `[7]` the rank is zero modulo 7 and one modulo 11. The CLI now refuses to check a certificate with a contradictory option, repeat a modulus, write a copy from `check` or accept a delta outside LLL. Six CLI calls changed from success to refusal. The native JSON worker also refuses the contrary modulus. See [the recorded matrix and verdicts](samples/surface/modulus.json) and the [regression test](../../../companions/mcp/tests/test_linear_options.py).

## Installed clients

The Python SDK adds `solver_capabilities`, `review_calculus`, `review_composition`, `SolverReview` and `SolverCapabilities`. The last is a `TypedDict`. Its construction returns a dictionary without a Python function-entry event. The audit explicitly constructed it, checked the types of its [eight fields](samples/surface/typed-dict.json) and compared them with the solver CLI. The replay also compared 1,001 mixed one-shot and batch requests across eleven worker starts.

The packed Node runtime exposes [45 public subpaths](samples/surface/node-api.json). The [blocked paths](samples/surface/blocked.json) are two internal modules and 39 test modules. The four former callable exports are `proposeSquares`, `factorSquare`, `solveSquare` and `solveSquareMany`. The audit attempted all 41 package imports and observed the export restriction. The public probes and 314 package tests recorded [50,433 calls and 1,720 exceptions](samples/surface/summary.json), including negative tests. `threeFullShift` returned false in every returning probe. All five [shape controls](samples/surface/boundaries.json) raised `ProofError`.

## How a client found the square-free mismatch

The [initial run](samples/surface/variants-before.csv) passed 97 of 98 calls. With `mode: "squarefree"`, the server returned the correct operation name, but the schema accepted only `"factor"`. The corrected [contract](../../../companions/mcp/src/encabulator_mcp/result_contracts.py) distinguishes the two modes and their certificate formats. The [mathematical checker](../../check_polynomial.py) now verifies exactly one witness per unordered factor pair before it reports pairwise coprimality. It rejects missing and repeated pairs, out-of-range indices and unsupported completeness claims.

The rebuilt wheel changed just those two payloads and its checksum record. Both modes passed on `(x-1)^2*(x+3)^3`. A [fresh session](samples/surface/mcp-fresh.csv) also reproduced a saved shtuka composition, accepted the finite control for its own objective and distinguished the formal schedule. The [standalone checker](verify_results.py) verifies identities, deltas and observations. It does not compile another build or authorize a release.
