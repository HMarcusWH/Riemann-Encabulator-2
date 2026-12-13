# Autonomous conjecture generation and theorem discovery

Research extension of [PR 22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) at 6ca1fc1829399e78932846017ec897bc1cf16772. Release code and historical evidence are unchanged. This is an opt-in non-cryptographic mathematical experiment. The study is dated 13 December 2026.

Read [the 12-page report](Encabulator-Theorems.pdf), open [the offline dashboard](Encabulator-Theorems.html), or start with [the candidate stability theorem](stability/THEOREM.md). The proof is on paper. Its width dependence is supported by a matching lower-bound family. The analytic and dynamical results have not received external peer review. We do not claim a new result established as such, a solution to RH or unbounded theorem discovery.

## Findings

- The checked recursive Rust arm proposed 57 answers on 71 tasks. Independent checks proved 31 sequence laws and 19 ODE objectives. Six failed, one passed only the 80-term check and fourteen received no proposal. Two proofs match supplied claims. The known category has 36 nonrepeated verified results out of 44. The hidden category has eleven out of twenty. A further task with a false supplied claim received a valid replacement. All seven false claims were rejected, two true ones proved. Do not combine these denominators.
- Native single-pass obtained 51 proofs. The ordinary SymPy implementation proposed exactly the same 71 answers as the recursive Rust arm, including abstentions. The specialized rational Berlekamp–Massey arm found 25 model proofs on 46 sequence tasks. There was no measurable mathematical superiority. AI-only and AI with native proposals tied on eight selected cases. A standalone stock theorem-generator arm is unavailable. The stock component here is the arbitrary-precision library and the reused PR 22 helpers.
- Four verified laws transferred across scientific domains. The endpoints share mathematical annihilators by construction. Of 13 reserved-family cases, seven were proved. The separate rule discovery, stability and Zeta-23 tracks are outside this score.

## Reproduce

From this directory use Linux, GNU coreutils, Python 3.12 with SymPy 1.14.0, Cargo and rustc 1.85.1, and Lean 4.35.0 with Init and Std. No Mathlib or Lean network download is needed once that toolchain is installed. Use a fresh checkout with the dependencies already installed or fetch the locked Cargo dependencies first. Native sources are pinned under native and checked against the predecessor manifest. No Rust binary is shipped. Do not disable Python assertions.

```sh
python3 -IB replay.py --quick
cargo fetch --manifest-path engine/Cargo.toml --locked
python3 -IB replay.py --offline
python3 -B summary.py
python3 -B graph.py
```

Quick mode recomputes all main registry judgments with the independent checker and committed inputs. Full mode regenerates the fixture draw from the disclosed seed, compiles a fresh native worker, refits every automated arm three times, rescores the frozen AI answers, checks all exact outputs listed in replay.py, builds Lean proofs and reruns the scale, stability, spectral and independent review tests. The AI interaction itself is not regenerated. Omitting --offline permits Cargo to fetch locked dependencies. Scripts generate temporary builds outside the source tree. Runtime measurements vary. The secondary summaries and graphic exports are generated from archived measurements. The optional report builder uses ReportLab and the specified Inter, DM Mono and DejaVu font files. See dashboard.py for regenerating the interactive HTML.

## Evidence map

| Files | What to inspect |
|---|---|
| PROTOCOL.md, lab/PROTOCOL.md, BANK.sha256, SEARCH.sha256, PREDICTIONS.sha256, FREEZE.sha256 | Local commitments and order of disclosure. No independent timestamp or adversarial isolation. |
| lab/gen.py, data/public.json, data/private.json, data/seed | Blinded fixtures, all numerical terms, withheld laws, interpretations and references. |
| engine, native, search.py | New Rust and comparative searches, wire format, resource counters and adapter attribution. |
| data/predictions.json, data/search-times.json, data/memory.json | Every algorithm arm and trial, including failures. Three fits per case per automated arm. |
| AI.md, data/subset.json, data/hints.json, data/cold.json, data/assisted.json | Frozen AI inputs and submissions. No case names were supplied. |
| score.py, verify.py, data/registry.json, data/outcomes.csv | 384 scored arm-task records and proof objects. Keys identify the 71 underlying problems. |
| data/dependencies.json, data/graph.json, spectral/claims.json | 1,048 primary nodes, 1,207 integrated nodes and the spectral premise register. Graph edges record dependencies. A dependency on a proposal does not assert that proposal. |
| data/counterexamples.json, data/mutations.json, data/unsupported.json | Exact residual witnesses, 810 invalid main proof variants and one cycle rejected, plus six invalid input probes. |
| data/proof-times.json, data/transfer.json, data/endpoint.csv | Component times, transfer diagnostics and separate full resident end-to-end trials in nanoseconds. The time column in outcomes.csv sums phase medians. Use endpoint.csv for directly timed totals. |
| formal/Orbits.lean, formal/checked.txt, formalize.py, leancheck.py | 24 generated theorems for every integer trajectory satisfying the stated equations. No custom axioms. Definitions of physical models remain assumptions. |
| EXTENSIONS.md, BM.md, extensions.py, conventional.py, data/followup*.json, data/bm*.json | Post-score refinements, gradient minors, symmetry permutations, degree escalation and specialist baseline. |
| scale/README.md, REFEREE.md, stability/THEOREM.md | Ring classification, transfer computations and pressure limit, independent critical-sector proof, approximate stability and verification scope. |
| spectral/README.md, data/gap.json | Zeta-23 obligations, exact finite interval checks, proofs and dependencies. |
| METHODS.md, PRIOR-ART.md, reproduction | Derivations, limitations, novelty review, operational failures and clean rebuild logs. |

## Failures and audit trail

Two smaller compiler trials and the combined formal build encountered process kills. A stale binary from the scaffold returned a dimension error on a hand-written smoke input. It was removed, rebuilt and checked before exposure to the bank. Full reproduction attempt 1 stopped in num-bigint compilation, attempt 2 during Lean case 13. The final clean reproduction used the same arithmetic, inputs and predicates. It discarded temporary Cargo artifacts before checking generated files one at a time with Init, one Lean job, and bounded retries. A serde_core compile was killed once and retried. The final log ends in FULL REPLAY PASS. Exit signal 9 is observed. Its operating-system cause is unconfirmed. No main trial timed out. One hybrid fallback raised an index error on digit parity and abstained. Path names in logs are shortened for portability. The full rebuild used the same installed toolchains and cached dependencies in a separate directory on this host. It is not an independent-machine replication.

Run `python3 -B validate_archive.py` from this directory for the complete checksum ledger, short independent replay, integrated graph, and proposal-to-score binding checks. SHA256SUMS covers all study files apart from the ledger itself.
