# Explicit signed operators through 268,435,456 dimensions

The observable compressed exactly on all six planted instances. Changing a single edge sign destroyed the reduction in every pair. A conventional implementation found exactly the same certificates. The comparison isolates the incremental cost of using the repository's small exact kernels after a new, family-specific Rust discovery algorithm has done most of the work.

## Offline reproduction

From this directory, run one of these commands. The first checks the archived experiment. The other two write to new directories and run the checker at the end.

```sh
python -IB run.py check evidence
python -IB run.py run /tmp/wide-repeat
python -IB run.py fresh /tmp/wide-new
```

Use 64-bit Linux with procfs, Python 3.11+ and Rust through rustup with toolchain 1.85.1 already installed. Keep the bundled sibling directory `../native` in place. Cargo builds offline with one job in a temporary directory. No graph files are required. The archived run used Python 3.12.16 on Linux x86-64, AMD EPYC 7763. Workers select logical CPU 3 where available. Each child has a 512 MiB address-space limit and 180 s CPU limit. The measurement driver also gives the solver 180 s wall time per instance. Replay from the archived seed tests reproducibility. Only `fresh` draws a new seed. New timings should vary.

## What the solver sees

A column of A sends basis vector eᵢ to sᵢ eⱼ. One input byte per vertex records destination lane (bits 0–2), advance by one block of eight with wraparound (bit 3), negative edge (4), binary scalar observation Cᵢ (5) and input mass xᵢ in 0…3 (6–7). Every edge, observation and mass is explicit. Rows in traversal order are hidden by random permutations within blocks. Block locality, a fixed start convention and the candidate ceiling are useful prior information. This is a narrow one-successor graph family.

The generator draws a period d in {4,8} and phase h for a binary marker at positions j ≡ h mod d in traversal order. Random signs gⱼ equal +1 on marked positions and at the origin. The edge sign is gⱼ gⱼ₊₁. The paired control toggles exactly one edge sign with all other bytes unchanged. The third case redraws the graph and randomizes the output and signs, forcing the first traversal position visible and total sign negative. Thus the random cases deliberately target full rank. SplitMix64 and small modular shuffles supply pseudorandomness. Tiny modulo bias, block locality, forced signs and one draw per family and size limit inference.

The generator and solver are separate executables written for the same study. `PROTOCOL.sha256` fixes the design. Before fitting, the driver wrote `commitment.json` with hashes of all 18 actual streams, frozen inputs to the study including source files, seed and reference labels. For measurement the generator repeated each stream through a pipe. Solver arguments were size exponent and run order only. The driver retained the references, compared the two prediction files, hashed predictions and timings in `freeze.json`, then released `reveal.json`. This is procedural blinding under one experimenter. No trusted timestamp, adversarial process isolation or independent third-party generation is claimed. The stream hash is checked during separate replay. Generation uses a rolling three-step queue for the short answer and planted signed sums for the other two. The latter share the mathematical identity with the solver, so an additional independent columnwise replay matters.

## Why the certificate works

The proposal uses at most 32 traversal positions to suggest the first gap d between marks and phase h. The scan checks all lanes once per block, the unique advance at step eight and cycle closure. It computes prefix signs Pⱼ, the product of signs before vertex j. For positive total sign it requires a power-of-two gap d ≤ 16, exactly the stated marker pattern everywhere and Pⱼ = +1 at every mark. This establishes C Aᵈ = C. The first d rows C Aᵗ have disjoint nonempty support and the first d traversal columns contain a signed permutation minor. Thus the exact dimension of their span over the rationals is d for the entire operator, independently of x. The fused scan also computes

```text
Y[r] = sum over j ≡ r (mod d) of P[j] x[j]
C A^t x = Y[(h − t) mod d].
```

For negative total sign, Hamiltonian coverage gives Aⁿ = −I. Since n is a power of two, Xⁿ + 1 is irreducible over the rationals by Eisenstein at 2 after shifting X by 1. The annihilator of any nonzero C divides that polynomial and has positive degree, so it has degree n. This certifies full observable rank without constructing an n-by-n identity. A failed short probe alone never establishes full rank. General positive-sign patterns outside the supported class may fail the solver assertions. None of the scheduled instances failed. Full rank precludes a smaller universal linear row realization over the rationals. Individual powers might still admit fast evaluation.

