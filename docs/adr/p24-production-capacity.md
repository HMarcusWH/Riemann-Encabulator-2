# P24 bounded production capacity evidence

The host probe runs three public production paths with fixed exact inputs. The Python runner checks the actual values, resource outcomes and workspace entry counts before displaying elapsed times. The timings are informational samples for these inputs.

| Path | Exact result and capacity boundary | Caller workspace on the sampled x86-64 target |
|---|---|---|
| P20a Hilbert-32 determinant | Native arithmetic returns `Capacity(EliminationProduct)`. The 2,048-bit result has numerator 1 and a 1,966-bit denominator. The canonical fraction SHA-256 is `15d6fd003fec59f6cea87060a6d6a06837048e9bfaeaf8733e563894ebc0f71d`. | 1,056 integer entries per profile. Native uses 16,896 bytes. The fixed-limb profile uses 287,232 bytes. |
| P22b dense Sylvester separation | Two order-four pencils have disjoint generalized spectra. At cap 16 the actual dense operator has rank 16 and determinant 212625. Cap 15 returns its typed limit error before writes. The certificate contains 16 row indices, 16 column indices and no dependency coefficients. | Producer uses 256 dense rationals, 16 kernel rationals, 256 rank integers, 32 rank indices and 256 rank rationals, for 21,248 bytes. The independent redo uses two 256-entry rational buffers for 16,384 bytes. |
| X14 signed Cauchy–Binet | A 10-row, 5-column Vandermonde frame with signed weights has 252 subsets. Both exact sides equal 81431559705600 at cap 252. Cap 251 returns `SubsetLimit` before writes. | 25 rational entries, 30 determinant integer entries and 5 row indices, for 1,320 bytes. |

The Hilbert fixture and factorial determinant are reused from the [P20a production replay](../../verification/p20a/verify_production.py). The runner compares the entire reduced fraction with that independent result. The Sylvester fixture uses the even levels 0, 2, 4, 6 in the domain and the odd levels 1, 3, 5, 7 in the codomain. Each diagonal pair undergoes a nonorthogonal unit triangular change of coordinates. The product of eigenvalue differences gives the independent determinant. The probe also rebuilds the actual dense operator and checks every rank certificate through the public accepting verifier. The signed Cauchy–Binet oracle uses the [X14 permutation determinant](../../verification/x14_reference.py) and independently sums signed squared Vandermonde minors. The zero weight participates in the declared subset count.

## Reproduce

Run these commands from the repository root with the pinned Rust toolchains and Python 3 available.

```bash
python3 -B verification/run_p24_capacity.py --profile release --trials 3
python3 -B verification/run_p24_capacity.py --toolchain 1.85.0 --profile debug --trials 1
```

The probe builds in a temporary directory and links the production library. It preallocates each caller buffer, checks both caps on the production entry points using sentinel contents, and reuses the workspaces for timed calls. Hilbert timings cover the two determinant calls with separate working storage. Sylvester timings cover construction and the independent checker separately. Its untimed determinant cross-check uses an additional 272 native integer entries. Cauchy–Binet timing covers both sides of the production identity. The byte counts cover the named caller buffers. Inputs, metric setup, output formatting and the Python oracles run outside the timing intervals.

## Observed host timings

These are elapsed nanoseconds for three release invocations on the sampled AMD EPYC 9V74 Linux host with Rust 1.85.1, using the production library at `fe9ddf4`. The middle value is the middle sorted sample. Native Hilbert timing ends at the checked capacity rejection. The wider timing covers the completed determinant. The exact outcomes and entry counts are the regression checks.

| Operation | Minimum | Middle | Maximum |
|---|---:|---:|---:|
| Hilbert-32 native checked capacity | 47,971 | 65,407 | 66,889 |
| Hilbert-32 exact 2,048-bit determinant | 79,804,736 | 105,325,327 | 138,019,877 |
| Dense Sylvester construction | 162,490 | 168,459 | 179,946 |
| Dense Sylvester independent check | 119,977 | 125,436 | 128,871 |
| Capped signed Cauchy–Binet | 292,092 | 297,570 | 368,094 |
