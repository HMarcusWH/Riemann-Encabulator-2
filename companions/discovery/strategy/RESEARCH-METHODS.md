# Check a filter or evaluate an ordered matrix word

Run these commands from the repository root with Python 3.12. Choose fresh paths for evidence and knowledge. Both requests opt into new goal kinds. Existing linear, polynomial and observable requests keep their own routes.

~~~sh
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie-proof.json --write-knowledge tie-memory.json
python3 -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie-proof.json
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --knowledge tie-memory.json
~~~

Expect `verified`, `accepted`, then another `verified` result with a `research_replay` attempt. The optimum is 1. Submit the same evidence against `qa/integration/filter/positive.json` to see an explicit rejection. A search that stops without evidence reports `open` and may exit successfully. Read the status field. Only a fresh `accepted` replay establishes the mathematical conclusion against the supplied input.

## One filter for the whole matrix

A `positiveRealHingeV1` strategy request supplies a rational matrix and one or both allowed signs. Use 1–4,096 rows and 1–24 columns, with `dimension` equal to `columns`. Supply `rowMajor` as canonical reduced rational strings and `signs` as a sorted subset of `["-1","1"]`.

For each sign the objective is the sum of positive parts of the signed matrix product with one coefficient vector. Its zeroth coefficient must be 1. Its polynomial must have nonnegative real part everywhere on the unit circle. The [oracle](../analysis/positive_real.py) accepts a sufficient absolute-sum bound on the nonconstant terms or an exact interval argument in Chebyshev coordinates. An unresolved interval at depth 18 leaves the claim open.

For a lower witness, supply one sparse box per allowed sign. Indices must increase strictly from zero-based row IDs. Omitted weights are zero and explicit weights belong to (0, 1]. Each signed weighted column sum determines a Toeplitz moment. The checker subtracts the proposed cost from the diagonal and computes exact Schur complements, including singular zero rows. The Fejér–Riesz factorization theorem links feasible polynomials to trace-one Gram matrices. This gives a lower bound for each sign. The optimum requires equality with the feasible cost and coverage of all allowed signs.

The direct route tries the constant filter and each signed coordinate adjustment. Structured search adds exact active-row intersections in the absolute-sum ball and rational recovery of fractional box entries on vanishing rows. Each combination loop inspects at most 4,096 bases per invocation. When tied rows require several nonzero dual weights, one free coordinate uses a capacity scan in row order. Several coordinates use an exact phase-I simplex with up to 23 moment equations and 4,096 iterations. A zero residual provides a candidate. Every candidate goes through the independent checker. The work or bit meter can stop any stage earlier. Automatic mode tries the direct dictionary first. Search is incomplete. A failed search leaves the problem open.

The matrix problem for a standalone witness omits the redundant strategy `dimension` field. The independent Python APIs are available from `companions/discovery/analysis`.

~~~python
import positive_real as pr
goal = pr.samples()[0]
problem = goal["problem"]
witness = pr.propose(goal)
print(pr.bounds(problem, witness))
print(pr.verify(problem, witness))
~~~