The new Rust adapter handles proposal, verification, signs, projection and all control paths. Both arms check the small minor's signed permutation support. The `enc` arm additionally calls unchanged `elimination::determinant_with_workspace` to confirm determinant ±1, and `numeric::dot` for one-hot readouts. The `ordinary` arm uses the support proof and direct indexing. Neither repository primitive performs the discovery. On full-rank controls the two arms run identical paths and answer only t = 3. No fallback to an approximate projection occurs.

## Results

Every rank and all 30 requested scalar answers per pass matched. Both passes had identical six-field records and no timeouts. The separate Rust checker works backwards through block predecessors, proves C Aᵈ = C column by column and obtains all d row actions for the low cases. It directly applies three steps on the other cases. It rejected all 108 single-field claim changes and 18 changed crossing flags. These are deterministic consistency tests. A claim contains rank, phase, visible count, t = 3, t = 37 and t = 10¹² + 39 answers. Full-rank placeholders for phase and the last two answers are zeros. Compact JSON payloads take 17–32 bytes excluding IDs and input hashes. Verification requires the original input.

| Explicit n | Low rank | Both control ranks | Resident enc / ordinary, pass 1 | Pass 2 |
|---:|---:|---:|---:|---:|
| 256 | 4 | 256 | 1.7485 | 1.7688 |
| 4,096 | 8 | 4,096 | 1.3246 | 1.3235 |
| 65,536 | 8 | 65,536 | 1.1014 | 0.9477 |
| 1,048,576 | 8 | 1,048,576 | 0.9914 | 0.9995 |
| 16,777,216 | 4 | 16,777,216 | 0.9939 | 0.9945 |
| 268,435,456 | 4 | 268,435,456 | 0.9720 | 1.0671 |

Ratios below 1 favor the augmented arm. Through 2²⁴, the paired geometric means on the five low cases were 1.202 and 1.171. The last two eligible sizes passed the directional rule by under 1% in both runs, consistent with small measurement fluctuations on a shared scan. Prepared 4,096-query ratios were 4.003 and 3.878. No distinct mathematical improvement follows. At 2²⁸ only one round per arm per run was timed, for scale description alone. The 256 MiB low case took 4.171 / 4.460 s for streamed input, 0.971 / 1.069 s for resident augmented work and 0.999 / 1.001 s for resident ordinary work. Rank reduction by 67,108,864× describes the reusable row state. Reading and certifying the explicit input still costs linear work.

## Cost accounting and data map

- The fused scan visits n vertices and logically executes n cumulative sign updates, n marker count additions and n signed projection additions, even though the projection is discarded at full rank. The no-projection diagnostic omits the last part. The direct short calculation uses 3n successor steps and n accumulations. The small support check inspects d² entries. The extra determinant is at most cubic in d in bounded arithmetic. Each checked query performs d multiplications and d additions in i128 at source level. Ordinary indexing takes constant word work. These are algorithm counts, independent of compiler instruction selection.
- Exact signed totals are bounded by 3n ≤ 805,306,368. Indices and powers fit 64 bits. Small minor entries are 0 or ±1. Accumulators are i64, determinant rationals use i128 components and release overflow checks are enabled. For fixed d this is Θ(n) word work and O(n log n) elementary bit operations for the scan using ordinary log-width indices and additions. A general t needs its low log₂ d bits after receipt. A full explicit representation needs n bytes in this layout. Beyond it the solver keeps constant small arrays including 16 i64 accumulators, 256 rational slots and 272 i128 scratch words. Peak solver RSS across both arms was 263,280 KiB. The generator streams one block at a time with a 256 KiB buffer.
- `evidence/timings.csv` contains 312 arm measurements. Each total starts with proposal, includes fused verification, projection and minor work, and ends with the requested answers. Timer reads are included. Method order alternates and reverses across processes. Through 2²⁴ each process has one warmup and five timed rounds. The fixed-x prepared query loop varies t and is separate. `probes.csv` has 156 direct short checks, proposal-plus-scan diagnostics without projection or minor, and isolated projection timings. The direct probe always runs first. These unequal workloads diagnose costs and cannot establish a certified speed advantage. Zero batch or projection probe times indicate inapplicability.
- `generation.csv` includes generation and hashing. `hosts.csv` gives stream load, whole solver process peak RSS and driver wall time including regeneration, process startup, all arms, diagnostics and warmups. The load timer starts after the solver allocates its input and may overlap generation. It is shared by both methods. `cases.csv` contains per-pass medians, with independent medians for each timing column. `summary.json` summarizes the historical records. The checker regenerates these statistics from frozen raw data. Separate proof replay is outside solver timings.
