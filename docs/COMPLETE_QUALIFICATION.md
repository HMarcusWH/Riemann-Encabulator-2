# Complete automated release qualification

Run the commands below from the original 1.x checkout at the referenced revision. To qualify a 2.0 candidate, follow the [production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).

**Scope:** technical assurance for version 1.0.0-rc.1 only. No publication or independent admission. The original 52 frozen file identities and all 63 selected mathematical contracts are retained. The new E5 checks supplement the existing gates; no E0–E6 human disposition is waived.

## Workflow DAG

The original three platform jobs, reference-and-portability, traceability and Evidence report retain their existing checks and seven primary ZIP archives. The reporter records only the five exact primary predecessors. New downstream checks are explicitly DOWNSTREAM_PENDING in that intermediate inventory. A full workflow run is required; old or mixed-attempt artifacts cannot be reused.

| Job | Inputs and mandatory outcome |
| --- | --- |
| Archive reconciliation | The original seven completed provider ZIPs; SHA-256, exact identity and complete historical-checkout review in normal and optimized Python; corruption, missing, digest and attempt controls |
| Compiler API audit | Dated inspection-only nightly 2025-03-20, Rustdoc JSON format 42; exact public paths, nominal function/method type shapes, const/unsafe/async/ABI headers, fields, constants, variants and authored trait set; synthetic and blanket traits separated |
| consumer (three hosts) | Separate Cargo package outside the checkout; actual locally generated, inspected Cargo archive; exact version path dependency and only two resolved local packages; debug/release external executions of all frozen integration tests plus typed public-interface probes, expected privacy diagnostics and 18 executable guide programs per profile |
| Clean reproduction | Fresh hosted runner and checkout, empty independent target and Cargo home, offline stable build/test; exact reference/control/test sets, normal/optimized references and graph/API validation, package/source policy and doctests; deterministic graph digest compared |
| Final technical qualification | Twelve preceding jobs' actual provider results and all thirteen input ZIP identities; verifies six downstream record archives, matches original seven ZIP digests against the archive reconciliation record, compares scope, consumer archive and recipe evidence and identities, and writes a distinct final record |

There are thirteen job instances, including the final reporter. Final output is a fourteenth artifact, not an input to its own verification. A downstream job never relies on an attestation of itself. The final job's actual conclusion and artifact receipt must be inspected separately.

The compiler audit is a pinned-schema check of the represented public surface, not a proof of Rust compiler correctness or every possible generic lifetime relationship. The nominal shape specification is explicit in [compiler_api_contract.json](../verification/compiler_api_contract.json); lifetime-bearing Rustdoc signatures are retained in the record. The external [typed probes](../verification/consumer/api_probe.rs) compile 73 authored function/method signatures and 47 trait entries, verify public fields/variants and exercise non-static borrowed matrices. The eight frozen integration targets are copied to the external test crate; all 279 mapped reference markers and 65 negative-control records are reconciled to their owning tests in each profile. This is replay of the same selected mathematical tests from the customer interface, not an independent mathematical oracle. The private module and private-field construction probes must fail with their respective Rust diagnostic codes, not merely fail to build.

