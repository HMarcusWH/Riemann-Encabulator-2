# B11 · A weighted tail for the inverse of an integer stream operator

Run `python -B -m b11.tests` from the directory containing `z3bridge.py`.

This comparison uses the [published integer example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/312cd70ce7b1c7e50c802fd6eb198ad41b45606b/companions/solver/examples/composition/variable_lag.json) and supplies an input envelope and a tail objective. It reads no RE2 proofs, output values or code.

## Problem and result

On the product of integer streams use the filtration by vanishing initial coordinates. For the unit d, divisor k ≥ 2 and signed weights w(n) = an+b, define

```math
y_0=d x_0,\qquad y_n=d x_n-w(n)x_{\lfloor n/k\rfloor}\quad(n\ge1).
```

For all inputs with |yₙ| ≤ Bⁿ, bound the absolute weighted tail from N. The benchmark has d = −1, k = 2, a = 3, b = 1, B = 16, W = 32, N = 8. The general estimate is 1/72. A second calculation bounds the supremum of that same tail over every such input. The following decimal endpoints are rounded outwards.

```math
0.0078141940295416615 \le
\sup_y\sum_{n\ge8}\frac{|x_n|}{32^n}
\le 0.0078141940295416618.
```

The exact rational interval has width 1/5188146770730811392. The refined upper bound is about 43.74% below 1/72. This improvement measures bound tightness on this question. It provides no performance comparison against RE2.

## The all-index argument

1. **Filtered inverse.** Put p = floor(n/k). For n > 0, 0 ≤ p < n. The unique solution is x₀ = d y₀ and xₙ = d(yₙ + w(n)xₚ). Substitution shows that applying the original operator to this solution recovers y. Conversely, for any x, reconstruction from its image recovers the first coordinate, then every later coordinate by strong induction on n using the recovered predecessor. The map and its inverse use only the prefix through n, so each preserves the filtration. The pivot d² = 1 ensures integrality in both directions. The original signed recurrence matters even when norms ignore the signs.
2. **Uniform predecessor estimate.** Set j = n−p and h(j) = 2|a|j+|b|. Z3 rules out violations of the strict dependency, |a|n+|b| ≤ h(n−p) and h(j+1) ≤ B h(j) for all positive integers n,j. Starting from j = 1, induction gives |w(n)| B⁻ʲ ≤ h(1)/B = α. The benchmark has α = 7/16.
3. **Growth.** If α < 1 let C = 1/(1−α). At zero |x₀| ≤ 1 ≤ C. Using the bound at p gives |xₙ|/Bⁿ ≤ 1+Cα = C at n. In particular C = 16/9 here. For 0 < r = B/W < 1 the geometric series gives a tail upper C rᴺ/(1−r) for every N.
4. **Stronger estimate.** The pointwise worst magnitudes satisfy m₀ = 1 and mₙ = Bⁿ+|w(n)|mₚ. The triangle inequality gives an upper bound for every input. An input that chooses y₀ = 1 and each later yₙ with magnitude Bⁿ and the sign of w(n)xₚ (positive on zero) attains all those magnitudes simultaneously. This is feasible because p < n. For the partial sum L over N ≤ n < H of mₙ/Wⁿ, extend the maximizing input by zeros to get the lower bound L on the supremum. The upper bound is L + C rᴴ/(1−r). With H = 64 this leaves the stated tiny interval.

## How much work each layer performs

| Component | Responsibility |
|---|---|
| SymPy | Solves the local inverse equation and gain equation and sums an infinite geometric majorant exactly. |
| Z3 | Rejects any integer counterexample to the linear step lemmas in one quantifier-free problem with division by a constant. |
| Custom producer | Interprets the input, constructs the majorant and traverses each ancestor chain to compute the weighted row norm. |
| Custom reviewer | Binds the independent question, checks the unit and proof grammar, constructs SMT obligations, replays a forward extremizing stream and verifies the bounds with exact fractions. It never calls the producer. |
| Mathematical reasoning | The support argument, induction schemas, sign construction and series identity above specify why the finite tests suffice. The reviewer trusts these schemas. No kernel-level induction proof was produced. |

## Controls and limits

Twenty substitutions test incorrect references and evidence, including moved predecessors, diagonal sign, changed cutoffs, missing envelope, forged constants, zero tail error, and an unsupported upgrade to strong convergence. The tests also sweep 48 seeded parameter choices, enumerate all 256 signed corners for a different operator, check a shifted N, and distinguish three open outcomes from inadmissible inputs.

With `input_base=null`, the filtered inverse still holds but a uniform tail estimate is left open. The same applies if this sufficient domination test fails or the weight ratio cannot establish decay. An invalid unit or dependency is outside this comparator's domain. Requests use the grammar in `request()` and bounds in `_read()`, including 0 ≤ N < H ≤ 256, 2 ≤ k ≤ 64, |a| and |b| below 2²⁰, and integer bases from 2 through 1024. H limits the finite refinement only. No spectral-sequence convergence or arbitrary stream inverse claim is made.
