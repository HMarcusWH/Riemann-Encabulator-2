# Affine matrix family bounds

A symmetric family H(t) = M + Σ t_i B_i on a parameter box keeps its shared parameters. The claim is that H(t) + E − cI is positive definite for every t in the box and every symmetric E with |E_ij| ≤ R_ij. This is U9b of [issue #52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52).

```bash
python3 -B companions/discovery/analysis/affine_family.py GOAL.json --out EVIDENCE.json
python3 -IB verification/check_affine_matrix_bound.py GOAL.json EVIDENCE.json
```

The MCP tool `affine_matrix_bound` proposes, replays and returns the replay.

## Why vertices

The map t ↦ x^T H(t) x is affine for each x, and E ↦ x^T E x is linear. So the least value over the box is reached at a vertex of the parameter box and a corner of the remainder box. An entrywise interval hull of H(t) forgets that one t moves several entries together. It can fail where the family holds.

## Certificates

At each vertex v, with V = H(v) − cI, the evidence gives one of:

| Method | Checked identity | Valid when |
| --- | --- | --- |
| `ldl` | L D L^T = V, D > 0 | R = 0. |
| `weighted-diagonal/1` | L D L^T = V − diag(d), D > 0, d_i = Σ_j R_ij w_j / w_i | Positive weights w. Since 2|x_i x_j| ≤ (w_j/w_i) x_i² + (w_i/w_j) x_j², x^T E x ≥ −Σ d_i x_i². |
| `sign-corners/1` | L D L^T = V − (s s^T) ∘ R for every s with s_0 = +1 | For s = sign(x), x^T E x ≥ −x^T ((s s^T) ∘ R) x. |

- **Coverage.** The evidence lists exactly the vertices of the variable parameters, in lexicographic order. A fixed interval [a, a] is folded into M and gives one vertex.
- **Rebuilt.** The checker rebuilds every vertex matrix from the goal. It never reads a supplied matrix.
- **Reported.** The least determinant over all certificates, as a scale-free check value.
- **Limits.** Dimension 9, eight parameters, 256 vertices, 16,384-bit rationals.

## Negative evidence

A legal parameter point, a remainder within its radius and a nonzero direction x with x^T (H(t) + E − cI) x ≤ 0. The stated value must equal the form.

## Nonlinear sources

A parameter may declare `source: {variable, lo, hi, polynomial}` with degree at most 2. The checker computes the exact range of the polynomial on its interval. The declared [lo, hi] must enclose it.

- **Shortcut refused.** For u = 2s² − 1 on s ∈ [−1, 1], both endpoints give u = 1. Declaring u ∈ [1, 1] is refused, because the range is [−1, 1].
- **Higher degree refused.** It needs a certified affine enclosure with a remainder, which this version does not provide.
- **Two kinds of negative.** A counterexample inside the enclosure refutes the family. It refutes the source only when `realized` gives an s with p(s) = t on the source interval. The replay reports `source_refuted`.
- **Arithmetic sources.** `source_claim` names a source-to-family map. It becomes the only allowed assumption, and the result is conditional on it.

## Fixtures

[`qa/integration/research-capabilities/affine/`](../../../qa/integration/research-capabilities/affine/manifest.json). Regenerate with `python3 -IB qa/integration/research-capabilities/affine/make.py --out DIR` and compare byte for byte.

H(t) = I + t [[1, 1], [1, −1]], t ∈ [−2/3, 2/3], c = 0.

| Case | Remainder | Result |
| --- | --- | --- |
| `family` | 0 | Positive at 2 vertices by LDL. Least determinant 1/9. |
| `remainder-1-24` | 1/24 on the diagonal | Positive by the weighted diagonal bound. Least determinant 17/576. |
| `remainder-1-12` | 1/12 on the diagonal | Negative, from the proposer. |
| `remainder-1-12/specification` | same | The stated counterexample: t = 2/3, E = −I/12, x = (1, −3), value −1/6. |
| `degenerate` | t ∈ [2/3, 2/3] | One vertex. Least determinant 1/9. |
| `box-hull` | the entrywise hull, radius 2/3 everywhere | Negative, value −1. The hull fails where the family holds. |
| `sign-corners` | M = diag(4, 1), off-diagonal radius 19/10 | Positive by 2 sign corners, least determinant 39/100. The weighted bound fails for every tried weight. |
| `source-positive` | u = 2s² − 1, u ∈ [−1, 1], M = 2 | Positive, conditional on the declared source claim. |
| `source-negative` | same source, M = 0 | Negative at u = −1, realized by s = 0, so the source is refuted. |

Two goals are refused: the endpoint shortcut and a cubic source.

## Tests

- `python3 -IB -m unittest discover -s verification -p test_affine_matrix_bound.py -v` replays every fixture and refuses the mutations: vertex order, missing and repeated vertices, factor entries and pivots, LDL with a remainder, bad weights, missing sign corners, a point outside its interval, a remainder above its radius, a zero direction, a wrong value, a wrong realization, missing assumptions and a foreign goal.
- `companions/mcp/tests/test_conflict_affine.py` covers the MCP tool.

## Scope

Positive evidence proves this finite matrix family. It says nothing about an arithmetic object unless the source-to-family map is proved, and the replay keeps that map as an assumption.
