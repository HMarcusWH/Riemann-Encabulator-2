# Alpha.11 timing and resource measurements

Each time cell shows median / p95. See the [method and replay commands](README.md) before comparing different phases.

## Matched historical CLI runs

Each phase includes a new CLI process. Times are in microseconds. The [raw observations](results/comparison.json) are ordered by request, build and phase.

| Subject | Alpha.10 solve | Alpha.11 solve | Alpha.10 check | Alpha.11 check |
|---|---:|---:|---:|---:|
| all | 2204.50 / 4780.00 | 2265.50 / 5124.00 | 1928.00 / 4752.00 | 1952.00 / 4454.00 |
| causal_complex | 1964.50 / 4931.00 | 2010.00 / 4774.00 | 1816.00 / 5376.00 | 1807.50 / 4454.00 |
| integral_tower | 1683.00 / 3958.00 | 1692.00 / 3587.00 | 1571.50 / 3051.00 | 1579.00 / 4503.00 |
| presented_map | 2542.00 / 5654.00 | 2544.50 / 5699.00 | 2165.50 / 4485.00 | 2149.00 / 4546.00 |

## Cold runs in milliseconds

The formal review includes the independent checker. The MCP column measures planning over stdio.

| Request | Native solve | Native check | Formal review | MCP plan |
|---|---:|---:|---:|---:|
| classes-0 | 2.55 / 4.72 | 2.41 / 4.06 | 183.58 / 202.90 | 133.05 / 278.56 |
| completion-0 | 6.12 / 8.04 | 3.79 / 8.58 | 12395.31 / 13080.61 | 155.19 / 234.63 |
| condition-0 | 2.76 / 3.87 | 1.53 / 2.05 | 11778.78 / 12097.08 | 161.11 / 196.85 |
| graded-0 | 3.28 / 5.00 | 2.22 / 2.50 | 9102.62 / 9749.77 | 147.86 / 160.68 |
| hidden-0 | 2.84 / 4.35 | 2.82 / 4.31 | 12356.26 / 12394.73 | 159.36 / 229.60 |
| lag-0 | 2.86 / 3.25 | 2.28 / 3.27 | 470.99 / 499.17 | 141.04 / 305.87 |
| operad-0 | 2.32 / 2.45 | 1.61 / 1.90 | 276.34 / 292.96 | 147.01 / 149.32 |
| product-0 | 6.14 / 6.66 | 2.02 / 2.40 | 12692.59 / 12775.12 | 170.81 / 175.47 |
| sum-0 | 2.98 / 5.13 | 2.23 / 2.50 | 12373.11 / 13219.12 | 175.07 / 282.38 |
| sweep-0 | 3.87 / 10.07 | 2.68 / 2.98 | 581.10 / 634.68 | 176.86 / 199.86 |
| tensor-0 | 3.32 / 3.45 | 2.25 / 3.81 | 206.55 / 224.72 | 138.18 / 173.47 |
| tower-0 | 4.63 / 4.93 | 2.47 / 2.65 | 210.68 / 213.85 | 150.14 / 171.01 |

## Warm runs in milliseconds

The formal review includes the independent checker. The MCP column measures planning over stdio.

