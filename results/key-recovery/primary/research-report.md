# Riemann Encabulator blinded key-recovery research report

## Executive result

**Assessment under the predeclared rule: demonstrated disadvantage.**

The Encabulator is worse on recovery correctness or its complete primary cost is reliably higher. Under the predeclared rule this is a demonstrated disadvantage.

Across 324 raw solver measurements, literal recovery was 100.0% (324/324) and functional/equivalent recovery was 100.0% (324/324). Independently measured certificate checks passed 100.0% (324/324). The separate modern compatibility track passed 100.0% (7/7).

This assessment applies only to the pinned educational cases, solver configurations, budgets, and host recorded below. It does not imply that a production cipher or real key was broken.

## Research question and scope

The experiment asks whether the Encabulator's mathematical architecture provides a measurable advantage over exhaustive search and the best applicable conventional educational solver when recovering withheld keys. The null hypothesis is no advantage. Cases are confined to deliberately weakened Hill, Vigenere, substitution, S-DES, toy RSA, and toy SPN systems with bounded educational keyspaces.

Exact encryption, decryption, hashing, or certificate replay is not counted as hidden-key recovery. Literal planted-key recovery is primary; members of a precommitted functional equivalence class are reported separately.

## Blinding and methodology

An independent generator writes public challenges and a private answer envelope. The answer SHA-256 commitment is published before solvers receive an isolated directory containing only public inputs. Solver outputs are canonicalized and frozen by hash before reveal. The evaluator then checks the answer commitment, scores only frozen outputs, enumerates ambiguous/equivalent keys within the bounded domain, and replays certificates in a separate process.

Exhaustive, conventional, and Encabulator routes receive identical public observations and limits. End-to-end cost includes parsing, solver-specific preprocessing, residual search, candidate validation, certificate construction, serialization, and verification. Structured and random controls, changed-goal/certificate controls, leakage sentinels, fresh-process repetitions, and an independent rerun distinguish finite mathematical reductions from implementation effects and benchmark artifacts.

## Frozen run identity

