# Alpha.9 measurements

[Protocol and source revisions](README.md) · [Recorded inputs to these tables](samples) · [Recalculate](report.py)

## Rust calls

Each comparison uses 16 alternating pairs. Each time is the median in ns per call. The change is the median of the paired percentage changes. A negative change means a shorter time.

| Original revision | 19 core | 29 profiles |
| --- | ---: | ---: |
| `d15cdbb` | -0.73% | -0.51% |
| `c30854a` | -0.42% | +5.65% |
| `488b503` | -6.75% | -47.36% |
| `71b0f1b` | -1.88% | +0.50% |


| Workload | Alpha.8 ns | Alpha.9 ns | Paired change | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| `block_assemble` | 56.98 | 38.16 | -8.31% | 10 |
| `block_extract` | 23.22 | 22.00 | -0.05% | 8 |
| `cauchy-binet` | 246,206.00 | 176,095.50 | -1.69% | 9 |
| `certificate` | 506.17 | 381.22 | +1.08% | 7 |
| `dense-sylvester-checker` | 24,277.00 | 20,561.00 | -1.41% | 12 |
| `dense-sylvester-producer` | 51,968.50 | 44,992.50 | -0.60% | 11 |
| `finite_tree_value` | 27.93 | 24.11 | -1.04% | 13 |
| `hilbert-32-native` | 48,072.50 | 46,590.00 | -1.85% | 12 |
| `hilbert-32-wide` | 5,155,368.00 | 4,576,556.00 | -1.82% | 9 |
| `integer-distinct` | 15,116.20 | 11,105.09 | -4.44% | 10 |
| `integer-equal` | 12,008.07 | 10,465.40 | +2.23% | 7 |
| `matrix_product` | 232.56 | 215.13 | +0.58% | 6 |
| `matrix_quadratic` | 155.22 | 112.95 | -0.73% | 11 |
| `polynomial_evaluate` | 71.69 | 57.20 | +0.02% | 6 |
| `polynomial_interpolate` | 214.69 | 185.26 | +1.06% | 5 |
| `rational-distinct` | 204,386.06 | 138,837.94 | -2.88% | 12 |
| `rational-equal` | 120,886.50 | 89,066.69 | -6.30% | 11 |
| `rational_add` | 23.64 | 19.42 | +0.50% | 7 |
| `rational_reject` | 6.85 | 5.47 | +0.00% | 7 |
| `complex-complex` | 718,639.75 | 711,040.88 | -1.45% | 10 |
| `complex-diagonal` | 11,238.25 | 9,910.00 | -10.61% | 11 |
| `complex-real` | 343,226.75 | 342,562.00 | -12.92% | 10 |
| `fraction-1024` | 27,139.30 | 28,909.87 | +17.83% | 6 |
| `fraction-128` | 3,294.49 | 3,400.82 | +3.28% | 7 |
| `fraction-4096` | 338,100.89 | 431,114.29 | +25.36% | 6 |
| `interval-dense` | 1,393,318.50 | 1,382,677.50 | +4.42% | 7 |
| `interval-identity` | 80,911.83 | 75,755.83 | -6.58% | 11 |
| `lattice-1-per-row` | 341,480.30 | 333,995.00 | -3.93% | 9 |
| `lattice-16-per-row` | 1,568,726.50 | 1,626,863.40 | -0.08% | 8 |
| `lattice-2-per-row` | 354,361.70 | 345,946.00 | -3.27% | 9 |
| `lattice-24-per-row` | 4,596,195.10 | 4,733,383.60 | -1.77% | 8 |
| `lattice-32-per-row` | 4,521,638.90 | 5,361,938.30 | +39.72% | 5 |
| `lattice-4-per-row` | 410,850.80 | 399,173.20 | -3.03% | 9 |
| `lattice-48-per-row` | 5,235,313.50 | 4,918,671.70 | +1.74% | 8 |
| `lattice-64-per-row` | 4,669,054.50 | 5,380,079.70 | +14.79% | 7 |
| `lattice-8-per-row` | 509,578.50 | 516,563.90 | +0.73% | 7 |
| `product-insert` | 8,150,192.50 | 7,629,956.00 | +5.70% | 7 |
| `residue-1000000007-stride-1` | 688,448.80 | 653,769.20 | -2.73% | 8 |
| `residue-1000000007-stride-16` | 20,921.05 | 20,896.95 | -0.51% | 8 |
| `residue-17-stride-1` | 321,205.25 | 327,156.75 | +1.05% | 8 |
| `residue-17-stride-16` | 17,996.60 | 19,962.05 | +6.89% | 6 |
| `residue-18446744073709551615-stride-1` | 744,121.70 | 683,324.20 | -3.53% | 9 |
| `residue-18446744073709551615-stride-16` | 20,618.00 | 18,861.35 | -8.39% | 10 |
| `sphere-15x8-full` | 79,630.50 | 77,523.69 | +0.75% | 7 |
| `sphere-1x128-full` | 75,331.00 | 70,494.25 | -2.89% | 9 |
| `sphere-2x64-full` | 1,372,867.62 | 959,803.62 | -5.03% | 12 |
| `sphere-6x16-full` | 99,976.88 | 113,506.56 | -1.84% | 9 |
| `transpose-4x4` | 86,732.50 | 93,399.38 | +9.20% | 5 |

