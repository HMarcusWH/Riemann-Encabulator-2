# Spectral core discovery

The optional Node.js companion takes a raw, nonempty symmetric rational matrix \(H\) and a rational \(\epsilon\ge 0\). Its immutable target is \(H+\epsilon I\succeq 0\). It constructs candidate core columns from the input, checks the entire discarded part and produces a portable proof for the original matrix. It also has a conventional direct exact LDL decision route.

## Run

Use Node.js 22 or later. In an integrated Encabulator checkout the file is under the discovery companion and looks for the sibling proof runtime. For a development copy pass a trusted local path to the unmodified runtime with the optional flag below.

Save the following exact input as problem.json.

~~~json
{"matrix":[["4","4","0"],["4","4","0"],["0","0","1/8"]],"epsilon":"1"}
~~~

~~~text
node spectral.mjs problem.json
node discovery/spectral.mjs problem.json --runtime lab/vendor/v2/companions/proof-runtime
~~~

Both modes take the same shape. All entries use reduced rational strings. In the example the first two columns are dependent. The remaining small column does not need to be retained. The companion discovers one column of \(H\), checks a squared residual of \(1/64\) and admits the lower bound \(-1\) for the original three-dimensional matrix. Direct exact LDL also proves it.

Select `--mode p22c` for the core route, `--mode direct` for the control, or `--mode first` to run the direct route only when compressed admission leaves the goal open. The default runs both. The --max-core-rank flag limits the number of columns to an integer from zero through the order of \(H\). The --max-operations flag limits local exact operations per route to a positive integer at most 200,000. The original matrix and lower bound in the canonical goal do not change with these flags. The result contains full timings, limits and a per-route status. A report containing route results exits zero, even when a route cannot establish the target. An invalid input or top-level failure exits one. Check the status of the desired route before using its evidence.

## Column discovery

Initially \(P=0\) and \(R=H=(I-P)H\). Compute each squared Euclidean norm initially and update it under the exact orthogonal projection. For a residual column \(c\) and pivot \(q\), the update subtracts \((q^\top c)^2/(q^\top q)\) from its squared norm. If \(\|R\|_F^2\le(\epsilon/4)^2\), stop. Otherwise choose a nonzero residual column \(q=R_j\) with largest norm, breaking a tie by the existing column order. Record the corresponding *original* column \(H_j\). Because \(q\) is perpendicular to the earlier core and nonzero, \(H_j\) extends the core independently. Update every residual column by
\[
 R_k\gets R_k - q(q^\top R_k)/(q^\top q).
\]
The new projector is \(P+qq^\top/(q^\top q)\), so the invariant \(R=(I-P)H\) persists. Every selected core column originates in the exact problem. At most \(n\) pivots span the range and produce zero residual. Greedy choice gives no claim of the smallest core meeting this residual criterion. If the limit on columns or arithmetic work is reached first, a resource-limit report records the stage.

This is exact column pivoting with problem-dependent stopping. It needs no supplied pivot list, basis or compression rank. Its numerical idea is classical pivoted Gram–Schmidt. Arithmetic is rational and the final inference uses the separate P22c contract. The lead cost in this implementation is \(O(n^2(r+1))\) scalar operations to discover \(r\) columns, plus upstream construction, admission and I/O. The algorithm allocates \(O(n^2)\) entries before proof construction. The returned trace records the measured residual at each explored rank. Rounding neither chooses a column nor certifies the result.

## Binding the original target and checking the complement

The companion creates the canonical proof-v1 goal \(\mathrm{matrixLowerBound}(H,-\epsilon)\) solely from the raw mathematical problem before it starts column discovery. The exact goal bytes and SHA-256 are in the report. The chosen columns go to the existing spectral-core-shift planner. The planner constructs a canonical proof and replay invokes the unchanged admission checker against that goal. The checker independently reconstructs the projector and checks its entire range and the full \(\|(I-P)H\|_F^2\). The proof includes both the tail budget \(\eta\le \epsilon/4\) and the core inequality
\[
 B^\top H B + (11\epsilon/12) B^\top B \succeq 0 .
\]
An empty core is legal if the full original matrix fits the leakage budget. A full core is also legal. It certifies the bound if the stated P22c conditions hold and gives no dimensional saving. The core inequality can fail when \(H+\epsilon I\) is PSD. For \(H=[-1]\) and \(\epsilon=1\), the direct answer is exact, with a zero LDL pivot. P22c reports an open obligation. Likewise, a hidden negative complement cannot be omitted merely because the cross block vanishes. For \(H=\operatorname{diag}(5,-3)\), \(\epsilon=1\) and a one-column limit, the residual square is nine. The core route reaches its rank budget and the direct route exhibits a negative vector.

