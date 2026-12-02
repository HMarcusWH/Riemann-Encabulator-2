# D1 exact arithmetic workload proposal

Status is proposed. D1 follows integrated P16a.2 qualification and review of the workload and measurement policy. The backend decision will use the measured capacity and cost of independently verified results. The [development plan](../NEXT_EXTRACTION_PLAN.md) records the qualification sequence.

## Executable reference inputs

The [verification-only preview](../../verification/d1_preview.py) uses the Python standard library. Run it from the repository root with `python3 -B verification/d1_preview.py`. The `-O` run should emit identical JSON. The output supplies exact reduced fractions as strings and records widths in magnitude bits before sign, padding and metadata. This probe uses synthetic fixtures defined below. The original reviewer input and Rust measurements are separate evidence items.

| Workload | Fixed preview input | Expected mathematical result and check |
| --- | --- | --- |
| H13 residual | $H_{ij}=1/(i+j+1)$ for zero-based indices, zero-column factor, shifts $1$, $1/2$ and $1/13$ | `Inconclusive` for each strict comparison. Check the entrywise rational sum against anti-diagonal multiplicities and the diagonal trace correction. Record the first reduced component outside the legacy `i64` storage domain and the largest component width. |
| H32 solve | The order-32 Hilbert matrix and an all-ones right-hand side | Compare exact row-cleared elimination and back substitution with the closed-form integer solution. Verify every original equation $Hx=1$. |
| H32 determinant | The order-32 Hilbert coefficient matrix | Divide the row-cleared determinant by the product of row scales. Compare with the factorial product for the Hilbert determinant. |
| Small controls | A representable integer reached through an oversized intermediate, and a one-dimensional rational shifted-factor input | Check intermediate capacity separately from final width. Verify that uniform scaling changes the strict-test outcome for the supplied factor and shift. |

The first H13 component outside the modeled legacy storage range is the partial sum at zero-based row 11, column 3 for shift 1, and column 4 for the other shifts. Peak component sizes are 69, 67 and 70 bits respectively. The exact sufficient criterion returns `Inconclusive` for each supplied empty factor.

The [legacy verifier probe](../../verification/diagnostics/hilbert_legacy.rs)
also exercises the actual Rust 1.x API for the same three shifts, with orders
1 through 13. All three first return `Overflow` at order 13 under Rust
1.85.1. The input is the synthetic Hilbert family above.

```sh
cargo +1.85.1 build --offline --locked --lib
rustc +1.85.1 --edition=2021 \
  --extern riemann_encabulator=target/debug/libriemann_encabulator.rlib \
  -L dependency=target/debug/deps \
  -o target/hilbert-legacy-probe verification/diagnostics/hilbert_legacy.rs
./target/hilbert-legacy-probe
```

The H32 reference gives a 79-bit largest solution component and a 1,966-bit determinant denominator. The augmented input, stored elimination entry, raw product, raw update and determinant scale product reach 89, 492, 910, 908 and 2,130 bits respectively in the row-cleared calculation. These are fixture observations from exact Python arithmetic. Reserved memory and arithmetic throughput require measurements on the Rust candidates.

## Proposed comparison

Compare active-length fixed-capacity limbs, compact checked descriptors with caller-owned slabs, and typed slice-backed storage under the same fraction-free arithmetic. Separately compare the simple exact fraction-free solve with adaptive Dixon for nonsingular cases under matched representation, inputs, outputs, verification and fallback policies. Evaluate 32- and 64-bit limbs where relevant to the target. Capacity trials may use 128, 256, 512, 1,024, 2,048 and 4,096 bits with independently sized scratch. Record the useful capacity and resource cost of the simplest correct bounded core first. Owned arbitrary precision and native or validated profiles have their own approval and measurements.

Extend the portfolio with small and cancellation-heavy rationals, signed limits, denominator growth, nonzero rational factors, rectangular and low-rank systems, exact singularities, inconsistent and repeated right-hand sides, unlucky primes, Vandermonde and repeated-node Hermite data, and representative metric and pencil applications. Define a per-workload success class and an independent exact verifier. In particular, solve, complete kernel, determinant, and certificate workloads have different outputs and budgets. Include preparation and repeated application where factorization is reusable.

