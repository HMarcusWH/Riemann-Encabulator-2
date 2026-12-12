# Ordered products with repeated subwords

The E14 experiment compares midpoint cuts with repeated adjacent pairs in a noncommuting word. It can reuse a matrix product even when the repeated symbols cross a midpoint. This is an optional study of the existing [private product graph](study_products.py). The original observable verifier still checks the final certificate against the original goal.

## Run

From the repository root, use a fresh filename for each trial. The first command runs the original eight midpoint cases. The second runs the new comparisons.

```sh
python3 -B companions/discovery/study_products.py --out target/products.json
python3 -B companions/discovery/study_products.py --motifs --out target/motifs.json
```

The new report covers dimensions four and six, three 128-symbol words, and one or four evaluations of each word. The shifted word has a one-symbol prefix, 25 copies of a five-symbol pattern and a two-symbol tail. The other words are a deterministic sample from the [public generator](campaign_cases.py) and a regular alternating sequence. The two operators in the study need not commute.

Each comparison measures both graph shapes and direct row multiplication, regardless of the recommended route. A graph is built once, then fully replayed for every use. Each use in the direct control multiplies the row from the beginning. All returned rows must agree. The original observation proof is checked separately outside the timed kernels. Wall times are medians of five measurements after one warm-up, with the direct and graph order alternating.

## How a cut is proposed

1. Start with one token for each operator position.
2. Count the disjoint occurrences of each ordered pair of neighboring tokens from left to right. Merge every counted occurrence of the most frequent pair. Break ties by first occurrence and stop when no pair occurs twice.
3. Split the remaining token sequence at token midpoints. Count distinct composite subwords as the builder would, sharing an earlier node only for the same ordered symbols.
4. Keep the original midpoint cuts on ties or when the proposal uses more products. Otherwise build the smaller graph. The proposal changes parenthesization only. Every predecessor product and every ordered interval still has to replay.

The usual input bound of 128 symbols limits this search. Each successful pass removes at least two tokens. Planning manipulates indices and tuples, and its time is charged to graph construction. The operation meter counts rational operations. A graph is limited to 64 nodes and 128 KiB. Each individual construction or replay has a 100,000-operation and 4,096-bit limit.

## When reuse pays

For dimension $n$, word length $L$, $k$ distinct composite products and $u$ uses, the direct cost is $2n^2 L u$. The conservative graph cost is

$$
2n^3 k + u(2n^3 k + 2n^2).
$$

The builder skips zero terms, so its work can fall below the first term. Replay charges every product and a final row action. The recommendation in `plan.prefer` favors direct action on ties, insufficient node or work capacity, or a more expensive graph estimate. Byte and coefficient limits are enforced during execution. This estimate concerns only the row calculation. Certificate admission still runs independently.

| Shifted word | Uses | Direct operations | Midpoint construction and replay | Proposed construction and replay | Preferred by operations |
|---|---:|---:|---:|---:|---|
| Dimension 4 | 1 | 4,096 | 7,200 | 2,848 | Repeated pairs |
| Dimension 4 | 4 | 16,384 | 18,048 | 7,168 | Repeated pairs |
| Dimension 6 | 1 | 9,216 | 24,264 | 9,576 | Direct |
| Dimension 6 | 4 | 36,864 | 60,768 | 24,048 | Repeated pairs |

The shifted graph falls from 28 composite products to 11. For dimension six, the graph shrinks from 39,865 to 28,629 bytes. Direct action wins the estimated comparison on both generated words, even at four uses. The alternating sequence ties at seven graph products and keeps its midpoint cuts. Fewer charged operations can still take more wall time. These numbers concern the stated synthetic cases and do not estimate general throughput.

[Regression tests](test_study_products.py) exercise every binary word of lengths one through six, overlapping runs, exact work limits and swapped predecessors. With noncommuting matrices a swap fails the product check. Even if the operators are equal the swap must preserve the symbolic order of each interval.