The core compiler remains stable 1.85.1, with existing MSRV 1.85.0 and compile-only bare-metal checks. The inspection-only nightly 2025-03-20 is rustc and rustdoc 1.87.0-nightly, commit `1aeb99d248e1b0069110cb03c6f1dcc7b36fd7f3` (2025-03-19). Its [exact Rustdoc JSON schema](https://github.com/rust-lang/rust/blob/1aeb99d248e1b0069110cb03c6f1dcc7b36fd7f3/src/rustdoc-json-types/lib.rs) declares format 42. The earlier format-41 source pin was not the nightly's actual compiler revision; the schema diff adds return-type notation. The adapter rejects other format versions and unsupported generic argument representations. Full verbose rustc and rustdoc identities, including matching hosts, are required.

## Evidence and authority

The read-only Actions token is confined to the archive and final reporters. Artifact downloads use provider IDs, check the exact run/attempt and archive bytes, and never forward the token to signed blob URLs. The original primary outcome reporter has the same existing read-only scope. No artifact contents are executed as scripts. Downloaded evidence is untrusted data; structural and provider-context consistency are not independently authenticated review.

After a successful run, inspect each job's actual results, the seven original ZIPs, the six downstream ZIPs and the final ZIP. The final record uses TECHNICALLY_QUALIFIED for successful technical checks only, and always retains BLOCKED / NOT_AUTHENTICATED and publication_authorized=false. If any gate fails, no successful final record is produced. Run a fresh full workflow if an attempt's original artifacts cannot be distinguished without mixing attempts.

For a separate independent reproduction, select the exact tested commit and run the complete workflow on the supported runners, retain provider metadata and independently obtained original archive bytes, and follow [the review procedure](INDEPENDENT_REVIEW.md). The [release checklist](RELEASE_CHECKLIST.md) still requires independent contract dispositions, ownership, notice and licensing confirmation, registry name availability and explicit owner authorization. A stable version change requires fresh evidence.

## Consumer package and docs

The current consumer package uses an explicit Cargo include allowlist. It contains the library, ordinary examples, all frozen integration tests and fixtures, consumer guides/API/specification/proof index, notices and citation. Host verification scripts, registry data, historical build plans and reviewer documents are not distributed by default; their frozen contents remain available in Git by immutable links. The [documentation checker](../verification/check_docs.py) compares all 161 authored API entries, 63 contract rows, 31 source rows, their registered roles and source links, 21 located Lean declarations and the three updated manuscript archives. It also checks the exact 18 recipe IDs, cookbook links and local heading anchors.

From a clean full development checkout with Python 3.12+ and the pinned Rust compiler:

```sh
python3 -B verification/check_docs.py
python3 -B -O verification/check_docs.py
python3 -B verification/test_docs.py
python3 -B -O verification/test_docs.py
cargo +1.85.1 package --list --offline --locked
python3 -B verification/check_policy.py package
```

The package check invokes local Cargo packaging without uploading or enabling publication. It validates the allowlisted files, generated manifest/lockfile policy, original manifest, VCS identity when emitted, raw payload bytes and safe archive member inventory, extracts to an isolated directory and checks library, all targets and doctests there. The separate consumer matrix imports the inspected archive's unpacked source through a path dependency and uses a fresh offline lockfile/target directory. It extracts the 18 complete marked Markdown Rust programs from that package and compiles/runs each as a separate consumer binary in debug and release. Assertions and exact stdout must succeed. This is 108 intended recipe executions across the six consumer host/profile combinations. All original mathematical replay, signature/trait probes and compile-fail privacy checks remain required.

The final reporter checks the exact expected package inventory and recipe source/output digest rows for each consumer profile, together with the original mathematical coverage. It does not claim that compressed archive bytes or timings must match between hosts. The archive SHA-256 and actual size are recorded as technical context for the inspected local file. No archive is uploaded to a crate registry. If local Cargo packaging fails, the technical gate fails; do not weaken the allowlist or publication restriction to bypass it.

The Cargo package listing is normalized from native Windows separators to repository-relative POSIX names before exact inventory comparison. Duplicate aliases, traversal, absolute paths and unexpected entries are rejected. Archive members and final evidence must already use canonical POSIX names; their path and byte checks are not relaxed. The repository links and consumer-package links are separate checks, including explicit reviewer-heading navigation. Frozen soundness documents, source registries and research history remain unchanged, and consumer links to omitted authorities use immutable repository URLs. Independent review must still confirm provenance and usability, including the [cold-start procedure](INDEPENDENT_REVIEW.md#cold-start-usability-review).

## Interrupted runs and fresh qualification

A cancelled, abandoned, skipped, timed-out, or otherwise unsuccessful job is not a successful mathematical execution. Provider status alone cannot establish whether the underlying cause was runner provisioning, user cancellation, an implementation defect, or another interruption. Inspect actual failed steps and runner logs; missing logs remain an explicit evidence limitation. An aggregate skipped matrix placeholder (for example, consumer) never substitutes for the three required host jobs.

The early reference job exercises provider-inventory diagnostic controls in normal and optimized Python. The primary reporter records actual non-success observations and reports missing or collapsed primary jobs without inventing their records. The final reporter inspects both current-run job and archive inventories before downloading anything. Its blocked diagnostic identifies missing/unexpected names, collapsed matrices, non-success classifications, observed failed steps, and the missing replay member names. It produces no successful final qualification record on an incomplete run. Exact job, run, attempt, source, digest, member and coverage requirements are unchanged.

If a run is interrupted, start a new full workflow run for the exact candidate (or push an explicitly reviewed repair). Do not rerun only failed jobs or reuse earlier-attempt artifacts; a new run ID and a complete single-attempt archive set are required. The original qualification workflow remains a mandatory three-host matrix with no waived macOS lane.

## Compiler schema and real-output preflight

The early reference-and-portability job installs the separately pinned inspection nightly and runs synthetic compiler controls and [compiler preflight](../verification/compiler_preflight.py) in normal and optimized Python. The preflight generates a temporary, no_std Rust regression crate with the actual Rustdoc compiler, compares an independently authored fixture inventory, and mutates real JSON output to exercise schema, visibility, re-export, argument/return, field/variant, generic argument and trait-classification rejection. It also materializes the actual Encabulator Rustdoc JSON and checks the full selected inventory before the downstream evidence barrier. No additional tracked manifest or Rust dependency is introduced.

The downstream compiler API audit remains mandatory. It logs the actual emitted format and private-inventory flag before inspection, binds the full compiler identities, and writes the original UTF-8 Rustdoc JSON text and its SHA-256 inside the existing compiler-api.json evidence record. The final reporter verifies the exact toolchain binding and digest, re-audits that raw output against the current frozen API inventory and nominal signature specification, and compares all derived fields. This is technical source-bound evidence, not independent review or a proof of the compiler. Actual complete CI success remains required.

Failure-only diagnostic ZIPs retain real fixture/library Rustdoc output if either compiler step fails. They are never accepted as a successful qualification archive or a replacement for a missing compiler record. Successful runs retain exactly the existing 14 output artifacts; no new job is introduced.