The analysis CLI uses the wrapper `{"kind":"positive-real-filter","problem":...}`. Its built-in endpoint proposer handles one or two columns. For larger inputs, use strategy discovery, supply evidence, or opt into the [two-sign LP search](../../../docs/RESEARCH_METHODS.md#try-both-signs). For a single two-sign analysis request, use the following commands. Only the first command needs NumPy and SciPy.

~~~sh
python3 -B companions/discovery/analysis/analysis_cli.py prove --filter-lp request.json answer.json
python3 -B -S companions/discovery/analysis/analysis_cli.py verify request.json answer.json --export-filter proof.json
~~~

Read the reported attempts in the first output. Failed discovery supplies no evidence. Keep your expected goal independently of the portable proof. The 1 MiB packet limit still applies. The local bounds API accepts incomplete lower coverage and reports the trivial lower bound zero for a missing sign. The optimum API rejects incomplete coverage. The portable problem digest hashes sorted two-space JSON with a final LF. Strategy and analytical envelopes use compact JSON and their own identities.

For a nonflat candidate, the optional search also tries rational contacts. To allow certified intervals after exact recovery fails, add `--filter-bounds` to **both** analysis commands. Verification checks the full boundary subdivision and all allowed signs before export. An interval keeps its own claim type even if its endpoints coincide. The portable [replay guide](../../../docs/RESEARCH_METHODS.md#replay-intervals-independently) describes the separate consumer policies.

### Tighten a strict filter interval

The [optional refinement](../analysis/positive_real_refinement.py) works from a checked interval and the original problem. Run a single arithmetic example or regenerate the paired control and refined packets from the repository root with NumPy and SciPy installed.

~~~sh
python3 -B qa/integration/filter/discover.py result.json --height 64 --ratio 33/32 --bounds --refine
python3 -B verification/research/filter_panels.py --out-dir control > control.json
python3 -B verification/research/filter_panels.py --refine --out-dir refined > refined.json
python3 -B -S verification/check_proof_v1.py refined/33-32-64/proof.json refined/33-32-64/goal.json --allow-bounds
~~~

For arbitrary matrices, call `tighten(problem, report)` from `analysis.positive_real_refinement` on a `bounded` report from `analysis.positive_real_lp.recover(matrix, allow_bounds=True)`. The original matrix, ordered rows and allowed signs must match. A strict improvement adds `previousLower` and `previousUpper` to the final attempt. An unsupported active set, singular solve or failed certificate leaves the checked interval intact.

Partial box weights identify tied hinges. A nonnegative polynomial vanishing at an interior contact also has zero derivative there. Six numerical Newton steps use these equations and the moment identities to propose better contact locations. Nearby interior mesh points may represent the same minimum. The proposer splits its mass between two rational neighbours and solves the moments exactly. It reconstructs a separate polynomial with a small positive margin. The original rational checker validates every sign, the exact hinge sum and the Bernstein subdivision before a nested interval can replace its predecessor.

The [paired panel](../../../verification/research/filter_panels.py) replays both intervals and requires a relative gap below `1e-13` on the refined arm. On the [63 arithmetic matrices](../../../verification/measurements/2026-12-27-followup/filter.json) the original 39 optimum packets and one equal-endpoint packet stayed byte-identical. Both endpoints improved on all 23 strict intervals. Their largest relative gap fell from about `9.97e-8` to `1.09e-15`. These 23 optima remain open. Node and native replay agreed on all packets, with total work across 63 cases rising from 2,333,581 to 2,364,067 units. The [consumer checks](../../../verification/measurements/2026-12-27-followup/filter-consumers.json) matched all 63 refined packets across native Rust, WASI and the installed SDK.

### Can the 23 intervals close in the portable format?

No rational number allowed by the [256-digit input limit](../../proof-runtime/domains/positive-real.md#evidence-and-bounds) equals any of those 23 minima. The [denominator audit](../../../verification/research/filter_resolution.py) establishes this for the original matrices using [tighter auxiliary enclosures](../../../verification/measurements/2026-12-27-followup/separation.json). The exact values may be irrational or rational with larger denominators. The diagnostic has a separate format and grants no portable theorem.

Run these commands after generating `refined` above. Proposal uses NumPy and high-precision decimals. Replay uses only the standard library. It authenticates the matrix inventory, rechecks all original packets and evaluates the supplied dyadic data with exact fractions.

~~~sh
python3 -B verification/research/filter_resolution.py refined --out resolution.json
python3 -B -S verification/research/filter_resolution.py refined --verify resolution.json
~~~

For the winning sign, subtract nonnegative contact masses times their Chebyshev rows from the signed box moments to get a residual $r$. Every feasible polynomial $P(\cos\theta)$ has mean one and nonnegative values. Its nonconstant coefficients satisfy $|a_j|=|2\operatorname{mean}(P\cos(j\theta))|\le 2$. The box therefore gives a lower bound $r_0-2\sum_{j>0}|r_j|$. Take the minimum with the checked lower bound for the other sign.

For the upper bound, divide a proposed polynomial by a product of nonnegative endpoint and square factors. Exact Bernstein subdivision checks the quotient is nonnegative. Adding the sum of absolute power coefficients of the remainder makes the whole polynomial nonnegative. Renormalize to mean one and recompute the original hinge sum.

The resulting closed interval lies strictly between fractions $a/b<c/d$ with $bc-ad=1$ and $b+d\ge 10^{256}$. Any rational $p/q$ between them has $q=d(bp-aq)+b(cq-dp)\ge b+d$. This exact integer test rules out equality under the current limit. A small numerical gap alone cannot do so.

## Weighted ordered words

A column vector is multiplied from the left by the selected operators in slot order. Save the goal below as `words.json`. From the repository root, run the strategy programs with a fresh evidence path.

~~~sh
python -B companions/discovery/strategy_cli.py words.json --policy research --write-evidence words.proof.json
python -B companions/discovery/strategy_check.py words.json words.proof.json
~~~

~~~json
{
  "kind": "orderedWordSumV1",
  "dimension": 2,
  "operators": [[["1","1"],["0","1"]],[["2","1"],["0","2"]]],
  "initial": ["0","1"],
  "masks": [[0,1],[0,1],[0,1],[0,1],[0,1],[0,1],[0,1],[0,1]]
}
~~~

The result is `["34992","6561"]`. Ordered enumeration and count grouping allow up to eight square rational operators and eight nonempty slot masks. Each mask contains strictly increasing letter indices, and at most 65,536 ordered words may be selected. An optional `weights` array supplies one rational string per word in lexicographic slot order. Default weights are one.

Direct evaluation visits every word. Grouping by multiplicities requires identical slot masks, pairwise commuting active letters and equal weights for all words of each multiplicity. The example uses nine classes instead of evaluating 256 words separately. The independent checker uses a prefix recurrence to count classes. Use `--mode structured` to require grouping, `--mode direct` to require the ordered calculation, or the default `--mode auto` to retain the ordered fallback. For these existing inputs, automatic mode keeps the original routing.

### Separable weights and ordered composition

For unit weights, select `--mode compose` to use `slot_sum_words` explicitly. Automatic mode selects it for larger separable inputs and for `slotWeights`. This route accepts up to ten masks, eight operators, dimension 24 and 1,048,576 combinations. Each row of `slotWeights` supplies one canonical rational string per entry of the corresponding mask. A word's weight is the product of those entries. Omit every weight field for unit weights. A flat `weights` array cannot be mixed with `slotWeights` or used as a separability certificate. Its existing bounds and routes remain in effect.

Given the previous sum $x$, a slot with mask $M$ updates it to $\sum_{i\in M} w_i A_i x$. This uses distributivity and preserves the slot order even for noncommuting matrices. The checker recomputes every prefix from the original input. A wrong intermediate vector fails even when a later zero operator would hide it. For the [million-word case](../../../qa/integration/strategies/million.json) the aggregate cost is 1,075 work units. One unit less leaves the result open. See the [replay commands](../../../docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) and [general identity](slot-sum-lean/README.md).

### Weight choices that depend on earlier letters

A weighted goal chooses at most one representation among `weights`, `slotWeights`, `weightTrain` and `weightStream`. The last two have dedicated routes in automatic, structured and compose modes. They retain the ten-slot, eight-letter, dimension-24 and 1,048,576-word limits. The following commands build two million-word examples in a new directory. Pass `--slots 4` to the generator for a smaller trial.

~~~sh
python3 -B companions/discovery/strategy/examples/weighted_words.py word-demo
python3 -B companions/discovery/strategy_cli.py word-demo/train.json --write-evidence word-demo/train.proof
python3 -B companions/discovery/strategy_check.py word-demo/train.json word-demo/train.proof
python3 -B companions/discovery/strategy_cli.py word-demo/stream.json --weights-file word-demo/weights.txt --max-work 10000000 --write-evidence word-demo/stream.proof
python3 -B companions/discovery/strategy_check.py word-demo/stream.json word-demo/stream.proof --weights-file word-demo/weights.txt --max-work 10000000
~~~

**Finite states.** `weightTrain[t][i][a][b]` is a rational transition from state $a$ to state $b$ for position $i$ in the slot's mask. The source width starts at one, each layer ends at the width of the next, hidden widths range from one through eight and the final width is one. A word's scalar is the single entry in the ordered product of its transition matrices. Width one throughout recovers independent slot weights.

The `state_sum_words` route applies each operator to each predecessor vector, then distributes to destinations by transition weight. The checker mixes the predecessor vectors before applying each operator. It checks every matrix in `statePrefixes` and the final `value`. The example tracks the last letter to forbid equal adjacent choices. At ten slots it retains 78,732 words and yields `["1080874","731879"]`.

**Arbitrary dense weights.** Supply `weightStream` with the exact fields `encoding` set to `rational-lines-v1`, `order` set to `lexicographic`, `count` equal to the full product of mask sizes, `bytes` equal to the file size and `sha256` equal to the lowercase SHA-256 digest of the entire file. Store one reduced rational per ASCII line, including a final LF. Use at most 256 digits per numerator and denominator. CRLF, missing records, extra bytes and files larger than 64 MiB fail. The final slot varies fastest. Only the caller supplies the path, via `--weights-file` or the keyword `weights_file` in `solve` and `admit`. Every replay, including retained evidence, reads and hashes the values again.

The `stream_sum_words` route splits each word into prefix $p$ and suffix $s$. It sums the prefix vectors $x_p$ into $z_s=\sum_p w_{p,s} x_p$ and returns $\sum_s A_s z_s$. It minimizes the combined counts of prefixes and suffixes subject to a suffix table of at most 32,768 rational coordinates. Ties prefer fewer suffixes and then the first eligible split. The checker independently enumerates prefix vectors and collapses the suffix table by common tails, one slot at a time. It checks both `split` and `value`. At ten slots the example splits after five choices and yields `["117973","33861"]`. These algorithms and their [Lean identities](slot-sum-lean/README.md) preserve operator order.

The stream always costs at least one read per weight. The dense route alone permits an explicit `--max-work` up to 100,000,000 units. The usual 2,000,000 search and 10,000,000 standalone replay defaults still apply. The aggregate cap, when requested, covers both passes. Use `research_budget.StreamBudget` for a larger standalone Python meter. A budget shortfall leaves the goal open. The signed integer example and the fractional controls exercise the same bound checks.

## Budgets, reuse and comparison

Search keeps its existing `--max-work` allowance and per-rational `--max-bits` bound. An additional `--max-total-work` ceiling covers search, auxiliary and cumulative logical verification work. Standalone replay includes shape checks, already charged in the original search. The aggregate excludes that duplicate charge. Report fresh admission separately. Declined attempts consume work. A cache hit can reduce physical verification work while retaining its logical cost.

Automatic search reserves an attempt and a bounded construction allowance for an available conventional route. A small allowance may still leave both routes open. Reusable research records require the identical source goal, checker convention, method, policy, evidence digest and assumption list. Even a matching record must pass fresh admission. Existing quotient records remain supported.

~~~sh
python3 -B verification/compare_research_routes.py --protected
python3 -B verification/compare_research_routes.py --output paired-samples.json
~~~

The first command verifies the 24-case panel at 600 search units against the protected case IDs and exact results. The second runs that check plus six fixed direct-versus-automatic comparisons with equal limits. One warm-up per mode precedes 16 alternating pairs. Each sample has an isolated process. The output retains the original inputs, raw attempts, search and verification metrics, independent recheck times, setup and seed times, process elapsed time and peak resident memory when the host exposes it. Cached cases include the cost of constructing the retained record. Only trials in which both modes verify the same answer receive a comparable flag. No benchmark changes a default policy.