A producer's discovery trace is diagnostic material. The proof and independently authored target carry the mathematical claim. Export the canonical strings in report.goal and report.routes.p22c.proof without re-encoding them. The original problem or its externally authored expected goal should come from the caller or reviewer. The stock verifier accepts those exact bytes with its normal replay policy.

~~~text
node companions/proof-runtime/cli.mjs admit proof.json goal.json
python -B verification/check_proof_v1.py proof.json goal.json
~~~

A standalone native verifier can also consume the same canonical files as documented in the verifier README. On the direct route the returned unit lower triangular \(L\) and diagonal \(D\) are checked against \(H+\epsilon I\), or a rational vector is checked to have negative quadratic value in the original coordinates. The direct witness and factor use a separate result profile and carry no portable proof-v1 admission receipt.

## Measures and verification

The column search, existing planner and verification each have an elapsed clock field. The latter two include the existing exact checks. The local operation counter counts successful and attempted checked binary operations, including the subtraction used for a comparison. The normalized rational peak excludes uncancelled arithmetic intermediates and upstream planner and verifier internals. Exact parsing, initial import and canonical goal encoding are included in parsedNs. Per-route construction and replay exclude CLI file I/O and process launch. Budgeted positive and negative LDL branches can have different verifier work. The upstream library enforces its original 24-dimensional input, 256 decimal digits per literal component, 16,384-bit checked exact arithmetic, and 1 MiB canonical proof and goal limits. This companion adds a 1 MiB input file bound and explicit local operation and rank limits. Optional runtime paths should be supplied only by the caller and point to trusted code.

The tests cover low rank, a small positive tail, empty and full cores, an adverse hidden complement, malformed/noncanonical data, capacity exits, and forged projector, residual, target and core data. Run them with the integrated companion layout or with ENCABULATOR_PROOF_RUNTIME pointing at the unmodified baseline proof-runtime directory. Set ENCABULATOR_SPECTRAL_PYTHON to an explicit Python executable to enable the additional stock independent-verifier tests.

~~~text
node --test spectral.test.mjs
~~~

The deterministic exploratory test also generated 24 matrices of orders two through four. An independent exact BigInt principal-minor criterion checked the original shifted bound. Direct LDL established 13 and refuted 11. The core route established all 13 true bounds and compressed 12, and returned 11 open obligations. The designed scalar boundary case separately shows a true bound the sufficient test misses. No comparison across independent researcher sessions follows from these generated examples.

On the three-dimensional CLI example above, a single local run took 0.364 ms to discover the core, 1.964 ms to construct and internally check its 2,036-byte portable proof, and 0.861 ms for explicit target replay. Direct construction and factor checking took 0.326 ms and 0.089 ms. The two metered portions recorded 78 column-search operations and 14 direct operations. The counters exclude upstream arithmetic and are not total work comparisons. The rank reduction on this example produces a different proof route, while direct exact LDL reached the same conclusion sooner.

The solver handles fixed finite rational data. It does not derive optimal core dimensions, deal with uncertainty in matrix entries, prove analytic bounds, or perform automatic theorem admission. The direct LDL control may establish an original target when the selected sufficient certificate does not. A resource limit proves neither truth nor falsehood.

[Original P22c contract](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/488b503371d1d573824d6c4b9493afd468dec7fa/docs/adr/p22c-core-certificate-contract.md) · [Existing construction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/488b503371d1d573824d6c4b9493afd468dec7fa/companions/proof-runtime/planner.mjs) · [Admission](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/488b503371d1d573824d6c4b9493afd468dec7fa/companions/proof-runtime/ADMISSION.md)
