# Exact JavaScript domains over MCP

The [full installation](README.md) includes Node.js. The Python server alone
can browse the catalogue. Calling a domain needs Node.js 22 or later on the
server PATH.

1. Call `domain_catalog` with `{}` to list all domains and operations.
2. Select a domain with, for example, `{"domain":"algebra"}`. The response
   includes an `example` argument object for `domain_call`.
3. Send that example unchanged to `domain_call`. Read `result`, then vary
   the input or pass a returned witness to its verifier.

The catalogue has 149 callable entries across 37 modules. Two integral
functions appear under both `source` and `source-analytic`. The catalogue
lists positional arguments in order. A trailing `?` marks an optional
argument. Leave unused trailing arguments out of `args`.

## Isolate roots and verify one

Send this to `domain_call`. Polynomial coefficients run from constant to
highest power. The example isolates both real roots of $x^2-2$.

```json
{"domain":"algebra","operation":"isolateRealRoots","args":[["-2","0","1"]]}
```

Check the returned positive root with another `domain_call`.

```json
{
  "domain":"algebra",
  "operation":"verifyRealRoot",
  "args":[{"coefficients":["-2","0","1"],"lower":"0","upper":"4"}]
}
```

This returns `result: true`. The verifier checks a unique distinct root
inside the given open interval. Keep the original polynomial when checking
a supplied root record.

## Construct and replay a certificate

Use this call to find a shortest path with a rational edge cost.

```json
{
  "domain":"shortest-paths",
  "operation":"constructShortestPath",
  "args":[{"vertices":2,"edges":[{"from":0,"to":1,"weight":"2/3"}]},0,1]
}
```

For `verifyShortestPath`, keep the first three arguments and append the
returned `result` object as argument four. The checker returns true for
the constructed witness. Changing its cost to `"1"` returns false.
A completed RPC reports what the operation returned. In particular,
false indicates a failed predicate and an open search proves nothing.
Preserve any `conditional` status and its assumptions. An `evaluateBounds`
result gives lower and upper bounds, including when both endpoints coincide.

## Find a domain

| Task | Domain names |
| --- | --- |
| Polynomial arithmetic, root isolation, ideals and expressions | `algebra`, `expressions`, `factor`, `ideal` |
| Eigenvalues, quadratic forms, sparse maps, tensors and homology | `eigenvalues`, `covariance`, `operators`, `tensors`, `lyapunov`, `homology` |
| Optimization and certificate checks | `linear-program`, `quadratic-program`, `inequality-lift`, `certificates` |
| Probability, Markov processes, geometry, matching and weighted graphs | `finite`, `graph-construction`, `weighted-graphs`, `maximum-flow`, `shortest-paths`, `spanning-trees` |
| Pinned integrals and typed proof goals | `pinned-source`, `source`, `source-analytic`, `typed-target` |
| Signed sums, filters and ordered words | `signed-correlation`, `signed-prefix`, `positive-real`, `filter-bernstein`, `word-compression`, `word-stream` |
| Finite research models | `displacement`, `height-ledger`, `joint-rounding`, `ordered-transform`, `restricted-pairs`, `shared-labels`, `sunflower` |

See the [mathematical domain reference](../proof-runtime/domains/README.md)
and [research methods](../proof-runtime/domains/research.md) for individual
input records and mathematical scope.

## Data conventions

- Pass reduced rational strings such as `"-1/3"`, `"0"` and `"27"`.
  JSON numbers must be safe integers with absolute value below $2^{53}$.
  Exact integer and rational results from internal BigInt arithmetic travel
  as decimal or fractional strings. Polynomial helpers take rational arrays.
- Pinned sources take canonical UTF-8 JSON text in `sourceText` and a separately
  retained identity and SHA-256 digest. The digest covers the exact text.
  `inspectGoal` and `prepareTypedGoal` accept literal canonical goal text.
  The latter can take canonical proof text as argument two for admission.
- For streamed words, supply [weight runs](COMPOSITION.md) alongside `args`.
  Omit `weightStream` and `weightsFile`. The server binds a temporary canonical
  stream to the problem. `word-stream.readStream` takes `args: []` and
  `weight_runs` and reports the verified digest, byte count and work.
  For `word-compression.verifyWordSum` on a stream, use the original problem,
  the witness fields `split` and `value`, and the same runs.
- To inspect a stream split, call `word-stream.streamLayout` with the
  `readStream` result minus `work`, the total count, the ordered masks and the
  vector dimension (1–24). Supply 1–10 nonempty masks of strictly increasing
  letter IDs from 0 through 7. Their lengths must multiply to the count.
  This computes the layout from the descriptor. Only a stream read checks
  the bytes against the digest.
- `gramTiles` collects a bounded list. `graphWork` applies a list of nonnegative
  charges to a budget. `filterArithmetic` returns the limits and cost for a
  supplied scalar list. Pass options and limits as JSON objects. Filter
  evaluators take the original hinge problem. Bernstein checks take a
  coefficient vector or signed moment records within `maxDimension`.
  For two duals, give equal-length moment vectors with sign `"-1"` first
  and `"1"` second. The contact helper checks only the supplied moments.
  Use the full filter evaluator to bind them to a particular problem.
- The adapter only selects registered functions. Client code, file locations
  and callbacks are unavailable. The Node subprocess has an eight-second
  deadline. The server caps calls at 256 KiB and results at 512 KiB. Reduce
  the problem size if the computation exceeds a time or size limit.
