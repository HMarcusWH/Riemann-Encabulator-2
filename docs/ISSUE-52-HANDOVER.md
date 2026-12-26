# Issue #52 handover

Status on 2026-12-26. Branch `claude/festive-wozniak-q54t5w`, 29 commits ahead of `main`, all pushed. No pull request has been opened. The issue itself has not been edited.

This file is a working handover, not product documentation. Drop it before merging.

## How to read this

- **Status words.** *Done* means the code, tests and fixtures are on the branch and pass locally. *Partly done* names what is missing. *Open* means not started. Nothing here is refereed, and no mathematical conjecture has been settled.
- **Spec references.** "kit 03 L126" means line 126 of `spec/03-U1-U5-U8.md` in the handoff ZIP attached to issue #52. The spec files are `00-issue-52.md`, `01-M0-M5.md`, `02-U0.md`, `03-U1-U5-U8.md`, `04-U6-U7-U9.md`, `05-AF1-AF6.md`, `06-B0-B5.md` and `07-B6-B12.md`. Also read every implementation comment on the issue, including [comment 8084871501](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8084871501) for B6–B12.
- **Constraints carried forward.** Keep the beilinson-soule-encabulator (BS) repository read-only: use importers and pinned replays, and keep tests offline. Keep trackers, specs and logs out of product commits. Every number needs its command. Never rewrite stored evidence silently. Keep these open: general cross-pencil cancellation, the remaining odd primitive image and elliptic vanishing.

## Done

| Package | Commits | What exists | Key evidence |
| --- | --- | --- | --- |
| U0 | baseline at d82dd20 | Regression script reproduced | 6 of 10 checks failed before; all 10 pass now |
| U1 | fdf3dd7 | Forged minimum-support records refused in every replay path | Exhaustive ≤ 2×3 oracle, over 1,000 forgeries, Campaign 22 with 12,550 subsets |
| M0, M1 / R1 | 7c90a48, a5f2b84, 1bb389c, 4c11aa2, 3ab272e | Batch reduction over Q: Rust, independent Python, CLI, MCP `linear_reduce`, BS fixtures, shared basis | Split windows r12 244×912 and r13 881×4,952 with g = 5; shared route 0.12 s and 4.33 s |
| U2 | 309add6 | Exact LP statuses; HiGHS only proposes; unbounded needs a feasible point and a ray | 10⁻¹⁰x = 0 is now optimal, not unbounded; I_180 is optimal with admission refused |
| U3 | 309add6 | Transports sized by the actual next call; offline export `python -m encabulator_mcp.linear_export`; proposer option; typed premises | 27×28 support: 24,157 exclusions, 317,624 bytes, bundle moves and verifies |
| U4 | 31f4744, 3c0e949 | Orbit validity apart from minimality; second witness prime; policy capability matrix for Rust, Node and Python; WASI `linear-policy`; one residue and solve grammar | F4 case settled; boundary corpus agrees at each limit; 39 shared grammar cases, 9 accepted |
| U5 | db19375, 992511d, f7b28b1 | Indexed JS = 0 in Python and Rust with unchanged budget; `linear_exclude` with `support-exclusion-v1`; `psd_budget_batch`; stage benchmark | n = 480 product: Python 364 → 0.85 ms, Rust 33 → 0.37 ms; 27×28 exclusion under 1 KB against 318 KB |
| U7 | f97b4b8, aacc064 | `research_case` pack, check, diff and next; profiles `--profile full, linear, laws, analysis, formal`; `encabulator://capabilities`; typed outputs for support, exclusion, LP and orbit | `linear` lists 44,959 bytes against 203,567; typed schemas add 7,795 bytes |
| U6a, U6b | 26c3332 | `law_min_support`, `distinguish_models` with independent checkers | Spec tables reproduced; 8 plus 8 rejection fixtures |
| U9a, U9b | bdd852d | `linear_conflict`, `affine_matrix_bound` with checkers | 16 plus 12 tests under -IB and -IBOO |
| B0, B1 | 2b6b0f6, 82aa015 | Odd-sums fixtures; `linear_block_quotient` in all four paths | Odd sector min 20 of 87, full sector min 35 of 144, gap 1 |
| B2–B5 | 0026ad7, cf2e249, 4bf83ab, 4481f0e | Laurent products, signed cubical traces, graph periods, integer windows | 1,680-term identity; 22,927 window pairs equal |
| B6–B12 | 151914b, a9a53f9, 84209d3, bf1bf02, 0000616 | Pencil discovery, signed full lift, lift-cost search with resume cursor, coverage, joint cancellation, descent rules, translate pilot, transactional exports | Old and enlarged results: 557-term archive and 398-term supplement; 4 of 38 projected columns; 398 as an upper bound only |
| Fix | 0b4928d | A no-hit `linear_support` and a refused replay now return typed failures; they used to raise `TypeError` in the server | Regression test through `Service.dispatch` |

