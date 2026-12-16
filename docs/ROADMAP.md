# Roadmap

The [alpha.5 documentation release](RELEASE_STATUS.md#alpha5-release-checks) targets all twelve Rust crates. The [research tools](RESEARCH_METHODS.md) and [integrated build](../INTEGRATED-BUILD.md) include additional experiments, checks and datasets.

## Current release work

The bounded core has 202 selected contracts. The six optional Rust profiles, two standalone tools and three mathematical libraries have separate package checks. A future stable release needs evidence for the exact proposed tree, independent review and a recorded owner decision. See the [alpha.5 procedure](ALPHA5_RELEASE_CHECKLIST.md), [production epochs](../verification/epochs/README.md) and [expansion status](EXPANSION_BUILD_STATUS.md).

## Questions raised by the recurrence benchmarks

The [solver comparison](RECURRENCE_SOLVERS.md) suggests the following experiments. These questions remain open after alpha.4.

| Question | Evidence a future change should provide |
| --- | --- |
| When should a worker go straight to Hankel search? | Compare a proposed routing rule with direct search and the current fallback on mixed dense and sparse laws. Include the cost of deciding which route to take and check every result against its model. |
| Can the engine find the fewest nonzero coefficients? | Specify an order bound and demonstrate a lower bound on term count. A fit on supplied positions proves only that the proposed pattern works. |
| Can the engine repair a bad observation? | State the error model. Test ambiguous continuations and distinguish rejecting a fit from locating or correcting an error. |
| Can it infer recurrences with several indices? | Define the allowed shifts, boundary conditions and independent checks. Compare with established multivariate methods on the same inputs. |

## 1.x scope freeze and future research

The separate 1.x repository retains the original bounded scope and its
historical receipts. A correction to a preserved contract requires an
explicitly reviewed successor scope and fresh candidate evidence.

Any future additional operation needs a separately specified mathematical domain, error and resource contract, source correspondence or independent justification, exact references and adversarial controls. Prioritize concrete consumer needs.

The [1.x exclusion register](DEFERRED_OPERATIONS.md) records that historical package's boundary. The [2.0 limitations](LIMITATIONS.md) describe the successor core. Opt-in companions have their own manifests, resource contracts,
qualification lanes and independent admission decisions.

## History

The original milestone roadmap and all dated evidence remain available in [development history](HISTORY.md). They are not current execution receipts.
