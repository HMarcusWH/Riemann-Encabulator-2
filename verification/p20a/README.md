# P20a verification prototype

This host probe reuses D1 row-pivoted Bareiss elimination and its checked integer
backend. It clears rational rows with positive LCMs. Determinant recovery
cancels each scale before accumulating the reduced rational denominator. Rank
construction captures the original selected rows and columns during elimination
and solves the transformed triangular block against each free column. The
certificate stores those two index lists and the resulting rational dependency
columns in ascending free-column order.

The separate checker tests the selected minor by ordinary rational elimination
in the original coordinates. It reconstructs every free column from the actual
input and the supplied coefficients. It reports malformed and disproved witnesses
separately from exhausted scratch or checked arithmetic. It needs `r*r` caller-
owned rational entries for the minor at rank `r`.

Run the pinned exact replay in both build profiles.

```sh
python3 -B verification/p20a/verify.py
python3 -B -O verification/p20a/verify.py --toolchain 1.85.0 --integer-bits 2048 --u32-limbs
```

The Python `Fraction` oracle recomputes rank, determinant, minor invertibility
and each original-coordinate dependency. The Rust controls exercise altered
upper and lower bounds, malformed certificates, empty axes, arithmetic capacity,
and insufficient independent verifier scratch. One control establishes full rank
even when the exact reduced determinant exceeds the integer capacity. Another
shows how a determinant of one can need larger temporary products.

The producer currently allocates two `m*n` integer buffers, row-scale and pivot
metadata, its `r*(n-r)` result and a length-`r` back-substitution vector. The
independent checker runs after the producer drops its elimination buffers. The
D1 stack and integer scratch model applies. Production caller-workspace limits,
typed elimination stages and the success envelope remain review items. The
observer is compiled through `d1_rank_skeleton` for this probe. The D1 receipt
remains associated with its own recorded source digest.
[Proposed P20a contract](../../docs/adr/p20a-contract.md)

## Production replay

The production probe links the library and drives its public caller-workspace
API. It checks all 1,625 matrices above against the independent `Fraction`
results, rechecks each rank certificate with fresh workspace, and compares
native square nonsingularity to the independently checked rank. Square
cases also exercise both determinant capacities. For the order-32 Hilbert
matrix, the checker computes the independent factorial formula and checks
the entire exact determinant, whose reduced denominator has 1,966 bits.
The native backend reports capacity on that case.

```sh
python3 -B verification/p20a/verify_production.py
python3 -B -O verification/p20a/verify_production.py --release
cargo +1.85.1 test --offline --locked --test test_exact_elimination
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```

## Proposed scope records

`p20a-certified-elimination` records 1,979 paired reference cases from the
production fixture target. They comprise 1,625 rank cases, 118 native
determinant cases, 118 fixed-width determinant cases, 117 nonsingularity
cases and one signed-word representation case. The matrix and integer
fixtures have these SHA-256 digests.

| Fixture | SHA-256 |
| --- | --- |
| `tests/fixtures/p20a-production.tsv` | `e7255dc501585c4b65b6aa506fd994e06b537fc7f7fb0450564dba045ea3cdd6` |
| `tests/fixtures/p20a-integer2048.tsv` | `0d13e9e44fa058e4c747fa53098e3759298ceb5ca63c96a678cfd95d6e3ad7e6` |

```sh
python3 -B verification/p20a_production_reference.py
python3 -B -O verification/p20a_production_reference.py
cargo +1.85.1 test --offline --locked --test p20a_production_reference -- --nocapture --test-threads=1
cargo +1.85.1 test --offline --locked --release --test p20a_production_reference -- --nocapture --test-threads=1
```

The declared 116 API entries include both module exports. The 16 callable
shapes, 14 field types, three associated constants and 24 variant shapes
were compared with the pinned schema-42 compiler output for independent
source/actual checking at candidate `fe9ddf4c391ae79bc470cdefdf5f33f3a8e191fe`,
tree `ee45a3257cb174e426c070a592e7627c7da70154`. Raw Rustdoc SHA-256 was
`9fe4d917a89877e47c752b825b806f10ddf60ba3bc92a2e44ca737d905e2147c`.
The observations and proposed scope require independent admission.
