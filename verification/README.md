# Verification and evidence

[Alpha.5 technical review and protected-main handoff](../RELEASE_CONTROL.md)

[Documentation](../docs/README.md) · [Build guide](../INTEGRATED-BUILD.md) · [Release checks](../docs/RELEASE_STATUS.md#alpha5-release-checks) · [Contract index](../docs/adr/README.md)

## Choose a check

Run commands from the repository root in the matching checkout. Begin with [toolchain setup](../docs/GETTING_STARTED.md#prerequisites). A recorded result applies to its source, inputs and conditions.

| Question | Start here | What to inspect |
| --- | --- | --- |
| Can a user follow the instructions? | [Documentation checks](../CONTRIBUTING.md) · [Example runner](replay_documentation_examples.py) | Path and registry installs, expected output, changed goals and package boundaries |
| Do the Rust packages work together? | [Package rehearsal](../docs/RUST_CRATE_PREPARATION.md) · [Manifest](release-packages-alpha5.json) | Archive identities, imports, host tools and embedded builds |
| Does the method hold on the tested inputs? | [Research groups](../qa/integration/README.md) · [Study protocols](../research/PROTOCOLS.md) | Original inputs, positive cases, expected refusals and open cases |
| Where do the timings come from? | [Raw measurements](measurements/alpha4/README.md) · [Benchmark guide](../docs/PERFORMANCE.md) | Revision, implementation, timed boundary and controls |
| How much is formalized? | [Lean checks](../docs/LEAN_CHECKS.md) · [Checker refinements](formal/README.md) | Theorem statements, implementation links and remaining hypotheses |
| What qualified for a release? | [Qualification epochs](epochs/README.md) · [Alpha.5 procedure](../docs/ALPHA5_RELEASE_CHECKLIST.md) | Selection, source tree, three attempts and published checksums |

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

## Inherited finite contracts

These records follow the original implementation sequence. For current call signatures use the [API](../docs/API.md#inherited-1x-contracts).

[Core representation](soundness/core.md) · [Extended algebra](soundness/extended_algebra.md) · [Rational certificates](soundness/rational_certificates.md) · [Polynomials](soundness/polynomial.md) · [Block matrices](soundness/block_schur.md) · [Trees](soundness/tree.md)
