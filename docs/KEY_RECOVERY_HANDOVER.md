# Blinded key-recovery research: implementation handover

**Date:** 2026-12-13  
**Repository:** [HMarcusWH/Riemann-Encabulator-2](https://github.com/HMarcusWH/Riemann-Encabulator-2)  
**Branch:** `research/blinded-key-recovery`  
**Pull request:** [#21](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/21), stacked on PR #20 / `docs/alpha2-end-to-end`  
**Pre-handover code head:** `c82c78197cc4d8699d2d95f9af0d856f2e16a4ea`

## Executive status

The branch contains the complete first implementation: six educational key-recovery families, three solver classes, frozen-output/reveal protocol, modern known-answer tests, raw-data/report/dashboard generators, tests, documentation and an Actions workflow.

**Do not merge or cite benchmark conclusions from the current branch yet.** The last fully executed local suite passed 59/59 before the final methodology audit, but the current remote head contains one known failing assertion and several review-confirmed protocol defects. GitHub Actions has not assigned a runner, so no clean hosted benchmark has completed and no generated results have been committed.

The current code targets only bounded, deliberately weakened educational systems. Nothing in this branch authorizes production-key, account, wallet or third-party targeting.

## What is already implemented

- Hill, Vigenère, small-alphabet substitution, S-DES, toy RSA and toy SPN challenge generation.
- Easy/medium/hard and structured/random controls.
- Exhaustive, conventional educational and Encabulator routes.
- Fresh solver subprocesses, salted commitments, output freezing and answer reveal.
- Exact/equivalent recovery scoring and certificates.
- AES-128/256, ChaCha20, RSA-2048, Poly1305, SHA-256 and SHA3-256 KATs, kept outside recovery claims.
- Raw JSONL/CSV, ledger, manifest, Markdown report and standalone dashboard generation.
- A workflow that uploads and, after successful replay, commits the research packet under `results/key-recovery/`.
- PR #21 is open and mergeable. The security review completed without a blocking finding on the reviewed pre-workflow-persistence head.

## Current execution blockers

1. The local Work Mode sandbox is malformed: a Linux `/workspace` path was injected into a Windows permission profile. Every local shell/CUA process is rejected before launch.
2. All repository Actions jobs are queued with no assigned runner. The latest research run is:
   - run `49044037865`
   - job `150856978003`
   - status `queued`
   - `runner_id: null`
3. The current branch test suite is expected to stop on `tests/test_report.py`: the formatter emits `2.00 us`, while the committed test expects `2.000 us`.

## Blocking defects that remain on the branch

| Priority | Area | Current defect | Required correction |
| --- | --- | --- | --- |
| P0 methodology | Blinding | The workflow supplies the repository-visible default seed `blinded-key-recovery-v1`. A solver can deterministically regenerate every planted key and commitment salt. | Generate a cryptographic master seed inside the parent process when no seed is supplied. Keep it out of workflow inputs, environment and CLI; reveal it only in post-freeze artifacts. |
| P1 | Candidate accounting | Encabulator nonlinear routes report `candidate_tests`, while CSV exports only `candidate_trials`; the toy-RSA workflow gate fails or sees an empty value. | Normalize `candidate_tests -> candidate_trials` in scoring/CSV and test exact equality to the declared RSA domain. |
| P1 | Replay | `replay_study` checks hashes but does not rerun scoring or certificate verification. | Reload every frozen output, rerun `score_frozen` and its independent verifier, compare all deterministic result fields, and reject changed scored rows/certificates. |
| P1 | Freeze barrier | Replay counts freezes anywhere in the ledger and can accept a recomputed ledger with post-reveal freezes. | Require exactly one barrier, complete unique `challenge × solver` freezes before it, complete unique reveals after it, and an exact frozen-file set. |
| P1 | Admission | The runner trusts generator uniqueness metadata. Generator and solver functions share `ciphers.py`. | Before commitment, run exhaustive admission in a fresh worker receiving only the public challenge; require one accepted key/equivalence matching the withheld answer. Document that processes share audited cipher primitives and are not a hostile-code OS sandbox. |
| P1 | Evidence claims | `leakage_excluded` is hard-coded true although no network/OS sandbox or positive leakage sentinel executes. | Set the criterion false/unresolved and state the limitation. Never permit an advantage classification from this run. |
| P1 | Replication wording | The last repetition inside one study is labeled an independent rerun. | Rename it a held-out repetition. Keep `independent_rerun_same_direction` false unless a second clean study is compared. |
| P1 | Failure metrics | Timeout/worker failures are recorded as zero cost and pollute medians. | Record observed parent wall time; use `null` for unavailable operations, CPU, phase times and memory; exclude nulls from summaries. |
| P1 | Modular solver | Open exact branches are discarded, allowing false `not_found` or false uniqueness. | If zero/one candidate exists with any open branch, return `open`; two completed distinct candidates may still prove ambiguity. |
| P1 | Full-cost rendering | JSONL report aliases prefer solver-only `wall_ns`/`operations` over `full_wall_ns`/`full_operations`. | Make full scored totals the first aliases, including verifier cost. |
| P1 | Certificate cost | Missing certificate-generation phase timing is invented as zero. | Leave it null unless measured; record that total solver wall includes construction. Make the full-cost criterion conservative. |
| P1 | Required deliverables | KAT/report/dashboard failures can be swallowed; the workflow may upload an incomplete packet. | Fail the run unless all 7 KATs pass and report, dashboard, raw rows, ledger, manifest, answers and frozen outputs exist. |
| P2 | Provenance | The generated report lacks repetitions, runtime, revision/source and aggregate hashes. | Enrich `summary.json` before rendering with run ID, runtime, repetitions, source identity and challenge/answer/frozen/raw hashes. |
| P2 | Partial solver studies | Omitting the Encabulator is interpreted as a correctness loss. | Represent missing comparisons as `None`/missing evidence so the assessment is inconclusive. |
| P2 | Resource accounting | Certificate verification CPU and memory are not included. | Measure verifier CPU/peak memory and expose full CPU/peak fields, or explicitly report them as unavailable. |

## Prepared but uncommitted corrections

These Git blobs exist in the repository object database but are **not referenced by the branch**. Treat them as review inputs, not completed fixes.

| Path | Blob SHA | Contents |
| --- | --- | --- |
| `key_recovery/experiment.py` | `206d63fedf3769586e25614cd7693b5c6eb6c835` | Superseding full hardening: internal CSPRNG seed, exhaustive admission, strict KAT/report/dashboard, verifier resources, honest criteria, replayed scoring/certificates and provenance. **Compile/tests not yet run.** |
| `tests/test_experiment.py` | `018b0c83f884e63520b6fd2a3829bd3ecf539343` | Superseding hardening regressions. **Compile/tests not yet run.** |
| `key_recovery/experiment.py` | `cc87e157015cee73b37b4c3644fef7a706abb777` | Earlier four-finding correction retained only as a fallback/reference; superseded by `206d63f...`. |
| `tests/test_experiment.py` | `93d343e9a75e72766fab399aaa4ea90a64c691f7` | Earlier regression set retained only as a fallback/reference; superseded by `018b0c8...`. |
| `key_recovery/report.py` | `99652ca7f62109ebdf2492ba415282f54237246d` | Full-cost alias priority. |
| `tests/test_report.py` | `42248f0a4c18b247dadbc3a3aa256725d57472c8` | Correct `2.00 us` assertion and full-cost JSONL regression. |
| `key_recovery/encabulator.py` | `9aea529b36137f91dd39ee4a0132f5bcfb6b4940` | Preserve unresolved modular branches as `open`. |
| `tests/test_encabulator.py` | `07b73b30095040f477fe29c4988c0ea8eacd6494` | Modular-open regression. |
| `docs/KEY_RECOVERY_RESEARCH.md` | `ee67b9a5625db2546dec2f28952aa72dd9d429b1` | Truthful trust boundary and limitations. |
| `docs/SCHEMA.md` | `bf56ef86a1908cc081a00eac4688950264f8055c` | Hardened schema and nullable metrics. |
| `README-key-recovery.md` | `442e78ebb22d2783e39d31b778208815d5b117c5` | Correct reproduction and claim boundary. |

The superseding hardening pair is now available as `206d63f...` / `018b0c8...`, but it was produced without an executable local Python environment. Its strict KAT gate expects the seven exact labels including `SHA3-256`. Treat syntax, imports, tuple signatures and those labels as the first CI/static-validation target; do not update the branch ref until that validation is complete.

## Recommended finish order

1. **Validate the full hardening blobs** `206d63f...` and `018b0c8...` against every blocker row. Check Python syntax/imports, changed verifier tuple signatures, strict KAT labels and the admission worker before referencing them from a tree.
2. **Assemble one commit** from the final experiment/test blobs plus the prepared report, Encabulator and documentation blobs. Avoid sequential partial branch states.
3. **Replace the workflow** so it:
   - runs without a public seed;
   - runs the full unit suite;
   - performs a primary and a second clean blinded study;
   - replays both;
   - validates 7/7 KATs and every required artifact;
   - validates toy-RSA `candidate_trials == keyspace_size`;
   - writes a replication comparison;
   - uploads and commits the verified packet under `results/key-recovery/`;
   - does not retrigger on the result-only commit.
4. **Run all tests in a clean Python 3.12 environment.** Do not rely on the pre-audit 59/59 result. Add regression tests for every P0/P1 item.
5. **Request a new Codex code and security review** on the final head and resolve all previous review threads.
6. **Wait for hosted Actions** or repair local execution. A valid run must show:
   - every output frozen before any reveal;
   - exhaustive admission passed for every challenge;
   - exact declared RSA candidate accounting;
   - replayed certificates and deterministic scores;
   - two complete research packets;
   - all 7 KATs passed but excluded from key-recovery claims.
7. **Inspect the generated data before updating the PR conclusion.** Report exact recovery, certificate replay, full costs, scaling and negative results. Do not claim an Encabulator advantage unless all seven preregistered criteria are true; the current design deliberately leaves leakage attribution and independent mathematical ablation unsatisfied.
8. **Update PR #21** with final run links, artifact/result commit, headline numbers and limitations. Merge only after PR #20/base ordering is resolved.

## Acceptance checklist

- [ ] No repository-visible seed can regenerate withheld answers before freeze.
- [ ] Independent exhaustive admission rejects ambiguous or mismatched challenges.
- [ ] All solver outputs are frozen before the unique barrier.
- [ ] All reveals occur after the barrier.
- [ ] Replay reruns certificate verification and deterministic scoring.
- [ ] Changed certificate/result/ledger ordering is rejected.
- [ ] Missing measurements remain null, never fabricated zero.
- [ ] Full wall/operation/CPU/memory fields include or explicitly delimit verifier cost.
- [ ] Toy-RSA trial count equals the complete declared prime-pair domain.
- [ ] 7/7 modern KATs pass and remain outside recovery denominators.
- [ ] Report and dashboard cannot render an unsupported positive label.
- [ ] Primary and clean replication packets are present.
- [ ] Raw data, certificates, ledger, manifest, report and dashboard are committed.
- [ ] Fresh unit suite, code review, security review and hosted workflow all pass.
- [ ] PR conclusion distinguishes hidden-key recovery from forward computation.
