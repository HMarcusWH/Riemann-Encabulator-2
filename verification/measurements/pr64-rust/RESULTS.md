# Rust measurements for `218f24f`

Candidate tree `00b21f6deafad6695e68620eb6c627b5b0906875`. Local observations on a shared host. See the [protocol and limitations](README.md) before comparing numbers.

## First measurements for the four new finite modules

Rust 1.100.1, one warm-up and 15 measured batches per API. Times include result checks.

| Operation | Calls per batch | Median ns per call |
| --- | ---: | ---: |
| `degree` | 250000 | 1.40 |
| `tensor_index` | 250000 | 1.94 |
| `homogeneous` | 2000 | 722.82 |
| `preserves` | 2000 | 676.77 |
| `neighbors` | 250000 | 5.74 |
| `zero_composite` | 50 | 25,866.24 |
| `commutes` | 24 | 49,128.71 |
| `homotopy` | 24 | 60,783.38 |
| `koszul` | 500000 | 1.34 |
| `permutation_sign` | 2000 | 371.44 |
| `face_into` | 50000 | 16.38 |
| `complement_into` | 20000 | 39.56 |

## Matched calls against alpha.9 `d6bd63f`

Rust 1.85.1, 16 alternating pairs followed by 64 additional pairs for the profiles. Each time is the median across pairs of the within-round median per call. Change is the median ratio of candidate to baseline minus one, in percent. Negative means faster.

### Core

The median paired change across 19 operations was +0.56%.

| Workload | Alpha.9 ns | Candidate ns | Paired change | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| `block_assemble` | 57.50 | 56.55 | -1.57% | 11 |
| `block_extract` | 24.86 | 24.85 | -0.05% | 9 |
| `cauchy-binet` | 289,097.00 | 287,854.50 | +1.30% | 7 |
| `certificate` | 605.14 | 616.57 | +0.80% | 5 |
| `dense-sylvester-checker` | 34,086.50 | 34,501.50 | -0.44% | 10 |
| `dense-sylvester-producer` | 74,768.00 | 75,579.00 | +1.74% | 4 |
| `finite_tree_value` | 28.26 | 28.32 | +0.48% | 6 |
| `hilbert-32-native` | 75,874.50 | 75,503.50 | +0.73% | 6 |
| `hilbert-32-wide` | 5,394,178.50 | 5,423,302.00 | +1.05% | 5 |
| `integer-distinct` | 15,728.10 | 15,763.07 | +1.05% | 7 |
| `integer-equal` | 15,337.04 | 15,578.89 | +1.59% | 7 |
| `matrix_product` | 327.21 | 327.41 | +0.56% | 5 |
| `matrix_quadratic` | 213.73 | 215.06 | +0.67% | 6 |
| `polynomial_evaluate` | 107.77 | 108.39 | +0.05% | 6 |
| `polynomial_interpolate` | 294.07 | 293.45 | +0.39% | 7 |
| `rational-distinct` | 236,890.75 | 239,599.19 | +1.83% | 6 |
| `rational-equal` | 139,080.56 | 140,529.06 | -0.23% | 8 |
| `rational_add` | 29.98 | 29.88 | -0.16% | 9 |
| `rational_reject` | 8.14 | 8.09 | -0.47% | 10 |

### Profiles

The median paired change across 29 operations was +0.36%.

