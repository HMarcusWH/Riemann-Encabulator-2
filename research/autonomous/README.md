# Autonomous mathematical structure discovery

[Alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce the current and original studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

This is a research extension of the Riemann Encabulator alpha.2. Its central question is whether the solver can identify a smaller representation when the operator and requested observation are given but the reduction is hidden.

**Answer for the tested systems.** Yes for a bounded set of mathematical languages. The unchanged companion already discovers a minimal common invariant row space on small matrices. The Rust extension removes several implementation limits, but its mathematical reductions coincide with standard methods. The largest experiments require new adapters that know the input language. No evidence supports unrestricted autonomous discovery, mathematical priority or a general timing advantage over the best conventional alternative.

## Evidence at a glance

| Bank | Cases | Minimum rank correct | Proper reductions available | Both raw answers match | Strict successful reductions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original controls | 56 | 56 | 46 | 39 | 31 |
| Original scientific holdout | 16 | 16 | 15 | 16 | 15 |
| Fresh control draw | 56 | 56 | 46 | 56 | 46 |
| Reordered science models | 16 | 16 | 15 | 16 | 15 |

The portfolio produced a minimal linear certificate on all 72 original inputs. **17 control answers disagreed on the order of matrix application.** Keep the original strict 46 successful reductions out of 61 possible, including 31 of 46 on controls. Applying the frozen maps to both orders resolved all 17 discrepancies. A separately hashed amendment reversed only the evaluation loops. It preceded predictions on a fresh control draw. The science rerun presents the same models in a different order. It is not another holdout. See ORDER.md and order-results.json.

All original and follow-up inputs were generated independently of the solver from explicit mathematical definitions. The solver-only stages were given no labels, answers, decomposition or initial basis. Public formulas can reveal structure. The experiment uses procedural separation on one host. There is no external timestamp, formal information barrier or population-level inference. The two order conventions and all outcomes are now public.

## What is supplied

- **core/** contains the opt-in native Rust candidate service. It uses the repository's arbitrary-precision profile, exact common-denominator elimination, sparse actions, weighted partition refinement, canonical witness rows and shared projections. The no_std release crate and published manifests are unchanged.
- **solver.py** runs the actual existing companion and helper, the new portfolio, the direct big-integer Krylov ablation, the checked profile, the partition arm, a 64-bit budget and sparse direct queries. **verify.py** checks the mathematical claims without importing any candidate generator. **analysis.py** reconstructs the paired comparisons.
- **lab/** and **confirm/lab/** contain the revealed commitments, generators, source notes and independent references. **blind/** and **confirm/blind/** contain only the arrays presented to the solver. The two evidence directories retain raw timings, memory, exact answers, refusal status, proof bytes and freezes. See BANKS.md for details.
- **wide/** implements the explicit signed-cycle scan, independently regenerated input streams through 2^28, rank witnesses, edge perturbations and conventional comparisons. The 268,435,456-coordinate low case has rank four, a 67,108,864-fold reduction. One sign change gives full rank. Its two one-round timings are descriptive.
- **implicit/** identifies previously hidden spectral coincidences from scrambled local tensor factors, compares nine combinations and verifies exact answers at power 31. At 2^2048 states it certified ranks 2,049, 3,073, 4,096, 1,050,625 and 2^2048. The product description is given. No dense state was processed.
- **boundary/** proves intermediate ranks and 616 sharp finite-horizon approximation bounds. **ode/** includes a separate exact six-field CLUE comparison after disclosure. **spectral/** rediscovers a classical power-series recurrence using an external symbolic adapter and checks the 14 supplied finite Zeta-23 comparisons. The unbounded spectral obligation remains open.
- **ARCHITECTURE.md** describes the proof, complexity, implementation attribution and release recommendations. **PRIOR-ART.md** gives sources. **Encabulator-Discovery.html** is a standalone offline dashboard for the primary matrix, wide and tensor observations. The follow-up modules have their own raw records.

## Reproduction

> **Replaying from a later checkout?** First [extract the alpha.2 study and its matching sources](../README.md#replay-the-original-structure-study). The launcher checks [native dependency hashes](NATIVE.sha256) before it runs, even with `--quick`. Newer package manifests and helper sources have different hashes. Use the extracted `research/autonomous` directory for the commands below.

Use 64-bit Linux, Python 3.12, SymPy 1.14.0 and Rust 1.85.1 installed with rustup. From this directory run the following.

```sh
python3 -IB replay.py
```

In a repository checkout the launcher copies hash-matched local project files into an ignored native directory. The standalone evidence archive already contains those files. The default replay checks all four banks, error bounds, six polynomial fields, spectral certificates, implicit witnesses and the complete regenerated wide streams. The latter needs rustc, a linker, temporary space and at least a 256 MiB graph plus overhead. The Python-only command skips the wide replay.

```sh
python3 -IB replay.py --quick
```

For fresh native measurements, cache the exact dependencies of core/Cargo.lock first if needed. Only cargo fetch may need network access. The experiments build offline. CLUE is needed only to retime the separate polynomial supplement. Its own README specifies the pinned external checkout. Fresh aggregate tables for the matrix banks are written in the new path. The standalone implicit module uses a temporary directory and checks regenerated outputs before removing it. Defaults preserve archived evidence. Timings depend on the host.

```sh
python3 -IB stage.py
cargo +1.85.1 fetch --locked --manifest-path core/Cargo.toml
cargo +1.85.1 test --locked --offline --release --manifest-path core/Cargo.toml
python3 -IB replay.py --full ../new-observations
```

For component-level commands read the individual module notes. Do not infer additional independent trials from repeated queries, variants sharing a family or unblinded replays. SHA files are consistency checks against a trusted release. These tests are finite research code. They make no production or cryptographic claims.