### Fixed integer-lattice workloads

Each compiler ran a smoke pass and 15 batches of 1,000 calls per operation. Three fixtures exercise expected refusals. Each cell gives the median ns per call.

| Workload | Expected | Rust 1.85.1 | Rust 1.100.1 |
| --- | ---: | ---: | ---: |
| `digit_shift_16` | accepted | 516.68 | 430.66 |
| `digit_shift_256` | accepted | 24,423.44 | 17,892.74 |
| `digit_shift_64` | accepted | 9,986.17 | 1,537.86 |
| `digit_shift_refuse` | refused | 262.73 | 283.58 |
| `elimination_narrow` | accepted | 92.12 | 119.20 |
| `elimination_wide` | accepted | 177.50 | 196.53 |
| `least_exponent_scan` | accepted | 48,129.58 | 63,121.65 |
| `lift_construct` | accepted | 128,781.62 | 135,721.08 |
| `lift_entry` | accepted | 92.26 | 92.76 |
| `lift_verify` | accepted | 697,925.10 | 733,203.63 |
| `modulus_split_wide` | accepted | 9,946.71 | 9,588.78 |
| `obstruction_divisor` | accepted | 44.66 | 60.28 |
| `order_merge_wide` | accepted | 405.53 | 514.82 |
| `pinning_accept` | accepted | 337.40 | 500.33 |
| `pinning_refuse` | refused | 457.59 | 818.34 |
| `pinning_swap_sweep` | accepted | 715,048.69 | 829,727.42 |
| `primitive_extract_wide` | accepted | 11,424.10 | 11,910.47 |
| `rank_floor_accept` | accepted | 59.92 | 108.91 |
| `rank_floor_refuse` | refused | 35.99 | 58.30 |
| `rank_floor_scan` | accepted | 65.57 | 116.61 |
| `uniform_order_split` | accepted | 431.76 | 592.38 |
| `uniform_order_wide` | accepted | 9,943.05 | 2,492.19 |
| `unitary_split_narrow` | accepted | 68.50 | 104.09 |
| `unitary_split_wide` | accepted | 9,058.53 | 9,678.30 |

### Capacity and native API probes

| P24 operation | Median ms over five trials |
| --- | ---: |
| `cauchy-binet` | 0.278 |
| `dense-sylvester-checker` | 0.032 |
| `dense-sylvester-producer` | 0.071 |
| `hilbert-32-native` | 0.074 |
| `hilbert-32-wide` | 9.427 |

Both runs report six trials per API. The second run followed the first under a different host load.