| Workload | Alpha.9 ns | Candidate ns | Paired change | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| `complex-complex` | 711,896.38 | 692,439.38 | -1.21% | 9 |
| `complex-diagonal` | 10,868.88 | 10,882.62 | +1.63% | 7 |
| `complex-real` | 339,856.88 | 341,413.00 | -0.75% | 10 |
| `fraction-1024` | 29,227.42 | 29,468.88 | +0.87% | 7 |
| `fraction-128` | 3,388.16 | 3,327.60 | -0.60% | 9 |
| `fraction-4096` | 164,936.10 | 165,089.62 | -0.27% | 8 |
| `interval-dense` | 1,390,615.00 | 1,415,813.00 | +0.73% | 6 |
| `interval-identity` | 83,259.17 | 80,207.83 | -2.85% | 11 |
| `lattice-1-per-row` | 343,121.10 | 344,532.20 | +0.45% | 7 |
| `lattice-16-per-row` | 785,794.60 | 774,837.10 | -0.05% | 8 |
| `lattice-2-per-row` | 356,141.70 | 356,756.60 | +0.66% | 6 |
| `lattice-24-per-row` | 1,935,521.80 | 1,982,883.40 | +1.05% | 4 |
| `lattice-32-per-row` | 1,937,330.50 | 1,953,648.20 | -0.48% | 9 |
| `lattice-4-per-row` | 406,004.10 | 408,059.10 | +0.74% | 8 |
| `lattice-48-per-row` | 1,927,177.20 | 1,967,055.40 | +2.05% | 5 |
| `lattice-64-per-row` | 1,933,640.00 | 2,005,430.40 | +7.45% | 4 |
| `lattice-8-per-row` | 495,237.80 | 510,972.70 | -0.55% | 8 |
| `product-insert` | 3,572,174.00 | 3,573,190.75 | +0.68% | 7 |
| `residue-1000000007-stride-1` | 307,759.20 | 306,864.35 | +0.20% | 7 |
| `residue-1000000007-stride-16` | 18,346.20 | 20,994.75 | +0.36% | 7 |
| `residue-17-stride-1` | 306,889.95 | 305,590.45 | +0.02% | 8 |
| `residue-17-stride-16` | 17,912.00 | 22,400.30 | +7.46% | 3 |
| `residue-18446744073709551615-stride-1` | 341,652.95 | 318,302.15 | -1.97% | 10 |
| `residue-18446744073709551615-stride-16` | 20,424.85 | 22,375.25 | +2.04% | 8 |
| `sphere-15x8-full` | 77,284.12 | 76,483.62 | +0.46% | 7 |
| `sphere-1x128-full` | 81,536.25 | 81,131.94 | -0.51% | 9 |
| `sphere-2x64-full` | 439,121.25 | 469,614.81 | +3.60% | 5 |
| `sphere-6x16-full` | 96,391.19 | 95,638.75 | -2.89% | 9 |
| `transpose-4x4` | 94,758.75 | 93,790.38 | -1.32% | 9 |

### Profiles confirmation, 64 additional pairs

The median paired change across 29 operations was +0.96%.

| Workload | Alpha.9 ns | Candidate ns | Paired change | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| `complex-complex` | 683,630.62 | 696,346.00 | +1.78% | 28 |
| `complex-diagonal` | 10,076.38 | 10,346.75 | +1.92% | 27 |
| `complex-real` | 330,278.50 | 333,325.62 | -0.18% | 33 |
| `fraction-1024` | 26,886.59 | 27,436.88 | +1.41% | 31 |
| `fraction-128` | 3,176.91 | 3,088.50 | -0.52% | 33 |
| `fraction-4096` | 156,086.67 | 153,884.00 | +0.39% | 32 |
| `interval-dense` | 1,355,956.50 | 1,335,200.50 | +0.72% | 32 |
| `interval-identity` | 71,496.17 | 74,602.50 | +1.67% | 30 |
| `lattice-1-per-row` | 338,178.40 | 338,526.00 | +0.96% | 28 |
| `lattice-16-per-row` | 731,434.00 | 741,586.20 | +3.49% | 27 |
| `lattice-2-per-row` | 351,817.00 | 346,957.70 | -2.11% | 35 |
| `lattice-24-per-row` | 1,772,750.60 | 1,740,400.00 | -0.22% | 33 |
| `lattice-32-per-row` | 1,797,419.00 | 1,751,705.20 | -1.41% | 34 |
| `lattice-4-per-row` | 414,679.00 | 403,866.70 | -0.33% | 33 |
| `lattice-48-per-row` | 1,821,526.40 | 1,855,970.40 | +2.53% | 28 |
| `lattice-64-per-row` | 1,775,669.30 | 1,820,074.30 | +1.24% | 31 |
| `lattice-8-per-row` | 498,153.90 | 505,988.80 | +0.92% | 29 |
| `product-insert` | 3,568,093.25 | 3,626,200.50 | +0.18% | 30 |
| `residue-1000000007-stride-1` | 307,366.45 | 307,216.20 | -3.16% | 33 |
| `residue-1000000007-stride-16` | 18,566.95 | 18,824.90 | +2.93% | 27 |
| `residue-17-stride-1` | 296,337.30 | 298,574.65 | +0.35% | 32 |
| `residue-17-stride-16` | 18,156.40 | 19,298.65 | +5.15% | 28 |
| `residue-18446744073709551615-stride-1` | 319,102.15 | 320,592.40 | +2.19% | 27 |
| `residue-18446744073709551615-stride-16` | 18,845.00 | 20,479.40 | +4.75% | 28 |
| `sphere-15x8-full` | 76,027.88 | 75,163.44 | +0.81% | 31 |
| `sphere-1x128-full` | 73,286.88 | 72,100.69 | +0.66% | 31 |
| `sphere-2x64-full` | 422,627.38 | 435,069.81 | +5.11% | 25 |
| `sphere-6x16-full` | 91,165.69 | 90,687.50 | +4.06% | 28 |
| `transpose-4x4` | 89,501.31 | 91,127.62 | +2.28% | 29 |

