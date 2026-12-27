# Recurrence discovery, transfer and analytic checks over MCP

Start with the [MCP installer and client guide](README.md). Use the `laws` or `full` server profile. The `native_*` tools on this page use the native backend. `historical_capability` uses the research backend. Each has a runnable example at `encabulator://examples/{name}`. Send the JSON blocks below as the named tool's arguments. Read the mathematical status in the structured result, even when the MCP call succeeds.

## Prove a law on one orbit or on every starting state

For a square transition matrix $A$, output row $c$ and initial column $x$, the observation is $y_k=cA^kx$. The native tools use **monic taps**. Tap $i$ multiplies $y_{k+i}$ and the sum must be zero. All taps, observations and model entries are canonical decimal strings. Counts, orders and power indices are JSON integers.

1. Call `native_conjecture` to fit a finite prefix.

   ```json
   {"terms":["2","5","13","35","97","275"],"bounded_order":1}
   ```

   The result is `proposed`, with route `fallback` and taps `["6","-5","1"]`. No first-order law sufficed. These taps give $y_{k+2}=5y_{k+1}-6y_k$. The rational tools `fit_recurrence` and `check_recurrence` express the same law as `coefficients=["-6","5"]`. Call `convert_convention` with `{"convention":"monic_taps","values":["6","-5","1"]}` to obtain these oldest-first coefficients.

2. Call `native_orbit` to check the proposal for every nonnegative shift. Add `"detail": true` to see validity and minimality as separate verdicts, each `holds`, `fails`, `open` or `not_run`. Without it the Boolean `minimal` field is unchanged, and an undecided minimum is still an `ARITHMETIC_CAPACITY_EXCEEDED` refusal, never `false`. With it, an overflow in the minimality check keeps `status: "verified"` and omits `minimal`.

   ```json
   {
     "model":{"matrix":[["2","0"],["0","3"]],"output":["1","1"],"initial":["1","1"]},
     "taps":["6","-5","1"]
   }
   ```

   Expect `verified`, `minimal=true` and scope `given_initial_state`. The checker evaluates the polynomial on the state and checks enough residuals for Cayley–Hamilton to cover every shift. A separate Hankel rank check establishes minimality. Change only `initial` to `["1","0"]` and the same law remains valid with `minimal=false`. The shorter `["-2","1"]` now suffices.

3. Call `native_observable` to find the shortest law covering **all** initial states.

   ```json
   {
     "matrix":[["2","0"],["0","3"]],"output":["1","1"],
     "initial":["1","0"],"count":6,"include_basis":true
   }
   ```

   Expect order 2, taps `["6","-5","1"]`, basis `[["1","1"],["2","3"]]` and terms `["1","2","4","8","16","32"]`. This tool checks the projection and compares the requested terms with direct evolution. The supplied start only selects the displayed trajectory. Add `"taps":["-2","1"]` to replay the shorter law and see `rejected` for the universal claim. You can omit both `initial` and `count` when you only need the law.

## Save, reload and transfer a result

Call `native_law_bank` with a map of models and a map of taps keyed by the same source IDs.

```json
{
  "models":{"double":{"matrix":[["2"]],"output":["1"],"initial":["1"]}},
  "laws":{"double":["-2","1"]}
}
```

A successful call returns a deterministic lowercase hex `snapshot` of the [accumulation memory](../accumulation/README.md), sorted source IDs and verified laws. Keep the models and snapshot on your side. The server persists nothing. To reload, send the same `models` with `snapshot` in place of `laws`. Each law must still pass validity and minimality on the supplied model. Supplying all three fields also requires the snapshot to match the verified laws byte for byte. The format stores IDs and taps. It does not authenticate the models, their provenance or their freshness.

To screen saved taps use `native_conjecture` with `{"terms":["1","2","4","8"],"saved":[["-2","1"]]}`. Expect route `stored` and zero-based `stored_index=0`. After a miss, the search continues up to `bounded_order`, then through `max_order`. Equal bounds disable fallback. Without saved laws or a bound, the default search uses a Hankel fit. A separate mode accepts `powers` in increasing order and refits coefficients at those powers. Every successful fit remains a proposal until checked on a model.