Before timing, review the exact fixture and oracle identities, target and compiler profiles, required success class, storage and output widths, scratch and work budgets, repetition policy and performance thresholds. Cover RHS scales, division and reduction, multiplication and update scratch, modulus and lift state, reconstruction and verifier costs explicitly. Record peak live and reserved memory, bytes copied, allocations, stack, exact work, construction and verification time, rejected path and fallback cost, and cold and repeated throughput. Use the pinned MSRV and supported targets. Verify the default core with an isolated `no_std` and allocator-free build and use a separate host harness for timing.

## Conventions and decision evidence

- Retain the legacy rational contract. In the proposed wider path, canonical rationals have a positive reduced denominator, use `0/1` for zero and handle signed minima through unsigned magnitude. Use checked exact division, gcd-aware addition and cross-cancellation. Validate range, sizes and workspace before committing valid output.
- Clear each row with a positive scale applied to both the coefficient and all right-hand-side entries. Verify the resulting solution in original coordinates. For the factor certificate, use $A'=d^2 A$, $R'=dR$, and $\tau'=d^2\tau$ to preserve the strict Frobenius comparison.
- Require independently checked exact results and deterministic typed capacity failures. A modular rank result supplies a lower bound. Exact rank deficiency requires an upper-bound certificate. Reconstructed solutions require original-coordinate verification, and the fallback needs its own resource budget.
- Include controls for incorrectly cleared RHS, failed exact division, insufficient working space, bad primes, reconstruction, signed ranges, and stale handles if an arena layout is tested. For each implementation, measure multiplication and update scratch as well as retained entries. An arena candidate must account for both slabs, descriptor tables, persistent data and explicit result storage.

D1 closes with reviewed capacity evidence and a selected storage, scratch, output and error policy. P16b.2 requires its own E0/E1 review before production implementation. See master specification v1.8 §§6.2–6.11, 14.4, 15.6–15.8, 16.1 and Appendix B.

## Rust capacity replay

The executable [D1 protocol](../../verification/d1_protocol.json) pins both
fixture streams and the experimental capacities. The standard-library
[reference generator](../../verification/d1_fixtures.py) computes results on
the original rational inputs, including the row scales. The
[replay driver](../../verification/run_d1.py) checks that normal and optimized
Python produce the pinned streams and requires matching debug and optimized
output from Rust 1.85.1.

```sh
python3 -B verification/run_d1.py --json target/d1-capacity.json
rustc +1.85.1 --target thumbv7em-none-eabi --crate-type rlib \
  --edition=2021 -D warnings -o target/libd1_embedded.rlib verification/d1/embedded.rs
```

The host replay on `x86_64-unknown-linux-gnu` checked 53 systems across all
three layouts, 45 applicable Dixon solves and six shifted-factor certificates.
The portfolio covers H1 through H32, both the intended and deliberately
alternate H13/H32 right-hand sides, rational polynomial and confluent
interpolation, repeated right-hand sides, a rational metric pencil, singular
and inconsistent systems and bad primes. Unique solutions pass an exact
residual check and match the independent expected coordinates. Rank,
augmented rank and normalized determinants are compared with the reference.
The three H13 residuals exactly match the anti-diagonal reference. Reduction after each rational addition reaches 69, 67 and 70 bits, and the shared-denominator alternative
reaches 73, 72 and 71 bits, in shift order. The addition control reduces a
253-bit intermediate to 127 bits using the common GCD. The corresponding
multiplication control reduces 129 bits to 126 with cross-cancellation.

| Exact workload | Cleared coefficient and RHS input | Retained elimination cells | Raw product | Signed update | Reduced determinant | Reduced solution | Exact solution verifier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H32 determinant only | 85 | 470 | 888 | 884 | 1,966 | — | — |
| H32 solve with row-scaled ones | 89 | 492 | 910 | 908 | 1,966 | 79 | 162 |
| H32 alternate RHS | 85 | 474 | 893 | 892 | 1,966 | 94 | 207 |
| Seeded dense order 16 | 62 | 747 | 1,484 | 1,436 | 86 | 8 | 62 |

Each entry is an observed magnitude-bit width. The H32 scale product reaches
2,130 bits. Dixon uses the same row-cleared coefficient and RHS data and exact
solution verifier. With prime $2^{31}-1$ the intended H13/H32 systems verify
after 2/6 lifts at 62/186 modulus bits. The alternate RHS systems verify after
3/7 lifts at 93/217 modulus bits and have different exact solutions. The replay
rejects mutations to a solution coordinate, rank, determinant and factor
scaling, along with a duplicate fixture ID. The Rust tests include unsuccessful modular reconstruction within
its lift budget and insufficient storage.