### Five layout controls

Separate candidate process with the ordinary operation first for each of 16 rounds. Each cell reports the median ns per call.

| Alternative | Time | Control | Time |
| --- | ---: | ---: | ---: |
| `product-scratch` | 640,274.00 | `product-insert` | 3,603,033.75 |
| `sphere-15x8-packed` | 75,840.69 | `sphere-15x8-full` | 79,779.81 |
| `sphere-1x128-packed` | 59,920.44 | `sphere-1x128-full` | 71,000.94 |
| `sphere-2x64-packed` | 425,813.38 | `sphere-2x64-full` | 426,064.38 |
| `sphere-6x16-packed` | 95,633.06 | `sphere-6x16-full` | 92,800.62 |

## Fixed cases and lattice calls

Each cell gives the median ns per checked call across three fixed or 15 lattice batches of 1,000 calls. The lattice smoke pass is excluded.

| Case | Outcome | 1.85.1 | 1.100.1 |
| --- | ---: | ---: | ---: |
| `block_assemble` | accepted | 59.75 | 65.07 |
| `block_extract` | accepted | 25.46 | 41.36 |
| `certificate` | accepted | 625.77 | 525.49 |
| `finite_tree_value` | accepted | 29.02 | 34.48 |
| `matrix_product` | accepted | 297.85 | 181.20 |
| `matrix_quadratic` | accepted | 184.04 | 205.95 |
| `polynomial_evaluate` | accepted | 116.45 | 101.52 |
| `polynomial_interpolate` | accepted | 305.14 | 273.51 |
| `rational_add` | accepted | 27.76 | 25.32 |
| `rational_reject` | refused | 7.09 | 4.91 |
| `digit_shift_16` | accepted | 642.49 | 470.75 |
| `digit_shift_256` | accepted | 9,253.67 | 6,033.01 |
| `digit_shift_64` | accepted | 2,324.87 | 1,616.76 |
| `digit_shift_refuse` | refused | 282.91 | 309.84 |
| `elimination_narrow` | accepted | 140.81 | 116.68 |
| `elimination_wide` | accepted | 233.28 | 197.69 |
| `least_exponent_scan` | accepted | 16,655.41 | 17,835.00 |
| `lift_construct` | accepted | 49,419.93 | 48,747.79 |
| `lift_entry` | accepted | 120.43 | 95.36 |
| `lift_verify` | accepted | 261,156.34 | 273,098.07 |
| `modulus_split_wide` | accepted | 3,225.57 | 2,576.59 |
| `obstruction_divisor` | accepted | 78.42 | 59.18 |
| `order_merge_wide` | accepted | 711.52 | 571.04 |
| `pinning_accept` | accepted | 605.39 | 579.20 |
| `pinning_refuse` | refused | 877.52 | 892.40 |
| `pinning_swap_sweep` | accepted | 347,054.42 | 324,928.70 |
| `primitive_extract_wide` | accepted | 4,789.56 | 3,875.63 |
| `rank_floor_accept` | accepted | 102.89 | 112.90 |
| `rank_floor_refuse` | refused | 61.80 | 62.72 |
| `rank_floor_scan` | accepted | 114.22 | 120.25 |
| `uniform_order_split` | accepted | 683.61 | 575.54 |
| `uniform_order_wide` | accepted | 3,094.67 | 2,448.52 |
| `unitary_split_narrow` | accepted | 128.79 | 123.84 |
| `unitary_split_wide` | accepted | 3,722.62 | 3,145.80 |


