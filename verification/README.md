# Verification and evidence

[Replay 48 solver proofs](measurements/pr64/README.md#replay-the-48-proofs) · [Alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce the alpha.9 and original studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

[Documentation](../docs/README.md) · [Build guide](../INTEGRATED-BUILD.md) · [Alpha.14 checks](../docs/ALPHA14_RELEASE_CHECKLIST.md) · [Alpha.13 benchmarks](measurements/alpha13/README.md) · [Alpha.12 checks](../docs/ALPHA12_RELEASE_CHECKLIST.md) · [Alpha.12 benchmarks](measurements/alpha12/README.md) · [Published alpha.11 evidence](../docs/RELEASE_STATUS.md#alpha11-release-evidence) · [Alpha.11 checks](../docs/ALPHA11_RELEASE_CHECKLIST.md) · [Published alpha.9 evidence](../docs/RELEASE_STATUS.md#alpha9-release-evidence) · [Contract index](../docs/adr/README.md)

The [end-to-end audit](end-to-end-audit.md) covers the path from an independent question to installed replay, transfer and performance measurement.

The [27 December rerun](measurements/2026-12-27/README.md) links the matched source revisions, raw timings and correctness controls. Recalculate the summary with `python3 -IB verification/test_measured_main.py`. The [documentation review](documentation-review.md) records how to check the guides against the code, release packages and historical evidence.

The [follow-up to PR 58](benchmark-closure.md) covers the 41 local integration groups across four shards and all 154 installed MCP examples. Recalculate the [follow-up measurements](measurements/2026-12-27-followup/README.md) with `python3 -IB verification/test_checked_performance.py`. The tests verify counts, receipt consistency and timing arithmetic without requiring another machine to reproduce the elapsed times.

## Choose a check

Run commands from the repository root in the matching checkout. Begin with [toolchain setup](../docs/GETTING_STARTED.md#prerequisites). A recorded result applies to its source, inputs and conditions.

| Question | Start here | What to inspect |
| --- | --- | --- |
| Can I reproduce the follow-up research? | [Six-kit replay](../research/kits/README.md) · [Study controls](../research/PROTOCOLS.md#follow-up-research-kits) | Input digests, example witnesses, independent checks and failed mutations |
| Can a user follow the instructions? | [Documentation checks](../CONTRIBUTING.md) · [Example runner](replay_documentation_examples.py) | Path and registry installs, expected output, changed goals and package boundaries |
| Do the Rust packages work together? | [Package rehearsal](../docs/RUST_CRATE_PREPARATION.md) · [Alpha.14 manifest](release-packages-alpha14.json) · [Component versions](../qa/calculus/versions.json) | Archive identities, imports, host tools and embedded builds |
| Does the method hold on the tested inputs? | [Research groups](../qa/integration/README.md) · [Study protocols](../research/PROTOCOLS.md) | Original inputs, positive cases, expected refusals and open cases |
| Where do the timings come from? | [Solver samples](measurements/pr64/results/closure.json) · [Alpha.9 samples](measurements/alpha9/samples) · [PR 58 follow-up](measurements/2026-12-27-followup/README.md) · [Alpha.4](measurements/alpha4/README.md) · [Benchmark guide](../docs/PERFORMANCE.md) | Revision, implementation, timed boundary and controls |
| How much is formalized? | [Lean checks](../docs/LEAN_CHECKS.md) · [Checker refinements](formal/README.md) | Theorem statements, implementation links and remaining hypotheses |
| What qualified for a release? | [Qualification epochs](epochs/README.md) · [Alpha.14 candidate](../docs/RELEASE_STATUS.md#alpha14-release-evidence) · [Alpha.13 evidence](../docs/RELEASE_STATUS.md#alpha13-release-evidence) · [Alpha.12 evidence](../docs/RELEASE_STATUS.md#alpha12-release-evidence) · [Alpha.11 procedure](../docs/ALPHA11_RELEASE_CHECKLIST.md) · [Alpha.9 procedure](../docs/ALPHA9_RELEASE_CHECKLIST.md) | Selection, source tree, three attempts and published checksums |

## From a contract to a source check

The [design records](../docs/adr/README.md) explain the intended mathematics. The links here distinguish implementation checks and tests against separately identified source material. Some records describe earlier prototypes. Use the named revisions for reproduction.

| Topic | Implementation or reference | Pinned source checks |
| --- | --- | --- |
| Arithmetic | [P16b.2 checked scalars](p16b2/README.md) | [P16b.2 Lean](source_audits/p16b2/README.md) |
| Gram and completion | [P17 production](p17-production/README.md) · [P17b prototype](p17b/README.md) | [P17a](source_audits/p17a/README.md) · [P17b](source_audits/p17b/README.md) · [X01 two translates](source_audits/x01/README.md) |
| Energy and trees | [P18b conservation](p18b/README.md) · [S02 exchange](s02/README.md) | [P23a stopping witnesses](source_audits/p23a/README.md) |
| Moments and exact systems | [X02 formulas](x02/README.md) · [P20a elimination](p20a/README.md) · [P22a metrics](p22a/README.md) | [P19 moments](source_audits/p19/README.md) · [P21c classification](source_audits/p21c/README.md) |
| Spectra and filtered forms | [P23b Abel sums](p23b/README.md) · [X14 minors](x14/README.md) | [S06 bounds](source_audits/s06/README.md) |
| Analytic decisions | [Independent reference](native_analytic_reference/README.md) | [Source replay](source_audits/native_analytic/README.md) |
| Factor-free modular algebra | [Profile evidence](profile_evidence/) · [B01](b01_reference.py) · [B02](b02_reference.py) · [B03](b03_reference.py) · [B04](b04_reference.py) · [B05](b05_reference.py) | [Profile sources](profile_sources.json) |

## Sources outside the bounded core

The nine contracts of the optional `integer-lattice` profile cite mathematical
sources that no core contract owns. [`theorem_map.json`](theorem_map.json)
cannot hold them: a `sources` row there needs a `bindings` row, `bindings` are
one-to-one with the core contracts of [`module_contracts.json`](module_contracts.json),
and [`BUILD_PLAN.md`](../docs/BUILD_PLAN.md) states that an unbound row gives no
coverage. [`production_scope.py`](production_scope.py) enforces it on every pull
request by regenerating the registry and comparing the bytes.

[`profile_sources.json`](profile_sources.json) is the profile-side registry,
with the same eight fields per row. `check_profile_anchors` in
[`profile_reference_source.py`](profile_reference_source.py) requires every
anchor of a profile evidence record to resolve against it, inside each
`b0*_reference.py --check` replay, and [`test_evidence.py`](test_evidence.py)
keeps the two registries disjoint and every registered row cited.

## Inherited finite contracts

These records follow the original implementation sequence. For current call signatures use the [API](../docs/API.md#inherited-1x-contracts).

[Core representation](soundness/core.md) · [Extended algebra](soundness/extended_algebra.md) · [Rational certificates](soundness/rational_certificates.md) · [Polynomials](soundness/polynomial.md) · [Block matrices](soundness/block_schur.md) · [Trees](soundness/tree.md)
