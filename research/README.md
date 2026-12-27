# Research experiments and replay

[Documentation](../docs/README.md) · [Study protocols](PROTOCOLS.md) · [Cellular automata](PROTOCOLS.md#learning-and-reuse) · [Repository benchmarks](../docs/PERFORMANCE.md#research-benchmarks) · [Integration checks](../qa/integration/README.md)

Use the [solver guide](../docs/RECURRENCE_SOLVERS.md) to choose a recurrence method, or [run a checked filter](../docs/RESEARCH_METHODS.md#first-result-in-three-commands) to see a proof constructed and checked. These experiments run from a source checkout. The [crate catalogue](../docs/API.md#rust-packages-and-entry-points) lists the separate Rust libraries.

Use the [post-58 results](../verification/measurements/2026-12-27-followup/README.md) for the latest paired measurements. Exact fallback verified 1,400/1,400 recurrence models. In a separate study, 39 of 46 [sequence forecasts](../verification/research/SEQUENCES.md) matched the next 48 terms, six failed later and one case received no prediction. These post-reveal results leave the original blinded scores unchanged.

The [earlier 27 December rerun](../verification/measurements/2026-12-27/README.md) timed the disclosed inputs again and checked the results against the original records. Follow the original protocols to see what the solver could access.

## Extend an earlier experiment

[Six research kits](kits/README.md) connect the earlier studies to their follow-ups. Start with [ambiguous recurrences](kits/archive/README.md), [hidden rank](kits/spectral/README.md) or [finite stability](kits/finite/README.md). Then test [all critical ring lengths](kits/stability/README.md), [common live sites](kits/overlap/README.md) or [stacks of cycles](kits/graphs/README.md). Use the [checkout walkthrough](../docs/END_TO_END.md#replay-the-research-kits) for one command that checks all six.

## Run a current method

| Question | Entry point | Evidence to keep |
| --- | --- | --- |
| Which premises survive a transfer from Zeta-23 or Beilinson–Soulé? | [Replay the three cases](../docs/RESEARCH_METHODS.md#check-a-transfer-in-the-current-checkout) · [Test the assumptions](../docs/RESEARCH_EXTRACTION_MAP.md#post-alpha8-transfers) | Keep the expected goals separate from the witnesses. Record the cap implication and geometric labels still needed. |
| Does reusing a filter save work on my model? | [Change the initial state](../docs/MATHEMATICAL_COMPANIONS.md#reuse-a-method-on-a-changed-model) · [Planner](../companions/mcp/PLANNER.md) | Compare with direct search on the same target. Keep the verified taps, handoff and work counts for both routes. |
| Which method works on my sequence? | [Matched recurrence benchmarks](recurrence-benchmarks/README.md) | Inputs or generators, per-case outcomes, timing definitions and controls. Compare solvers with the same model assumptions and verification target. |
| Can a learned law help on a new orbit? | [Screened worker](../docs/RESEARCH_METHODS.md#screened-recurrence-search) · [Rust transfer example](../docs/MATHEMATICAL_COMPANIONS.md) | The original model and its identifier, the coefficients, the minimum-degree certificate and the search record. A sample-only answer is a proposal. |
| Does a ratio law explain the next terms? | [Factorial example](../docs/RESEARCH_METHODS.md#try-a-factorial-prefix) · [Prediction and identity checks](recurrence-benchmarks/poly/README.md) | Withheld terms measure prediction. A supplied generating rule lets the checker establish a polynomial identity. |
| Can I replay a bound, ordered sum or counterexample? | [Research methods](../docs/RESEARCH_METHODS.md) · [Case inventory](../qa/integration/README.md) | The original goal, witness and policy. Keep the weight file for streamed sums. An obstruction record names the specific inference it challenges. |

## Read the original studies

These studies preserve their original task sets, methods and scoring rules. A rerun after disclosure checks reproducibility. Use the linked study instructions for the exact dependencies, input commitments and working directory.

| Study | Question | How to interpret the result |
| --- | --- | --- |
| [Structure discovery](autonomous/README.md) | Can a smaller state preserve the requested output? | All 72 original ranks matched. A discrepancy in operator order affected 17 controls. The [order audit](autonomous/ORDER.md) retains the original results alongside the correction. |
| [Generated laws](theorems/README.md) | Can a candidate be proved against the supplied model? | The recursive Rust arm verified 50 of 71 tasks. The 24 generated Lean trajectory proofs are a subset of those results. |
| [Method accumulation](accumulation/README.md) | Can a verified law supply a filter or coefficient pattern for another system? | The study found a specific transfer chain. At generation ten, the learned methods verified 34 of 50 cases. Full Hankel and rational Berlekamp–Massey each verified all 50. |

The historical accumulation replay uses its original policy. The newer [screened search](accumulation/screened.py) can use the same recorded state, skip nonminimal matches and retry eligible misses with full Hankel. Its results belong to a separate comparison. The [performance guide](../docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) records both search and verification costs.

## Reproduce a result

Run these quick checks on Linux with Python 3.12 and the packages specified by the original studies. Start at the repository root. Record `git rev-parse HEAD` and the selected toolchain. The theorem and accumulation studies carry their own pinned native sources.

```sh
python3 -IB research/theorems/replay.py --quick
OPENBLAS_NUM_THREADS=1 python3 -IB research/accumulation/reproduce.py --quick
```

### Replay the original structure study

The structure launcher verifies the files listed in its [native manifest](autonomous/NATIVE.sha256) before it runs, even in quick mode. Several of those files have changed since alpha.2. Use the [alpha.2 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.2) to extract the study with its matching dependencies into a temporary directory. This keeps the current source tree intact.

```sh
archived=$(mktemp -d)
git archive v2.0.0-alpha.2 Cargo.toml Cargo.lock LICENSE NOTICE \
  companions/discovery profiles/arbitrary-precision src research/autonomous \
  | tar -x -C "$archived"
python3 -IB "$archived/research/autonomous/replay.py" --quick
```

A successful run ends with `Replay finished successfully.` For the full study, follow the [reproduction instructions](autonomous/README.md#reproduction) in the extracted directory. The [alpha.4 measurements](../verification/measurements/alpha4/README.md#comparisons-with-conventional-methods) describe the separate comparisons with newer components.

### Compare methods

For the newer solver comparisons, use the [benchmark replay instructions](recurrence-benchmarks/README.md). For claims that extend beyond the observed tests, follow the [theorem registry](../THEOREMS.md) to the hypotheses, written argument or Lean declaration. The [novelty review](../NOVELTY.md) identifies the established techniques behind the experiments.