| Field | Measured value |
| --- | --- |
| Run ID | `8338b9cb9d203d1cf44b1105` |
| Encabulator revision | `ea5ada66bf01116e80ba264c09f742affb001146` |
| Encabulator tree | `f4385fb1833657065882a39ba28831dd261ba8652b212f8aa843c4bc944d6eaa` |
| Public challenge SHA-256 | `222ee3f343fa1fecfa1cdc985598e643c67ca367e24324a75014424d1c2cd2f1` |
| Answer commitment | `dae3d3bb4b1697d4f32ccd7dc0ede5120b718539754b5daf1574bcfb3e814d20` |
| Frozen solver-output SHA-256 | `9ed7b34e918ca8fe5f67f3972afb7268932add3d4ab0312b4359e690a9f04c0e` |
| Raw benchmark SHA-256 | `7358bce6bfb7a360e5e685e13c67fce30bfe890384ef6c35b22d15202f98cc07` |
| Repetitions | `3` |
| Host/runtime | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.43 / Python 3.12.16` |
| Renderer input: KAT results | `1332fa5250b185f0d810ddfef7643b1d10290fbe5b817b24a6f9a473097ae922` |
| Renderer input: raw results | `da46b2313d1732af24d68cecf511c8a765991e0eee9677e932f7fba34c9cf1ec` |
| Renderer input: summary | `c0d2dfd7caa98d25128f195073d8176c33d7d468c516fd4f259e44e4e55a2515` |

Hash commitments detect modification but are not signatures or external attestations.

## Key-recovery correctness

| Family | Difficulty | Solver | Rows | Literal recovery | Functional recovery | Certificates |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| hill | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| hill | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| sdes | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| substitution | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_rsa | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| toy_spn | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | easy | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | easy | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | easy | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | hard | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | hard | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | hard | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | medium | conventional | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | medium | encabulator | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |
| vigenere | medium | exhaustive | 6 | 100.0% (6/6) | 100.0% (6/6) | 6/6 |

The denominator is the number of raw measurements in each displayed cell, including recorded opens and resource failures. Equivalent-key acceptance cannot silently become literal planted-key recovery.

## End-to-end performance

| Family | Difficulty | Solver | Median total CPU | Median wall | Median operations | Peak memory |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| hill | easy | conventional | 860.05 us | 868.35 us | 40.0 | 4.6 KiB |
| hill | easy | encabulator | 25.060 ms | 25.075 ms | 538.0 | 2.5 MiB |
| hill | easy | exhaustive | 6.879 ms | 6.887 ms | 384.0 | 9.4 KiB |
| hill | hard | conventional | 936.30 us | 945.08 us | 40.0 | 5.1 KiB |
| hill | hard | encabulator | 25.063 ms | 25.071 ms | 538.0 | 2.5 MiB |
| hill | hard | exhaustive | 550.360 ms | 550.407 ms | 29240.0 | 6.9 KiB |
| hill | medium | conventional | 890.15 us | 899.57 us | 40.0 | 4.9 KiB |
| hill | medium | encabulator | 25.091 ms | 25.099 ms | 538.0 | 2.5 MiB |
| hill | medium | exhaustive | 106.195 ms | 106.208 ms | 5864.0 | 6.8 KiB |
| sdes | easy | conventional | 3.174 ms | 3.185 ms | 384.0 | 4.2 KiB |
| sdes | easy | encabulator | 41.247 ms | 41.257 ms | 386.0 | 2.5 MiB |
| sdes | easy | exhaustive | 3.216 ms | 3.225 ms | 384.0 | 3.6 KiB |
| sdes | hard | conventional | 50.130 ms | 50.139 ms | 8192.0 | 4.8 KiB |
| sdes | hard | encabulator | 78.061 ms | 78.085 ms | 8195.0 | 2.5 MiB |
| sdes | hard | exhaustive | 49.669 ms | 49.677 ms | 8192.0 | 4.0 KiB |
| sdes | medium | conventional | 11.671 ms | 11.681 ms | 1536.0 | 4.5 KiB |
| sdes | medium | encabulator | 47.723 ms | 47.733 ms | 1538.0 | 2.5 MiB |
| sdes | medium | exhaustive | 11.585 ms | 11.594 ms | 1536.0 | 3.8 KiB |
| substitution | easy | conventional | 800.69 us | 809.84 us | 30.0 | 4.6 KiB |
| substitution | easy | encabulator | 28.162 ms | 28.172 ms | 1266.0 | 2.5 MiB |
| substitution | easy | exhaustive | 38.452 ms | 38.460 ms | 2880.0 | 9.5 KiB |
| substitution | hard | conventional | 825.66 us | 835.40 us | 40.0 | 4.7 KiB |
| substitution | hard | encabulator | 33.542 ms | 33.557 ms | 2744.0 | 2.5 MiB |
| substitution | hard | exhaustive | 2.215 s | 2.216 s | 161280.0 | 9.7 KiB |
| substitution | medium | conventional | 810.82 us | 823.49 us | 35.0 | 4.6 KiB |
| substitution | medium | encabulator | 30.752 ms | 30.767 ms | 1911.0 | 2.5 MiB |
| substitution | medium | exhaustive | 272.816 ms | 272.837 ms | 20160.0 | 9.5 KiB |
| toy_rsa | easy | conventional | 839.34 us | 849.60 us | 43.0 | 4.4 KiB |
| toy_rsa | easy | encabulator | 42.554 ms | 42.565 ms | 221.0 | 2.5 MiB |
| toy_rsa | easy | exhaustive | 1.114 ms | 1.124 ms | 222.0 | 4.1 KiB |
| toy_rsa | hard | conventional | 1.034 ms | 1.044 ms | 388.0 | 4.6 KiB |
| toy_rsa | hard | encabulator | 73.620 ms | 73.629 ms | 2521.0 | 2.5 MiB |
| toy_rsa | hard | exhaustive | 5.577 ms | 5.589 ms | 2522.0 | 4.8 KiB |
| toy_rsa | medium | conventional | 906.75 us | 916.75 us | 162.0 | 4.4 KiB |
| toy_rsa | medium | encabulator | 46.798 ms | 46.809 ms | 545.0 | 2.5 MiB |
| toy_rsa | medium | exhaustive | 1.580 ms | 1.591 ms | 546.0 | 4.2 KiB |
| toy_spn | easy | conventional | 11.907 ms | 11.922 ms | 1536.0 | 4.3 KiB |
| toy_spn | easy | encabulator | 48.954 ms | 48.965 ms | 1538.0 | 2.5 MiB |
| toy_spn | easy | exhaustive | 11.839 ms | 11.848 ms | 1536.0 | 3.7 KiB |
| toy_spn | hard | conventional | 257.498 ms | 257.524 ms | 24576.0 | 4.4 KiB |
| toy_spn | hard | encabulator | 249.504 ms | 249.523 ms | 24578.0 | 2.5 MiB |
| toy_spn | hard | exhaustive | 254.191 ms | 254.224 ms | 24576.0 | 3.9 KiB |
| toy_spn | medium | conventional | 62.032 ms | 62.044 ms | 6144.0 | 4.4 KiB |
| toy_spn | medium | encabulator | 91.034 ms | 91.049 ms | 6146.0 | 2.5 MiB |
| toy_spn | medium | exhaustive | 61.978 ms | 61.987 ms | 6144.0 | 3.9 KiB |
| vigenere | easy | conventional | 775.60 us | 783.80 us | 14.0 | 4.0 KiB |
| vigenere | easy | encabulator | 24.300 ms | 24.309 ms | 394.0 | 2.5 MiB |
| vigenere | easy | exhaustive | 29.107 ms | 29.115 ms | 2704.0 | 6.4 KiB |
| vigenere | hard | conventional | 833.71 us | 842.34 us | 26.0 | 4.0 KiB |
| vigenere | hard | encabulator | 29.651 ms | 29.684 ms | 1718.0 | 2.5 MiB |
| vigenere | hard | exhaustive | 21.657 s | 21.659 s | 1827904.0 | 6.6 KiB |
| vigenere | medium | conventional | 820.16 us | 830.44 us | 20.0 | 4.0 KiB |
| vigenere | medium | encabulator | 26.663 ms | 26.673 ms | 902.0 | 2.5 MiB |
| vigenere | medium | exhaustive | 802.236 ms | 802.317 ms | 70304.0 | 6.5 KiB |

Operation totals are interpreted only within their versioned counter schema. Rational operations, modular products, S-box lookups, and candidate encryptions are not treated as interchangeable units. Timing comparisons are paired by challenge and include preprocessing and certificate costs.

## Certificates, controls, and reproducibility

- No certificate summary was recorded.

- 3 independently generated challenge repetitions
- The private seed and answer salts are disclosed only in post-freeze artifacts.
- The replay command recomputes answer commitments, scores and certificates.

- **executed_leakage_sentinel:** no
- **fresh_parent_private_seed:** yes
- **fresh_solver_process:** yes
- **independent_admission_implementation:** no
- **os_network_filesystem_isolation:** no
- **sanitised_solver_environment:** yes
- **separate_process_exhaustive_admission:** yes
- **shared_cipher_primitives:** yes

## Predeclared decision rule

Correctness gates performance. A finite advantage requires every criterion below. A successful KAT or certificate alone is insufficient.

| Predeclared criterion | Result |
| --- | --- |
| Literal recovery is not worse than the best baseline | PASS |
| Every accepted Encabulator result replays independently | PASS |
| The full 95% primary cost-ratio interval is below 1 | FAIL |
| Preprocessing and certificate construction are included | FAIL |
| An independent rerun has the same direction | FAIL |
| Reduction ablation attributes the gain to the named mathematics | FAIL |
| Leakage, caching, and implementation-only explanations are excluded | FAIL |

Ratios are Encabulator divided by baseline, so values below 1 favor the Encabulator. A positive conclusion requires the complete 95% primary paired-cost interval below 1, the same direction in the clean rerun, and an ablation that removes the gain when the named reduction is removed.

## Modern cryptographic compatibility (separate experiment)

**Passing these known-answer vectors demonstrates compatible computation only. It is not hidden-key recovery, cryptanalysis, or evidence that production cryptography was broken.**

| Primitive | Variant/vector | Provenance | Result | Interpretation |
| --- | --- | --- | --- | --- |
| AES-128 | FIPS 197 Appendix B | https://doi.org/10.6028/NIST.FIPS.197-upd1 | PASS | computation only |
| AES-256 | FIPS 197 Appendix C.3 | https://doi.org/10.6028/NIST.FIPS.197-upd1 | PASS | computation only |
| ChaCha20 | RFC 8439 section 2.3.2 block | https://www.rfc-editor.org/rfc/rfc8439 | PASS | computation only |
| Poly1305 | RFC 8439 section 2.5.2 | https://www.rfc-editor.org/rfc/rfc8439 | PASS | computation only |
| RSA-2048 | IRTF RSA guidance Appendix B.1.2 | https://www.ietf.org/archive/id/draft-irtf-cfrg-rsa-guidance-10.html#appendix-B.1.2 | PASS | computation only |
| SHA-256 | NIST byte-oriented empty-message vector | https://csrc.nist.gov/projects/cryptographic-standards-and-guidelines/example-values | PASS | computation only |
| SHA3-256 | NIST 0-bit message example | https://csrc.nist.gov/projects/cryptographic-standards-and-guidelines/example-values | PASS | computation only |

These rows never contribute to recovery success rates or the architecture-advantage decision.

## Negative results

- The paired full-wall-cost interval did not establish an Encabulator advantage.
- The Encabulator's paired full wall cost was reliably higher than the fastest successful baseline.
- At least one nonlinear family used explicitly labelled bounded enumeration, not Encabulator mathematics.

## Limitations

- All systems and keyspaces are deliberately weakened educational constructions.
- Python wall times and tracemalloc peaks are host- and implementation-dependent.
- Logical-operation counts compare instrumented algorithms and are not aggregated across unlike solvers.
- A compatibility known-answer pass is never counted as hidden-key recovery.
- No mathematical attribution is accepted without a separately executed architecture ablation.
- The final repetition is a held-out split, not an independent clean rerun.
- Solver workers use sanitised environments and fresh directories, but no OS-level network or filesystem sandbox was enforced.
- Certificate construction is included in total solver wall time; its separate phase time is null unless instrumented.

Irrespective of outcome, the experiment is limited to small educational keyspaces, chosen observation models, finite samples and scaling ranges, one pinned Encabulator revision, solver-engineering differences, and host-dependent timings. Public deterministic seeds improve reproducibility but do not make these workloads representative of real cryptanalysis.

## Final assessment

**demonstrated disadvantage.** The Encabulator is worse on recovery correctness or its complete primary cost is reliably higher. Under the predeclared rule this is a demonstrated disadvantage.

The conclusion separates three capabilities: hidden-key recovery, independent certificate verification, and modern known-answer compatibility. Only the first, under the complete predeclared rule, can answer the research question.