| Capacity case | Median ms over five trials on 1.85.1 |
| --- | ---: |
| `cauchy-binet` | 0.278 |
| `dense-sylvester-checker` | 0.030 |
| `dense-sylvester-producer` | 0.064 |
| `hilbert-32-native` | 0.069 |
| `hilbert-32-wide` | 5.195 |

## Exact systems on Rust 1.85.1

Times in µs use 12 trials per lane. Checked solves use the protocol’s nearest-rank p50, excluding the separate recheck. The H13 residuals use the arithmetic median. The routed run has its own packed and Dixon controls.

| System | fixed | strided | packed | dixon |
| --- | ---: | ---: | ---: | ---: |
| `confluent-hermite-10` | 861.72 | 820.50 | 846.92 | 68.66 |
| `hilbert-13-solve` | 526.09 | 565.98 | 591.25 | 115.91 |
| `hilbert-32-solve` | 105,067.20 | 106,570.59 | 107,400.13 | 1,289.57 |
| `rational-metric-pencil-two-rhs` | 9.30 | 9.59 | 10.06 | 12.09 |
| `seeded-banded-12` | 427.47 | 479.14 | 493.20 | 75.04 |
| `seeded-dense-16` | 11,581.74 | 11,843.65 | 12,858.75 | 131.27 |


| System | Choice | packed | dixon | routed |
| --- | ---: | ---: | ---: | ---: |
| `confluent-hermite-10` | dixon | 1,057.58 | 77.44 | 73.26 |
| `hilbert-13-solve` | dixon | 587.58 | 122.19 | 115.17 |
| `hilbert-32-solve` | dixon | 142,300.46 | 1,418.00 | 1,495.67 |
| `rational-metric-pencil-two-rhs` | packed | 7.77 | 11.16 | 7.79 |
| `seeded-banded-12` | dixon | 523.03 | 84.33 | 74.29 |
| `seeded-dense-16` | dixon | 12,734.91 | 143.26 | 131.30 |


| H13 residual | checked-i128 | fixed-limbs |
| --- | ---: | ---: |
| `h13-residual-shift-1` | 29.78 | 548.05 |
| `h13-residual-shift-1-13` | 33.52 | 617.18 |
| `h13-residual-shift-1-2` | 41.40 | 599.85 |

## Native APIs on Rust 1.100.1

Each run used six trials per operation. The filter verified nine inputs, refused nine by default and rejected nine changed goals and 18 corruptions. The screen took the stored route 35 times, bounded 2, fallback 406 and no route 286.

| API input | First µs | Repeat µs |
| --- | ---: | ---: |
| `direct` | 0.691 | 0.754 |
| `filter-policy-1024` | 20,813.989 | 20,859.095 |
| `filter-policy-128` | 652.109 | 636.641 |
| `filter-policy-16` | 74.547 | 78.413 |
| `filter-policy-2048` | 62,073.029 | 52,047.592 |
| `filter-policy-256` | 1,802.386 | 1,808.209 |
| `filter-policy-32` | 139.215 | 142.395 |
| `filter-policy-4096` | 175,308.206 | 163,429.291 |
| `filter-policy-512` | 7,804.687 | 7,583.012 |
| `filter-policy-64` | 300.093 | 318.881 |
| `mobius-1024` | 11,069.065 | 10,072.970 |
| `mobius-128` | 116.581 | 116.481 |
| `mobius-16` | 2.684 | 2.719 |
| `mobius-2048` | 53,379.529 | 47,209.000 |
| `mobius-256` | 566.690 | 558.413 |
| `mobius-32` | 7.997 | 8.979 |
| `mobius-4096` | 648,045.615 | 484,701.150 |
| `mobius-512` | 2,321.194 | 2,174.682 |
| `mobius-64` | 33.080 | 31.938 |
| `ratio-fit` | 695.574 | 619.612 |
| `ratio-next` | 20.796 | 21.312 |
| `screened` | 0.904 | 0.903 |

Reduction compares 32 alternating pairs per run against the alpha.9 tag.

| Shape | First paired change | Repeat |
| --- | ---: | ---: |
| `reduction-dense-16` | -1.35% | -8.35% |
| `reduction-sparse-1` | +0.98% | -4.56% |
| `reduction-sparse-128` | +1.38% | -2.60% |
| `reduction-sparse-16` | -2.53% | +3.95% |
| `reduction-sparse-512` | +5.58% | +1.56% |