| Request | Native solve | Native check | Formal review | MCP plan |
|---|---:|---:|---:|---:|
| classes-0 | 2.25 / 3.45 | 2.01 / 2.77 | 33.05 / 40.38 | 129.47 / 149.53 |
| completion-0 | 2.82 / 4.19 | 2.39 / 3.64 | 38.23 / 48.66 | 138.22 / 202.53 |
| condition-0 | 2.11 / 3.18 | 1.80 / 2.51 | 215.42 / 234.92 | 139.61 / 201.44 |
| graded-0 | 3.22 / 4.72 | 2.50 / 4.85 | 37.23 / 47.24 | 134.96 / 175.69 |
| hidden-0 | 2.72 / 3.31 | 2.25 / 2.72 | 40.21 / 53.55 | 145.40 / 170.26 |
| lag-0 | 2.37 / 3.48 | 2.02 / 2.76 | 34.38 / 55.95 | 145.25 / 202.17 |
| operad-0 | 2.58 / 4.49 | 1.98 / 2.57 | 35.10 / 47.71 | 143.11 / 243.41 |
| product-0 | 2.84 / 9.56 | 2.25 / 5.00 | 37.96 / 71.88 | 150.10 / 178.13 |
| sum-0 | 3.17 / 8.11 | 2.03 / 4.45 | 43.34 / 65.51 | 155.46 / 234.77 |
| sweep-0 | 2.69 / 4.47 | 2.04 / 3.18 | 36.63 / 77.29 | 153.72 / 197.40 |
| tensor-0 | 2.38 / 3.91 | 2.17 / 4.78 | 37.78 / 52.95 | 134.23 / 176.32 |
| tower-0 | 3.01 / 6.61 | 2.38 / 3.57 | 34.41 / 43.31 | 134.14 / 168.16 |

## Initialization and work

Initialization covers the fresh MCP session. Structural replay is a separate counter. Work units are specific to their provider.

| Request | Initialize ms | Attempts | Construct | Replay | Structural |
|---|---:|---:|---:|---:|---:|
| classes-0 | 162.59 / 167.43 | 3 | 31 | 23 | 43 |
| completion-0 | 202.60 / 247.08 | 5 | 32817 | 32812 | 110 |
| condition-0 | 157.70 / 159.39 | 1 | 11 | 11 | 76 |
| graded-0 | 182.84 / 194.26 | 5 | 338 | 299 | 117 |
| hidden-0 | 155.95 / 180.50 | 5 | 32818 | 32813 | 111 |
| lag-0 | 164.81 / 182.25 | 3 | 11 | 8 | 42 |
| operad-0 | 193.74 / 211.92 | 3 | 137 | 107 | 48 |
| product-0 | 159.83 / 162.38 | 5 | 32817 | 32812 | 109 |
| sum-0 | 161.50 / 163.16 | 5 | 32817 | 32812 | 109 |
| sweep-0 | 166.61 / 191.62 | 3 | 11 | 8 | 44 |
| tensor-0 | 151.44 / 163.09 | 3 | 31 | 23 | 43 |
| tower-0 | 143.99 / 167.70 | 3 | 6767 | 6587 | 96 |

## Memory and transport

Linux peak RSS is the largest reported value across the three processes per family. Parent and child peaks can occur at different times. The packet is the canonical check arguments before JSON-RPC framing. Headroom is relative to the request limit.

| Raw observations | Parent KiB | Child KiB | Proof bytes | Packet bytes | Headroom bytes |
|---|---:|---:|---:|---:|---:|
| [classes-0](results/latency/classes.json) | 17792 | 333624 | 2580 | 3446 | 258698 |
| [completion-0](results/latency/completion.json) | 29824 | 447400 | 6781 | 7764 | 254380 |
| [condition-0](results/latency/condition.json) | 29824 | 444216 | 4855 | 5695 | 256449 |
| [graded-0](results/latency/graded.json) | 26752 | 447352 | 7214 | 8205 | 253939 |
| [hidden-0](results/latency/hidden.json) | 29780 | 444376 | 6811 | 7812 | 254332 |
| [lag-0](results/latency/lag.json) | 17792 | 355016 | 2517 | 3254 | 258890 |
| [operad-0](results/latency/operad.json) | 17792 | 343564 | 2896 | 3690 | 258454 |
| [product-0](results/latency/product.json) | 29952 | 446396 | 6696 | 7654 | 254490 |
| [sum-0](results/latency/sum.json) | 29824 | 454088 | 6679 | 7635 | 254509 |
| [sweep-0](results/latency/sweep.json) | 17792 | 361348 | 2631 | 3373 | 258771 |
| [tensor-0](results/latency/tensor.json) | 17792 | 333532 | 2584 | 3549 | 258595 |
| [tower-0](results/latency/tower.json) | 17792 | 333880 | 5993 | 6801 | 255343 |