The server has 143 tools, 50 of them Python-only. The CHANGELOG has an entry for each item.

## Left to do

In the planned order (kit 01 L28–66):

1. **M2 / R2 and R3** (kit 01 L186–229). R1's shared basis is done; check that its factorization-count, fill and bits instrumentation meets kit 01 L196.
   - R2: a bounded enlargement sequence helper in the profile, plus a file case runner. Check E S_old = S_new F and E T_old = T_new G on the new rows. Use Campaign 22 and the xy + 1 enlargement.
   - R3: a data-only trace checker in Rust, an independent Python checker under `verification/`, and a trace emitter for BS `roadmap/w3_unit.py` and `w3_z_c2.py` at pin e639d12. BS stays read-only, so emit traces from a pinned import in RE2. Widths 2, 3, 4, 6, 8 and 10 must reduce 9, 29, 73, 257, 625 and 1,241 targets.
2. **M3 / R4–R6 and the direct16 correction** (kit 01 L230–332, kit 00 L139–200).
3. **M4 / R7–R8** and **M5 / R9–R10** (kit 01 L333–379).
4. **AF1–AF6** (kit 05). AF4 and AF5 need R3, R6, R7 and R10. AF6 builds on the `support_budget` fields already recorded by B3.
5. **U8 sparse proof pilot** (kit 03 L165–173, L204–212). Use `sparse-linear-proof-v1` with an independent goal, Python first, then Rust, Node, SDK and WASI, and the n = 179, 180, 1,024 boundary family.
6. **U9c** (kit 04 L212–244), after R3 and R10.
7. **Smaller residual gaps:**
   - U6: scope-first recurrence route selection, all-state laws, the Z lattice case and operator-word queries.
   - U7: a shared analytic batch session.
   - U9a: a pairing adapter and LP conflicts.
   - B2: a Rust sparse cross-check.
   - B3: generic R3 and mixed-sum fillings.
   - B11: chain pilots. These are blocked because no audited higher Chow encoder exists; they are refused with obligations by design.
8. **Integration and the final report** (kit 03 L220–290, kit 01 L469–476):
   - the installed-wheel workflow on Python 3.11 with SciPy 1.17.0 and Python 3.12 with SciPy 1.18.1;
   - the final requirement-by-requirement report the issue asks for, covering M0–M5, R1–R10, U0–U9, AF1–AF6 and B0–B12. It must give one runnable reduction example and one genuine obstruction.

## Restart

```bash
git fetch origin claude/festive-wozniak-q54t5w && git checkout claude/festive-wozniak-q54t5w
```

```bash
python3 -IB -m unittest discover -s verification -p "test_*.py"
```

Expect 612 or more tests, OK, with 7 skipped.

```bash
cargo build --release --manifest-path companions/mcp/native/Cargo.toml
```

```bash
cd companions/mcp && ENCABULATOR_SOURCE="$PWD/../.." ENCABULATOR_NATIVE="$PWD/native/target/release/encabulator-mcp-native" PYTHONPATH=src python -B -m unittest discover -s tests
```

Expect 294 tests, OK, with 12 skipped. This needs `mcp`, `pydantic`, `jsonschema`, NumPy and SciPy. Set `ENCABULATOR_LINEAR=companions/mcp/native/target/release/encabulator-linear` to run the native grammar and block-quotient replays.

## Known issues

- **Pre-existing doc checks.** `check_docs.py` and `check_policy.py` fail on source trees with "unexpected guide inventory", on the base tree too. CI runs them on the legacy commit only.
- **Packaging needs a clean tree.** `verification/replay_profile_packages.py` runs `cargo package` without `--allow-dirty`, so commit before running it. It passed at db19375.
- **Benchmark noise.** Worker timings varied about twofold between runs on one host. Compare timings only within a single run.