| API input | First run µs | Repeat µs |
| --- | ---: | ---: |
| `direct` | 0.720 | 0.654 |
| `filter-policy-1024` | 40,403.344 | 44,279.327 |
| `filter-policy-128` | 642.869 | 688.101 |
| `filter-policy-16` | 83.847 | 82.269 |
| `filter-policy-2048` | 137,585.819 | 142,290.724 |
| `filter-policy-256` | 1,841.419 | 1,733.121 |
| `filter-policy-32` | 138.418 | 126.710 |
| `filter-policy-4096` | 297,845.179 | 353,783.345 |
| `filter-policy-512` | 14,625.254 | 14,854.897 |
| `filter-policy-64` | 335.951 | 255.886 |
| `mobius-1024` | 20,353.812 | 24,049.864 |
| `mobius-128` | 141.083 | 109.535 |
| `mobius-16` | 2.795 | 2.353 |
| `mobius-2048` | 121,850.261 | 153,521.481 |
| `mobius-256` | 528.741 | 581.035 |
| `mobius-32` | 8.463 | 7.271 |
| `mobius-4096` | 1,122,418.904 | 1,199,259.248 |
| `mobius-512` | 2,286.450 | 4,039.380 |
| `mobius-64` | 33.080 | 27.101 |
| `ratio-fit` | 1,215.919 | 1,383.049 |
| `ratio-next` | 39.122 | 46.319 |
| `screened` | 0.892 | 0.901 |

### Sparse replay against PR 58

Each factor is the median of 32 paired baseline times divided by candidate times. A value above one means faster replay. The spread between runs matters for short calls.

| Shape | Run 1 | Repeat |
| --- | ---: | ---: |
| `reduction-dense-16` | 1.02× | 1.06× |
| `reduction-sparse-1` | 1.14× | 1.09× |
| `reduction-sparse-128` | 10.45× | 11.08× |
| `reduction-sparse-16` | 2.61× | 2.46× |
| `reduction-sparse-512` | 70.60× | 62.26× |

## Exact solves

Each column reports the checked solve median in µs. The routed driver has its own packed and Dixon controls, measured in the same process. Its choice is fixed by shape.

| System | fixed | strided | packed | dixon |
| --- | ---: | ---: | ---: | ---: |
| `confluent-hermite-10` | 1,292.52 | 1,623.06 | 1,563.06 | 76.35 |
| `hilbert-13-solve` | 572.48 | 579.40 | 583.65 | 132.53 |
| `hilbert-32-solve` | 166,423.24 | 165,756.49 | 181,089.20 | 2,437.34 |
| `rational-metric-pencil-two-rhs` | 7.75 | 7.81 | 7.90 | 10.18 |
| `seeded-banded-12` | 899.11 | 936.75 | 495.40 | 75.06 |
| `seeded-dense-16` | 20,323.25 | 22,427.06 | 18,554.56 | 117.55 |


| System | packed | dixon | routed |
| --- | ---: | ---: | ---: |
| `confluent-hermite-10` | 1,041.88 | 63.21 | 56.98 |
| `hilbert-13-solve` | 606.63 | 131.27 | 121.72 |
| `hilbert-32-solve` | 153,261.48 | 1,122.50 | 1,092.89 |
| `rational-metric-pencil-two-rhs` | 8.02 | 10.03 | 9.10 |
| `seeded-banded-12` | 513.14 | 80.58 | 77.86 |
| `seeded-dense-16` | 12,234.32 | 139.11 | 125.46 |


| H13 residual | Checked i128 µs | Fixed limbs µs |
| --- | ---: | ---: |
| `h13-residual-shift-1` | 19.87 | 774.83 |
| `h13-residual-shift-1-13` | 27.83 | 1,028.98 |
| `h13-residual-shift-1-2` | 18.34 | 660.10 |

## Coverage and proof outcomes

| Split / budget | Cases | Auto | Span | Lost | Auto work | Span work |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| development/100000 | 1152 | 1152 | 1152 | 0 | 3139152 | 3139152 |
| development/600 | 1152 | 519 | 591 | 0 | 1287600 | 1388184 |
| heldout/100000 | 3456 | 3456 | 3456 | 0 | 9407508 | 9407508 |
| heldout/600 | 3456 | 1554 | 1770 | 0 | 3827439 | 4129221 |
| sentinel/100000 | 12 | 12 | 12 | 0 | 44826 | 44826 |
| sentinel/600 | 12 | 4 | 4 | 0 | 11188 | 11188 |


