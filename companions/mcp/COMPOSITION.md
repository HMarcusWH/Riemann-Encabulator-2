# Composing and rechecking certificates

Start with the [installation guide](README.md). Read `encabulator://examples/<tool>` in
your MCP client for runnable arguments. Keep the original problem when you save a
proof. A successful replay establishes only the returned claim, including all
unresolved assumptions. An open search or failed check leaves the question undecided.

## Combine analytical goals

Pass this argument object to `compose_analysis` to join two adjacent energy
windows and bound a moment over the combined interval.

```json
{
  "graph": {
    "format": "encabulator/analysis-graph/1",
    "nodes": [
      {"id":"left","goal":{"kind":"literal-ramp-energy","lower":4,"upper":6}},
      {"id":"right","goal":{"kind":"literal-ramp-energy","lower":6,"upper":8}},
      {"id":"join","rule":"join-literal-energy","parents":["left","right"],"parameters":{}},
      {"id":"moment","rule":"energy-to-literal-moment","parents":["join"],
       "parameters":{"interval":["4","8"],"strict_upper":"10"}}
    ],
    "target": "moment"
  }
}
```

Pass your graph and the returned `evidence` to `check_analysis_graph`. Set
`scope` to true for the checked dependency list, unresolved premises, source
hashes and checker fingerprints. Graphs allow 64 nodes and depth 16. Every
parent precedes its child and every node contributes to the target.

The [graph reference](../discovery/analysis/GRAPH.md) lists all eight rules.
For a canonical Weil bracket, `refine_steps` from 1 through 128 produces a
changed graph. Inspect its new endpoints and use that graph for replay.
In `check_analysis_graph`, a positive rational `slack` requests an additional
proof-v1 certificate for a rational positive definite matrix. That child covers
only the shifted matrix. Source generation and the upper witness remain in
the graph. The sign-corner method has no single exportable matrix.

`analysis_graph_batch` accepts a `graphs` list of 1 through 32 items. It shares
source calculations during a call. Replay by supplying the same list with
the returned `proofs` in order. Check each entry of `results` separately.

## Check filter optima and bounds

`positive_real_filter` takes a single analytical `goal` of kind
`positive-real-filter`. Use the example for the exact endpoint search or pass
a previously obtained analytical `evidence` object to skip search. The nested
hinge problem has rows, columns, rowMajor and signs, with no dimension field.
The returned `portable` object is ready for `verify_proof`. Compare its
goal with your independently retained claim.

For wider matrices with both signs, set `filter_lp` to true. This proposer
uses NumPy and SciPy for multiple columns. Exact rational replay checks all
claims. Opt into intervals with `allow_bounds` during LP search or replay.
An interval remains a `positiveRealFilterBoundsV1` claim even for equal endpoints.

## Reuse a rational quotient

Run `discover_quotient` with these arguments.

```json
{
  "problem": {
    "kind":"observable","dimension":2,"operators":[[["2","0"],["0","3"]]],
    "rows":[["1","0"]],"rhs":["3"],"target":["1","0"],"word":[0,0]
  },
  "route":"quotient"
}
```

The forced value is `"12"` in `evidence.certificate.value`. Pass the original
`problem`, `evidence` and optional `route_evidence` to `check_quotient`.
The original-coordinate proof and reduced operator action undergo separate
checks. For another word, pass the old `route_evidence` as `reuse` to
`discover_quotient`. Changing the word to `[0,0,0]` gives `"24"`. Reuse requires
the same dimension, operators and target. The `direct` route skips reduction.
The default `auto` route uses the word length to choose.

To compute a quotient alone use `kind: "quotient"`, dimension, operators
and a matrix of output rows named `outputs`. Use reduced rational strings,
up to 24 coordinates, six operators and 128 zero-based word indices.
Observable outcomes also include `ambiguous` and `inconsistent`.
Pivot, free-column, integer-dot and prepared-column options affect computation.
Verification always starts from the original problem.

### Operator order

The two input formats use different conventions. This matters when operators
do not commute. With column state $x$ and output row $h$, use the following
inputs to apply $A_0$ first and $A_1$ second.

| Problem kind | Input | Computation |
| --- | --- | --- |
| `observable` | `"word":[1,0]` | Written product $h A_1 A_0 x$ |
| `orderedWordSumV1` | `"masks":[[0],[1]]` | Chronological slots produce $A_1 A_0 x$ |

For example, the observable word `[0,1]` means $h A_0 A_1 x$.
Both `discover_quotient` and `search_strategy` follow this convention.
The [JavaScript word operations](DOMAINS.md) use the chronological masks.
Call `convert_convention` with `{"convention":"observable_word","values":[0,1]}`
to obtain `chronological_slots` with values `[[1],[0]]`. Pass the returned
`convention` and `values` back to reverse the conversion. A slot with several
alternatives represents a sum and cannot be converted to one word.

## Search and replay a strategy

`search_strategy` offers the [strategy engine](../discovery/strategy/GUIDE.md)
with all six modes and ten scheduling policies. Start in `auto` mode.
The default policy is `research` for word sums and filter goals and `qualified`
otherwise. Use `attempts` to inspect rejected routes and `metrics` for work.
If a result includes `knowledge`, supply it in another auto search. Research
records bind the problem and policy. Observable quotient policies can reuse
a reduction for another word. A polynomial quotient can guide a tangent
calculation. Rejected reuse can fall back to another checked route.

For dense word sums, try the following `search_strategy` call.

```json
{
  "problem": {
    "kind":"orderedWordSumV1","dimension":1,"operators":[[["2"]],[["3"]]],
    "initial":["1"],"masks":[[0,1],[0,1]]
  },
  "weight_runs":[[1,"1"],[1,"2"],[1,"-1"],[1,"0"]]
}
```

The sum is `["10"]`. Each pair gives a positive repeat count and a reduced
rational weight in lexicographic word order. For four equal weights use
`[[4,"1"]]`. Supply the original arguments and `evidence` to `replay_strategy`.
The server generates, hashes and removes the canonical stream for each call.
Omit all weight fields in the problem when using runs. No client file path
or stream descriptor is accepted. Inline weights, slot weights and weight
trains remain available without runs.

Dense inputs allow up to 1,048,576 entries, 4 MiB expanded and 100 million
work units per phase. Other strategies allow 10 million per phase.
The aggregate search cap defaults to `max_work`. Set `max_total_work` to
adjust it up to three times the applicable phase ceiling. The server request,
result and time limits still apply. Keep large calculations in smaller
independently replayable calls where possible.
