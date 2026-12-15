# Roadmap

The [published alpha.3 release](RELEASE_STATUS.md#rust-packages) contains twelve Rust crates. The alpha.4 source candidate adds [finite research methods](RESEARCH_METHODS.md) and opt-in verification of positive-real filter optima and bounds. See the [integrated build](../INTEGRATED-BUILD.md) for what runs in a checkout.

## Current release work

Follow the [alpha.4 checklist](ALPHA4_RELEASE_CHECKLIST.md) for the final protected `main` commit. [Stage all twelve packages](RUST_CRATE_PREPARATION.md) on three hosts, qualify the bounded core independently and replay the research tests against the exact staging attempt. Review all three reports before the owner decides whether to publish.

The bounded-core proposal selects 202 contracts. The six optional Rust profiles, two standalone tools and three mathematical libraries have separate package checks. A stable release also requires independent evidence review (E6) and a recorded decision from the owner. [Current release status](RELEASE_STATUS.md) · [Production epoch procedure](../verification/epochs/README.md) · [Expansion status](EXPANSION_BUILD_STATUS.md)

## Questions raised by the recurrence benchmarks

The [solver comparison](RECURRENCE_SOLVERS.md) suggests the following experiments. They remain open and do not gate alpha.4.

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