For a new target, try the filter directly with `native_filter`.

```json
{"taps":["-2","1"],"terms":["2","5","13","35"],"factor":["-3","1"]}
```

The residual is `["1","3","9"]`. The product with the supplied factor is `["6","-5","1"]`. To discover that factor and verify the resulting law in one call, use `native_transfer`.

```json
{
  "taps":["-2","1"],
  "target":{"matrix":[["2","0"],["0","3"]],"output":["1","1"],"initial":["1","1"]},
  "method":"filter","count":6,"max_order":1
}
```

This generates fresh target observations and searches the residual through order 1. Expect factor `["-3","1"]`, `verified` and `minimal=true`. With `method="support"`, the tool instead takes the source's nonzero powers and fits new coefficients to the target. In both modes it independently checks the candidate on the target orbit. A short prefix can yield `open` or produce a candidate that gets `rejected`.

To compare against direct fitting, use [`native_plan_recurrence`](PLANNER.md) with the same target and a checked source model. The planner reserves work for direct fitting and tests minimality on the target. Save `handoff` to reuse the method. Send the verified `node` to [`case_replay`](../discovery/CASES.md#replay-through-mcp) to check the conclusion. An `open` answer has no certified node.

## Reproduce the archived transfer

Call `native_recurrence_study` for one [published generation](../../research/accumulation/bank/README.md). Use `{"generation":"07"}` for eight systems or `{"generation":"final"}` for all 50 held-out systems. The ten development generations are named `01` through `10`. Omitting `generation` selects `final`. Add a `source` to select one model and keep responses short.

The tool checks the file digest, regenerates all 32 archived terms per source with the original Python admission checker and tests each reference law in Rust for all shifts and minimality. It increases the constant coefficient by one and counts rejections. Expect `count=50` and `alterations_rejected=50` on the full final generation. To replay a study, return its `snapshot` together with the same generation and source selection. This is a replay of disclosed models and references. A blind discovery experiment would have to withhold those data from its solver.

Give a connected client this request to replay a real two-step transfer.

> Call native_recurrence_study three times with the generation and source pairs below. For each response read the indicated ID in the models and laws maps. Call native_transfer with the first source's taps, the second source's model as target, count 32, method filter and max_order 2. Transfer the resulting taps to the third model with method support and count 32. Compare the returned laws with their archived references. Report the first factor, the second support and both minimality checks.

| Step | Generation | Source |
| --- | --- | --- |
| Starting law | `07` | `9816f2782ce5ba026f3d4dcc` |
| Filter target | `08` | `9cdeeeb393ddcdd0a48b70b8` |
| Support target | `final` | `4439d495135cd7110e23d0fb` |

Expect factor `["-1","0","1"]`, powers `[0,2,4,6,8,10,12,14]` and two verified minimal laws. Both have order 14 and different coefficients. See the [mathematical companions guide](../../docs/MATHEMATICAL_COMPANIONS.md) for the corresponding Rust workflow.

## Rational recurrences

`fit_recurrence` takes 2–128 reduced rational strings in `terms`. It uses
Berlekamp–Massey over the rationals, stopping if the minimum possible order
passes 32 or half the sample count. A separate exact residual check covers
every available window. A successful fit remains a sample proposal. The
archived prefixes, including those outside the native integer range, can
be replayed directly through this tool.

Use `discover_recurrence` for a square rational matrix and output row
of dimension 1–24. The search stops at the first linear dependence.
Omit `initial` to cover all initial states or supply a column for one orbit.
`check_recurrence` verifies the same scope using an independently supplied law.
Both tools express coefficients oldest first, with no trailing monic tap.
For a verified orbit, pass the returned `seed` and `coefficients` to
`forecast_recurrence` with `steps` from 1 through 128. If a checked law
needs a seed with more than 2,048 decimal digits in a numerator or denominator,
`seed_omitted` explains why that forecast input is unavailable. The validity
and minimality checks still apply.

## Replay a frozen search policy

The preceding transfer chooses a method explicitly. To check whether a [historical policy](../../research/accumulation/PROTOCOL.md) actually selected that method, call `historical_capability`.

```json
{"generation":8,"arm":"C","held_out":"4439d495135cd7110e23d0fb"}
```

Expect `status="verified"` and `prediction.via="62d884a295c642a1"`. Change the numeric generation to 7 to reproduce the earlier `miss`. For a held-out ID, the runner compares both prediction and verdict to the frozen records. An archive mismatch fails the call. The generation number here names the policy after 0–10 development batches. The selected model always comes from the final bank.

| Arm | Search policy | Result on this ID at generation 8 |
| --- | --- | --- |
| A | Fixed native schedule | Miss |
| B | Static solver plus saved laws | Miss |
| C | Saved laws, learned filters and supports | Verified |
| D | Conventional symbolic search and rational Berlekamp–Massey | Verified |

For your own experiment, replace `held_out` with exactly 32 decimal strings in `terms` or with a `model` in the same format as `native_orbit`, dimension 1–16. Terms alone yield at most a proposal. A supplied model triggers a fresh check for validity and minimality. For example, generation 8 arm C proposes an order-four law for successive powers of two. The one-state doubling model rejects it as nonminimal. Try `screened_recurrence` for the separate search that skips nonminimal matches.

A native work or width stop returns `open` with details in `prediction.error`.
A completed search with no candidate returns `miss`. Neither outcome rules
out a mathematical law.

## Batch exact analytic decisions

Call `native_analytic_batch` with 1–128 rows. Each row uses [analytic-core argument order and assumptions](../analytic-core/README.md). Use canonical integers or reduced fractions with positive denominator greater than one.

```json
{
  "queries":[
    {"operation":"trace-rank","values":["3","9","84","1","9"]},
    {"operation":"psd-budget","values":["5","3","2"]},
    {"operation":"signed-comb","values":["8","17"]},
    {"operation":"hidden-rank","values":["4","1","3","12","83"]}
  ]
}
```

| Operation | Values in order | Meaning for this example |
| --- | --- | --- |
| `trace-rank` | Two traces, squared Frobenius norm, positive-index cap, weight | Conditional lower bound 3 under the supplied moment assumptions |
| `psd-budget` | Shift, complement norm bound, core lower bound | Conditional sufficient criterion holds. A failed criterion is inconclusive. |
| `signed-comb` | Inverse spacing, gap | Gap 17 is infeasible in this finite profile. |
| `hidden-rank` | Dimension, positive-index cap, trace budget, target trace, energy budget | Infeasible under these aggregate constraints. Changing 83 to 84 gives minimum rank 3. |

The ordered `results` array keeps `invalid-input` and `arithmetic-limit` separate from mathematical outcomes. A scalar refusal leaves later rows independent. Malformed tool arguments can fail schema validation before the batch runs.

## Limits

- Native recurrence arithmetic uses checked signed 128-bit integers. The [planner](PLANNER.md#selection-and-cost) can retry a limited direct fit with wider rational arithmetic. Even a small result can require wider intermediates. Ten archived prefixes contain observations beyond this range. Their IDs appear in `wide_sources`. Their original terms remain available as strings in `terms` for tools such as `fit_recurrence`.
- `native_observable` accepts dimension 1–128. Other model checks accept 1–64. Use square matrices and matching vectors. The maximum prefix length is 4,096. Model-specific laws and filters have maximum order 64, including a product after convolution. The all-zero sequence permits the degree-zero law `["1"]` for conjectures and model checks. Filters and bank entries require positive order.
- Use up to 1,024 saved laws or bank entries. Source IDs use 1–128 ASCII letters, digits or `._-/` and act as opaque keys. Split large banks so the models and snapshot fit a 256 KiB request. The worker caps a result at 512 KiB. Arithmetic or resource errors leave the mathematical question undecided.