| LP solve cap | Full columns | PR 58 reduced | Alpha.9 reduced |
| --- | ---: | ---: | ---: |
| 2 | 1 | 26 | 96 |
| 8 | 26 | 90 | 96 |
| 32 | 51 | 96 | 96 |
| 256 | 83 | 96 | 96 |


| Route | Proved | Rejected | Budget stop | Open | Wrong accepts |
| --- | ---: | ---: | ---: | ---: | ---: |
| direct | 4 | 2 | 0 | 0 | 0 |
| manual | 3 | 2 | 1 | 0 | 0 |
| planner | 3 | 2 | 1 | 0 | 0 |
| provider | 3 | 2 | 1 | 0 | 0 |

## Recurrence and request timing

Four rotations used the same 1,400 models. Each panel time is the median total in seconds, including construction, verification and state updates where applicable.

| Method | Verified | Original 1,000 | Fresh A (200) | Fresh B (200) |
| --- | ---: | ---: | ---: | ---: |
| `wide` | 1400 | 8.118 | 2.431 | 2.863 |
| `BM` | 1400 | 7.955 | 1.917 | 2.465 |
| `screen_only` | 1171 | 10.174 | 6.067 | 5.062 |
| `screen_then_full` | 1400 | 12.800 | 6.885 | 6.573 |


| 50 targets | Search and check ms | With external replay ms |
| --- | ---: | ---: |
| `batch_auto` | 1,427.57 | 2,438.10 |
| `batch_transfer_first` | 1,358.87 | 2,649.65 |
| `direct` | 1,466.66 | 2,634.29 |
| `transfer_first` | 1,759.65 | 2,997.83 |


| Tool | Items | Median ms per item |
| --- | ---: | ---: |
| `exact_arithmetic` | 1 | 319.750 |
| `exact_arithmetic_batch` | 1 | 398.483 |
| `exact_arithmetic_batch` | 16 | 21.940 |
| `exact_arithmetic_batch` | 64 | 3.567 |
| `exact_arithmetic_batch` | 128 | 1.740 |
| `linear_program` | 1 | 576.090 |
| `linear_program_batch` | 1 | 527.859 |
| `linear_program_batch` | 4 | 109.974 |
| `linear_program_batch` | 8 | 83.491 |
| `psd_budget` | 1 | 598.637 |
| `psd_budget_batch` | 1 | 540.377 |
| `psd_budget_batch` | 16 | 39.936 |
| `psd_budget_batch` | 64 | 8.499 |
| `psd_budget_batch` | 128 | 4.427 |

## Workflow comparisons

Wall time medians in ms. The two comparisons use eight and sixteen alternating pairs against `71b0f1b`. The planner uses 50 targets.

| Task | Before (8) | Alpha.9 (8) | Before (16) | Alpha.9 (16) |
| --- | ---: | ---: | ---: | ---: |
| pack_32 | 766.738 | 220.641 | 899.300 | 178.703 |
| replay_32 | 285.208 | 50.640 | 343.831 | 44.724 |
| tradeoff | 187.841 | 13.892 | 150.925 | 14.727 |
| last_scenario | 1,461.179 | 56.551 | 1,256.131 | 48.889 |
| planner_50 | 7,571.137 | 4,334.068 | 6,735.401 | 3,654.425 |

The affine checker used the same certificates as PR 58. Each cell is the median paired speedup.

| Rank | Warm | Fresh process | Warm repeat | Fresh repeat |
| --- | ---: | ---: | ---: | ---: |
| 3 | 1.19× | 1.00× | 1.16× | 1.00× |
| 4 | 1.03× | 0.98× | 3.87× | 0.91× |
| 5 | 1.69× | 1.04× | 1.50× | 1.07× |
| 6 | 8.78× | 4.17× | 8.66× | 4.51× |

Each scope has 20 tasks. The paired route timings include six batches per arm.

| Scope | PR 58 ms | Alpha.9 ms | PR 58 repeat ms | Alpha.9 repeat ms |
| --- | ---: | ---: | ---: | ---: |
| given_initial_state | 301.72 | 77.22 | 213.15 | 89.91 |
| all_states | 358.00 | 138.97 | 316.46 | 96.90 |
| samples | 170.57 | 51.46 | 611.64 | 181.49 |

[Return to the study index](README.md)