| H32 augmented elimination cells | Reserved bytes on this host | Peak magnitude payload bytes |
| --- | ---: | ---: |
| Fixed active-length integer per cell | 557,568 | 35,072 |
| Caller-owned strided slice and descriptors | 160,512 | 35,072 |
| Caller-owned packed slice and descriptors | 76,032 | 35,072 |

These are per-layout matrix-cell buffers with identical elimination arithmetic
and pivoting. The packed layout moved millions of magnitude words during H32
compaction. The counts cover words shifted within the slab, while assignment,
input, outputs, modular lifting, independent verification, interpreter and
stack costs are excluded from these counts. The strided layout reserves 16 words per
cell and the packed layout reserves one shared pool of six words per cell plus
its descriptors. Untimed development checks found an eight-word stride too
small for the seeded dense fixture and a four-word shared allocation too small
for H31. The fixed-capacity arithmetic kernel itself uses 64 64-bit limb slots and builds as a separate `no_std` library for
`thumbv7em-none-eabi`.
The `Vec`-backed host experiment provides cell capacity evidence for these
fixtures. Production stack, scratch, allocation and work limits still require
qualification.

The owner requested an operation-by-operation decision. Use a cheaper path
when it returns the same independently verified result and fits the required
capacity. When a more expensive path is required, record the operation, the
workload that requires it and the resource cost. The decision uses the staged
D1 results and the E0/E1 review of the proposed production contracts.
[P16b.2 arithmetic contract proposal](p16b2-arithmetic-contract.md)

## Checked alternatives and heavy operations

Checked signed `i128` returned the same rational H13 residuals as the limb
kernel. All six exact shifted-factor fixtures matched the reference. Direct
integer norm evaluation exceeded signed `i128` product capacity in the three
H13 cases. Checking the integer clearing equations and transporting the strict
comparison through the positive scale gave the same verdict within `i128`.
The residual timing comparison measured about 18 µs with checked `i128`
against 378–392 µs with fixed 4,096-bit limbs across the three shifts. It
measured the same exact residual operation on prepared inputs. The complete
certificate has a separate verifier, and returning the larger scaled norm
has its own output-capacity requirement. [Matched residual timing](d1-scalar-timing.md)

Determinant recovery can cancel each positive row scale against the current
numerator before multiplying it into the denominator. Each step maintains a
reduced fraction, and subsequent divisions of the numerator preserve its
coprimality with the denominator already accumulated. This recovers the
same determinant on the entire square fixture set. In H32 the peak retained
component in recovery is 1,966 bits, compared with the 2,130-bit raw scale
product. A regression case recovers the exact reduced answer after the raw
scale product would exceed the prototype's 4,096-bit bound.

| Operation | Current disposition |
| --- | --- |
| H13 exact residual and shifted-factor verdict | Use the checked `i128` candidate for this envelope. Keep each capacity failure distinct from a verdict. |
| H32 reduced determinant | **Heavy.** The exact canonical denominator alone requires 1,966 bits. Use row-by-row cancellation to avoid the extra raw scale product. |
| Larger exact square solves | Assess Dixon in P20m against the exact fallback and the measured end-to-end resource envelope. |

The correctness replay also exercises 32-bit limbs with 64-bit intermediate
products, keeping the same 4,096-bit capacity and slab byte budgets. Both limb
widths match the identical exact fixtures on Rust 1.85.1. The 32-bit Thumb
probe compiles and links on the pinned minimum compiler. Hardware runtime
and a production stack budget still require their own measurements.

The [matched solve timing protocol](d1-timing.md) compares identical verified
outputs on an x86-64 Linux host. Dixon was faster than all three fraction-free
layouts on five larger fixtures. The small metric pencil favored fraction-free
elimination by median time, with overlapping sample ranges. The experiment
recorded matrix-cell storage and verifier times. Total solver and fallback
memory, reusable preparation cost and embedded timing remain open.

The bounded 2,048-bit trial compiled with both limb widths. It reproduced all
53 systems across the three layouts, all 45 Dixon solves and all six
shifted-factor certificates in both Rust profiles. The trial uses only the
row-by-row recovery path in Rust. Python independently accounts for the raw
scale-product width. On the tested host, each fixed integer slot took 272
bytes with this budget and 528 bytes with the 4,096-bit budget. The observed
capacity covers this portfolio and its rejection controls.

```sh
python3 -B verification/run_d1.py --integer-bits 2048
python3 -B verification/run_d1.py --integer-bits 2048 --u32-limbs
```
