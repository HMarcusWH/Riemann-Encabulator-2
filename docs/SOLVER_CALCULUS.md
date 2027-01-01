# Certified calculus

Each request fixes a mathematical object, a question about it and separate budgets for solving and replay. A checked proof may answer a weaker question than the one you asked. Read `objective_met`, `assessment` and every outstanding obligation before using the conclusion.

[Run one request](#run-one-request) · [Choose an operation](#operation-index) · [Migrate a case](#move-an-earlier-calculation) · [Check a composition](SOLVER_COMPOSITION.md) · [Qualification](ALPHA14_RELEASE_CHECKLIST.md)

## Run one request

Use a [matching source checkout](ALPHA14.md#select-the-source), Python 3.12 and Rust 1.100.1. The first Cargo fetch needs registry access. This example computes the cutoff and aperture for level 307. Change `id` to any identifier from the tables below to generate the corresponding complete question. V60 and V61 are large offline calculations.

```sh
set -eu
manifest=companions/mcp/native/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --locked --offline --release --manifest-path "$manifest"
solver="${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
id=V05
work=$(mktemp -d)
python3 -IBS verification/render_calculus.py --request "$id" > "$work/request.json"
"$solver" expect --request "$work/request.json" > "$work/expect.json"
"$solver" plan --request "$work/request.json"
"$solver" solve --request "$work/request.json" --out "$work/result"
"$solver" check --case "$work/result" --expect "$work/request.json"
```

For V05 the result has `Y=94249`, `X=28934443`, `cutoff=17211` and `dimension=34423`. The cutoff is the ceiling of the fourth power of the natural log of Y. The dimension counts the centered indices from −K through K inclusive. A successful scale check supplies neither a spectral sign nor a Green estimate.

### Independent replay

Keep the original request and expectation under your control. These commands continue in the same shell and use the Python checker without the native solver. Send the portable directory and the independently retained expectation to another reviewer.

```sh
case_tool=companions/discovery/research_case.py
python3 -IB "$case_tool" handoff --request "$work/result/replay.json" \
  --expect "$work/expect.json" --source-revision "$(git rev-parse HEAD)" \
  --out "$work/portable"
python3 -IB "$case_tool" check --case "$work/portable" \
  --expect "$work/expect.json" --require-objectives
```

A direct regression run also changes the objective, corrupts a specific field, tries the domain control and tests replay work at the measured cost and one unit on either side. It moves the case into a fresh directory, copies just the reviewer and data, clears producer paths and checks it with isolated Python. For V08 the small request uses level 5 and the full regression uses level 307.

```sh
python3 -IB companions/solver/tests/calculus.py "$solver" --only "$id"
```

### Interpret the result

| Observation | What you can use |
| --- | --- |
| `status=checked`, `assessment=exact` | The stated finite identity or decision for the supplied object. |
| `enclosed` | The interval, including rounding and all charged error terms. Use the adverse endpoint for a strict comparison. |
| `conditional` | The implication with the named premises. A matching objective must request the same obligations. |
| `unresolved` | The reason a decision remains open. Example causes include distinct rounded endpoints, a singular matrix or an unverified parity slice. |
| `status=open` or a resource error | No new certified conclusion. Keep the original question and follow the reported limit or offline route. |
| Invalid request or rejected evidence | Correct the input or discard the altered proof. Do not treat either result as a mathematical disproof. |

Use reduced rational strings such as `"-3/2"` and `"0"`. Indices and counts are JSON integers. Intervals list their lower endpoint first. Supply exactly the fields for one operation along with `format`, `kind` and `op`. The request names its scope, a nonempty conclusion projection and an empty assumptions list. The [example collection](../qa/calculus/examples.json) contains the nested data. The [machine catalogue](../companions/solver/data/calculus.json) identifies the routes, output names and discovery schemas. The native provider and [independent reviewers](../verification/check_solver_calculus.py) enforce the mathematical constraints.

The wire format allows a requested precision through 65,536 bits. The current finite implementation supports at most 512 precision bits and checks the separate integer bit budget. The producer also checks the returned conclusion and every witness against the replay limits. A rational token may contain at most 2,050 characters. A small final value can still require an oversized intermediate witness. If the solver reports `capacity`, keep the original input and adjust the requested calculation or the supported bit budget before retrying.

The base work charge includes the input size and a precision-dependent term. Arithmetic, parent replay and serialized evidence add to it. A budget is a ceiling, never a proof of admissibility. The standalone calculation may exceed the [inline MCP limits](../companions/mcp/README.md). Never truncate an input or a certificate to fit.

## Move an earlier calculation

| Earlier calculation | Alpha 13 route | What must be reconstructed |
| --- | --- | --- |
| Integer scale or a rounded log | `scale.certify/window` | Recompute Y = r², X = r³, A = X/(log X)², the aperture and K with directed bounds. Supply the original r and n. |
| `energy.signed_window` or its positive-sign control | `energy.literal_window/both` | Rebuild the continuous event stream. The discrete sign control and the integral of the squared positive part are different objects. Keep `energy.prefix` for the repaired finite moments. |
| C1 ratio and two parity witnesses | `witness.synchronize/c1` | Use positive-part energy and two compatible full-slice proofs for the same scale, cutoff and source. An explicitly synthetic pair stays synthetic. |
| Integer S5 receiver | `witness.synchronize/s5` | Supply a proved nonnegative rational upper q for the quotient, the full-energy branch and a reduced positive exponent. Test q and 1+q separately. |
| Two independently frequent suppliers | `witness.synchronize/combined` | Derive one common hit. Two unlinked cofinal sets do not establish an intersection. |

The old [signed and prefix providers](SOLVER_ZETA.md) remain available. Archived proof bytes retain their original registry, method and claim scope. Creating a new goal from an earlier result requires new evidence and a new objective comparison.

## Operation index

The identifier in the first column selects the example, offline command and independent replay above. Each row lists the extra input fields, the strongest output fields of the operation, one reference calculation and a boundary at which a stronger conclusion is unavailable. Use the [full regression plan](../qa/calculus/test-plan.csv) for the corresponding proof mutation and budget control.

### `scale.certify`

Use a positive argument for log. The power routine requires a real branch. Rounding an interval succeeds only when the endpoint integers agree. A point and its degenerate closed interval have the same integer-tie flag. Near one, the reviewer bounds log(x) between (x−1)/x and x−1 before falling back to integer logarithms. A scale level lies between 2 and 2,000,000. [Example goal](../companions/solver/examples/calculus/calc_scale_certify.json) · `calc_scale_certify` · `finite_scale`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V01 `log` | `argument` `precision_bits` | `enclosure` | ln 1 = 0 and ln 4 encloses twice ln 2 | zero argument |
| V02 `power` | `base` `exponent` `precision_bits` | `enclosure` | 16^(3/4) = 8 | negative base and exponent 1/2 |
| V03 `floor` | `expression` `precision_bits` | `integer` | floor(−3/2) = −2 | uncertain interval spanning 2 |
| V04 `ceil` | `expression` `precision_bits` | `integer` | ceil(4) = 4 with exact tie | undecided input spanning 4 |
| V05 `window` | `level` `n` `precision_bits` | `Y` `X` `A` `aperture` `raw_cutoff` `cutoff` `dimension` `contained` `aperture_ok` `green_ok` | 307 and n=8 give K=17211 and N=34423 | level 1 |

### `energy.literal_window`

For 2 ≤ r ≤ 400, pass the consistent triple (r, r², r³) and the literalG-v1 formula. Each prime-power break closes its left cell before the event is applied. Full and positive integrals share the stream and retain separate enclosures. [Example goal](../companions/solver/examples/calculus/calc_energy_literal_window.json) · `calc_energy_literal_window` · `finite_window`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V06 `full` | `window` `formula` `precision_bits` | `full` `cell_counts` `error` | r=28, full scaled interval [4381728563970,4381728563971] | reversed interval |
| V07 `positive` | `window` `formula` `precision_bits` | `positive` `cell_counts` `error` | r=28, refined [4381525358885,4381525358886] | sampled formula |
| V08 `both` | `window` `formula` `precision_bits` | `full` `positive` `cell_counts` `error` | r=307 has 1787533 cells and strictly smaller positive integral | inconsistent X and Y |

### `energy.moment`

The function, weight, measure and interval belong to the question. For signed powers use p > 0. The integer convention at p = 0 gives the unit integrand even for the zero polynomial. Positive moments raise max(f(x), 0)/√x to the specified power before weighting. Every atom must have x > 0. A unit mass with x = 4, f(x) = 2 and p = 2 contributes 1. [Example goal](../companions/solver/examples/calculus/calc_energy_moment.json) · `calc_energy_moment` · `finite_moment`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V09 `signed` | `function` `window` `measure` `p` `weight` `convention` | `moment` `remainder` | constant −2 cubed on [1,2] with unit dx gives −8 | fractional power of negative data with no convention |
| V10 `absolute` | `function` `window` `measure` `p` `weight` | `moment` `remainder` | absolute cube of −2 on [1,2] gives 8 | singular weight with no integrability bound |
| V11 `positive` | `function` `window` `measure` `p` `weight` | `moment` `remainder` | normalized sqrt(x) from 4 to 8, p=2, gives ln 2 for dx/x | p below 1 for positive family |
| V12 `mixed` | `left` `right` `window` `measure` `powers` `weight` | `moment` `remainder` | x times 2 on [1,2] with dx gives 3 | different measures with no Jacobian |

### `growth.bound`

Any transfer retains its premises and units. A finite comparison gives a margin for the named operands. It cannot supply an eventual rate. [Example goal](../companions/solver/examples/calculus/calc_growth_bound.json) · `calc_growth_bound` · `bound_implication`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V13 `holder` | `functions` `measure` `p` `dual` `bounds` | `upper` | p=2, constants 2 and 3 on unit mass give 6 | p=1 without supremum |
| V14 `envelope` | `model` `window` `exponents` `bounds` `side` | `upper` `side` | t=0, C=2 on [4,8] gives positive upper 4 ln 2 | Y=0 |
| V15 `displacement` | `model` `coefficient` `kappa` `quantifiers` `suppliers` | `implication` `obligations` | κ=3 implies d≤1 under named suppliers | κ negative |
| V16 `compare` | `bounds` `relation` `exponents` `quantifiers` | `verdict` `margin` | strict 1&lt;2 gives 1 margin | missing common units |

### `structured.operator`

A divided difference fixes each off-diagonal entry. Supply diagonal data separately. Ordered consecutive nodes, dimensions and shifts are checked. Build and apply allow up to 42,001 coordinates, enough for a centered cutoff of 21,000. Finite Pick data exclude poles on a node. See the [large direct-source experiment](ALPHA13.md#what-level-307-establishes) for the separately checked analytic source. [Example goal](../companions/solver/examples/calculus/calc_structured_operator.json) · `calc_structured_operator` · `finite_operator`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V17 `build` | `source` `basis` `shift` `precision_bits` | `dimension` `d` `psi` `residual` | ψ=i and d=1 gives all-ones matrix before shift | repeated node |
| V18 `apply` | `operator` `vector` `precision_bits` | `value` `residual` | all-ones 3×3 on [1,2,3] gives [6,6,6] | wrong vector length |
| V19 `compress` | `matrix` `basis` `center` | `d` `psi` `residual` | Maximum row residual on the archived 9×9 example | nonsymmetric input for symmetric bound |
| V20 `certify` | `operator` `subspace` `costs` `test` | `sign` `margin` | 2I minus 1/2 allowance gives 3/2 lower | uncertain sign at zero |

### `spectral.flow`

Use symmetric path coefficients and a valid basis for the stated restriction. The inverse check is two-sided. Jets report ordinary derivatives. A change in endpoint inertia or a singular endpoint proves existence. Equal endpoint counts alone cannot exclude a root. Bracketing returns `unique: null` in either case. An unknown value cannot satisfy a requested Boolean. Check `objective_met` even for a verified bracket. [Example goal](../companions/solver/examples/calculus/calc_spectral_flow.json) · `calc_spectral_flow` · `finite_flow`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V21 `inertia` | `path` `subspace` `parameter` `metric` | `counts` | diag(−1,0,2) has one of each sign | indefinite metric |
| V22 `resolvent` | `path` `parameter` `subspace` `z` | `inverse` `residual` | diag(2,3) at z=1 gives diag(1,1/2) | z=2 singular |
| V23 `jets` | `path` `parameter` `subspace` `z` `order` | `jets` | 1/(2+t) at 0 gives 1/2,−1/4,1/4 as raw derivatives | singular base point |
| V24 `bracket` | `path` `endpoints` `subspace` `continuity` | `existence` `conditions` | diag(t,1) changes inertia on [−1,1] | discontinuous jump |

### `spectral.pair`

Bind the reflection, metric, slice and cutoff before transport. Trial vectors constrain their own image. A whole-slice sign requires a certificate covering that entire subspace. [Example goal](../companions/solver/examples/calculus/calc_spectral_pair.json) · `calc_spectral_pair` · `finite_pair`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V25 `project` | `source` `basis` `reflection` `metric` `slices` | `even` `odd` `residual` | index reversal on three nodes gives ambient dimensions 2 and 1 | reflection does not preserve metric |
| V26 `transport` | `source` `scale` `maps` `trials` `error` | `even` `odd` `costs` | identity embeddings preserve unit norms and forms | changed K |
| V27 `compare` | `source` `scale` `even` `odd` `tolerance` | `even_margin` `odd_margin` `common_margin` | I on two tested nonempty slices with e=0 gives 1 | one missing slice |

### `transform.apply`

Supply the transform convention and support. Translations, differentiation, boundary terms and omitted tails are part of the proof. A change of variable must include its Jacobian. Combine terms with the same exponent and power before checking convergence. A shift moves the surviving poles. The matching `pole_orders` record their orders. For the zero transform both arrays are empty. [Example goal](../companions/solver/examples/calculus/calc_transform_apply.json) · `calc_transform_apply` · `finite_transform`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V28 `fourier` | `function` `domain` `argument` `convention` `tails` | `value` `error` | unit mass at 1 at z=π/2 gives i | unpriced tail |
| V29 `mellin` | `function` `domain` `argument` `convention` `tails` | `value` `error` | indicator [1,2] at s=2 gives 3/2 | support includes negative x |
| V30 `laplace` | `function` `domain` `argument` `convention` `tails` | `value` `error` | unit indicator on [0,1] at s=1 gives 1−exp(−1) | growing input outside convergence domain |
| V31 `shift` | `transform` `shift` `convention` `domain` | `multiplier` `value` | translate mass at zero to 1 at z=π gives −1 | translation outside specified domain |
| V32 `differentiate` | `function` `domain` `argument` `convention` `order` `regularity` | `value` `boundary` | f(u)=u on [0,1] at z=0 yields 1 | jump with no distribution rule |

### `analytic.poles`

The finite series order must expose the required principal terms. Cancellation of a leading coefficient alone does not remove a higher-order pole. [Example goal](../companions/solver/examples/calculus/calc_analytic_poles.json) · `calc_analytic_poles` · `finite_divisor`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V33 `laurent` | `series` `centers` `orders` `neighborhood` | `principal_parts` | exp(w)/w² gives coefficients 1,1 | insufficient series order |
| V34 `residue` | `series` `center` `order` | `residue` | 3/w²−2/w has residue −2 | unisolated singularity |
| V35 `remove` | `series` `center` `multiplier` `orders` | `surviving` `principal_parts` | w² times 1/w² removable | unknown higher principal terms |
| V36 `filter` | `trial` `regularity` `multiplier` `centers` `series` | `surviving` `residues` | simple at i/2 killed, double gives simple | uncontrolled boundary derivatives |

### `analytic.obstruction`

Local exclusion requires an extension on the stated region. A finite sample of zeros cannot establish a zero-free disc or strip. [Example goal](../companions/solver/examples/calculus/calc_analytic_obstruction.json) · `calc_analytic_obstruction` · `obstruction_implication`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V37 `landau` | `transform` `pole_data` `window_rule` `growth` | `implication` `obligations` | positive exponential at 3/4, θ=1/2 gives conditional conflict with window premise | θ=1 |
| V38 `detect` | `transform` `neighborhood` `series` `isolation` | `witness` | 1/(s−3/4) with residue 1 | overlapping uncertified pole discs |
| V39 `exclude` | `transform` `region` `coverage` `hypotheses` | `implication` `obligations` | exclude interior pole in disc with checked holomorphic extension | finite zero list alone |

### `arithmetic.weighted_transfer`

Use the original arithmetic support, centering, character and endpoint policy. In normalization, `error` covers the published interval after outward rounding. A symbolic rate carries its assumptions. An unspecified constant cannot be substituted into a numeric inequality. [Example goal](../companions/solver/examples/calculus/calc_arithmetic_weighted_transfer.json) · `calc_arithmetic_weighted_transfer` · `arithmetic_transfer`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V40 `sum` | `weight` `support` `character` `domain` `endpoints` | `sum` | unweighted Λ through 4 gives ln 12 | wrong character modulus |
| V41 `normalize` | `sum` `argument` `centering` `scale` | `value` `error` | generic centering 3−1 with factor 2 gives 4 | unknown centering for named model |
| V42 `rate` | `weight` `prime` `epsilon` `rate_constant` `supplier` `onset` `domain` | `inequality` `obligations` | synthetic finite specialization Y=4, epsilon=1/6, K=1, E_w=0 gives cubic RHS 16 | zero epsilon |
| V43 `principal` | `weight` `beta` `class` `primes` `quantifiers` | `inequality` `onset` `obligations` | β=3/4 gives exponent −1/4 under full premise | single prime for universal claim |

### `green.quotient`

A valid background supplies an upper bound. Only a separate optimality argument can establish a minimum. Cover the full horizon including the part between A and Y when A < Y. Bind the same short and long backgrounds throughout. The split residual includes the widths of all three reported intervals. See [method ranges and the level-307 replay](SOLVER_COMPOSITION.md#choose-a-green-method). [Example goal](../companions/solver/examples/calculus/calc_green_quotient.json) · `calc_green_quotient` · `quotient_bound`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V44 `kernel` | `order` `argument` `precision_bits` | `value` `error` | order 2 at 0 is 0 and third right derivative 1 | order 0 |
| V45 `project` | `source` `order` `horizon` `background` `residual` | `upper` `error` | field equal to allowed background gives zero | degree above j+1 |
| V46 `split` | `source` `order` `horizon` `cutoff` `divisors` | `local` `short` `long` `error` | direct Λ(4)=ln 2 via ln 4−ln 2 | A below 2 for S5 |
| V47 `transport` | `source` `order` `horizon` `split` `costs` `background` | `long_upper` `obligations` | local ≤2, short ≤3 gives upper 5 | different horizons |

### `contour.perron`

The ramp kernel uses s(s−1). Keep the orientation, boundary, truncation and growth hypotheses. A pole on an edge makes the residue comparison unresolved. [Example goal](../companions/solver/examples/calculus/calc_contour_perron.json) · `calc_contour_perron` · `contour_bound`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V48 `truncate` | `integrand` `c` `height` `majorant` `orientation` | `segments` `tail` | x=3 recovers ln(2)/2 in ramp with certified truncation allowance | c=1 |
| V49 `shift` | `integrand` `contour` `singularities` `regularity` `tails` | `residues` `errors` | positive circuit around 1/(s−1) returns normalized 1 | pole on boundary |
| V50 `strip` | `integrand` `beta` `sigma` `zero_free` `growth` | `envelope` `obligations` | β=1/2 and σ=3/4 give conditional exponent 3/4 | σ=β |

### `series.euler_maclaurin`

The endpoint convention, derivative order, first omitted term and proved remainder travel together. A finite sum is independent of any proposed asymptotic shortcut. [Example goal](../companions/solver/examples/calculus/calc_series_euler_maclaurin.json) · `calc_series_euler_maclaurin` · `series_bound`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V51 `sum` | `summand` `bounds` `order` `derivatives` | `integral` `corrections` `remainder` `sum` | sum of k² from 1 through 3 equals 14 | reversed bounds |
| V52 `remainder` | `derivative_bound` `bounds` `order` `periodic` | `remainder` | linear input has zero second derivative remainder | unbounded derivative |
| V53 `type_i` | `u` `order` `periodic` `tail` | `background` `remainder` | u=2 gives literal finite sum 0 | u below 1 |

### `tail.bound`

Each tail includes its first omitted index and convergence condition. The merge operation counts every use of a shared error and checks coverage of the entire requested region. [Example goal](../companions/solver/examples/calculus/calc_tail_bound.json) · `calc_tail_bound` · `tail_bound`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V54 `geometric` | `first` `ratio` `threshold` | `upper` | first 1 and ratio 1/2 give 2 | ratio 1 |
| V55 `integral` | `function` `monotone` `threshold` `inclusion` | `upper` | k^−2 from 2 inclusive gives upper 3/4 | divergent k^−1 |
| V56 `factorial` | `argument` `threshold` `ratio` | `upper` | z=1 and N=2 give upper 3/4 | ratio equal to one without resplitting |
| V57 `merge` | `parts` `domain` `multiplicities` `coefficients` | `upper` `coverage` | two occurrences of one unit error cost 2 | uncovered gap |

### `witness.synchronize`

Convert thresholds to the same selection variable before testing a progression. Finite selection tests its explicit endpoint. A cofinal arithmetic progression has no implicit last level. A strict threshold of 2⁶⁴−1 on the level may require a result above 2⁶⁴−1. Use a lossless integer reader. Report each receiver separately. A failure at one loose upper bound leaves the true quotient undecided. [Example goal](../companions/solver/examples/calculus/calc_witness_synchronize.json) · `calc_witness_synchronize` · `synchronized_window`

| ID and operation | Input | Checked fields | Example | Boundary control |
| --- | --- | --- | --- | --- |
| V58 `finite` | `selection` `scale` `parents` `predicates` | `hit` `checks` | X&gt;125 with X=r³ first qualifies at r=6 | incompatible variables |
| V59 `progression` | `origin` `stride` `thresholds` `suppliers` | `hit` `checks` | origin 5 and stride 3 above 5 give 8 | zero stride |
| V60 `c1` | `scale` `energy` `pair` `delta` `n` `parents` | `checks` `margins` `open_obligations` | I on both valid synthetic slices with 307 arithmetic meets pair test | n=0 |
| V61 `s5` | `scale` `quotient` `epsilon` `predicates` `parents` | `checks` `open_obligations` | r=307 with a proved q=2 upper and ε=1/16 passes q only since 2^16 ≤ X &lt; 3^16 | negative q |
| V62 `combined` | `scale` `selection` `c1` `s5` `parents` | `hit` `checks` `open_obligations` | one shared real window, synthetic pair, direct full-energy Green proof | two unlinked cofinal suppliers |
