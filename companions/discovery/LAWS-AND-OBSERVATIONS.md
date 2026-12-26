# Simplest laws and the next measurement

Two questions about a recurrence that already fits the data. How simple can the law be if a few more shifts are allowed? And when several candidates fit, what should be measured next? These are U6a and U6b of [issue #52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52).

```bash
python3 -B companions/discovery/law_support.py PROBLEM.json --out EVIDENCE.json
python3 -IB verification/check_law_support.py PROBLEM.json EVIDENCE.json
python3 -B companions/discovery/distinguish_models.py propose PROBLEM.json --out EVIDENCE.json
python3 -B companions/discovery/distinguish_models.py observe PROBLEM.json --index 5 --value 3 --out NEW.json
python3 -IB verification/check_distinguish_models.py PROBLEM.json EVIDENCE.json
```

The MCP tools are `law_min_support` and `distinguish_models`. Both propose, replay with the independent checker and return the replay. The checkers are standard library only and search nothing.

## Fewest-term laws (U6a)

### Problem

`encabulator/law-min-support-problem-v1`: one integer orbit `{matrix, output, initial}` of dimension 1 to 64, `degree_cap` 0 to 64, `max_terms` 1 to 6, `domain` Q or Z, and `scope` `given_initial_state` or `all_states`. The latter uses columns c Aⁱ and checks that c p(A) vanishes on every initial vector.

### Method

- **Moments.** u[k] = c A^k x for k < n + degree_cap, computed once for every degree.
- **Law.** At degree d a monic v of length d + 1 with Σ v_i u[i + j] = 0 for j < n. By Cayley–Hamilton these n windows give the law on the whole orbit.
- **Order.** Term count (the leading 1 included), then degree, then lexicographic support.
- **Exclusions.** At degree j the columns are D_i = (u[i], …, u[i + n − 1]) and z = e_j. Each support S of nonzero columns that contains j is excluded by:
  - `single`: the least row met by exactly one column of S, so the kernel lives on a smaller, already excluded subset;
  - `span`: y D_S = e_S, so v_j = 0 on the kernel of D_S;
  - `unique` (Z only) uses a nonzero minor to establish uniqueness of a nonintegral solution.
  - `modular` (Z only) supplies a left multiplier and a modulus greater than one. The multiplier kills the nonleading columns modulo that modulus and detects the leading column. This rules out integer solutions even for a positive-dimensional rational family.
- **Shared format.** The Q records are the exhaustion records of `check_linear.py` minimum supports. A test replays them through `check_linear.py` too.
- **Native recheck.** An integral single-orbit winner is also passed to the native orbit checker when it is installed. A rational winner never is.

### Statuses

| Status | Claim | Coverage the checker requires |
| --- | --- | --- |
| `optimal` | No law with fewer terms at any degree ≤ cap, and none with as many at a lower degree. | Every degree j through min(k − 1, j + 1); every j < d through min(k, j + 1). |
| `excluded_through` | No law with at most `max_terms` terms at any degree ≤ cap. With max_terms ≥ cap + 1 that is no law at all. | Every degree through min(max_terms, j + 1). |
| `best_known` | A valid law and a proven lower bound on its term count. Optimality is unresolved. | Partial. |
| `open` | No law yet, and a lower bound. | Partial. |

### Results

[`qa/integration/research-capabilities/laws/`](../../qa/integration/research-capabilities/laws/manifest.json). Regenerate with `python3 -IB qa/integration/research-capabilities/laws/make.py --out DIR` and compare byte for byte.

The pilot is A = [[0, −1], [1, −1]], x = (1, 0), c = (1, −1), so u = 1, −1, 0 repeating; max_terms 3.

| Case | Result |
| --- | --- |
| Pilot, cap 0 and cap 1 | `excluded_through`: no law. |
| Pilot, cap 2 | `optimal`: 1 + t + t², taps [1, 1, 1]. |
| Pilot, cap 3 | `optimal`: t³ − 1, taps [−1, 0, 0, 1]. |
| Pilot, cap 6 | The same degree-three law. t⁶ − 1 also has two terms but a higher degree. |
| Pilot, cap 6, work 40 | `best_known` [1, 1, 1] with lower bound 2 terms. |
| Zero output | Degree 0, taps [1]. |
| A = [[0]], c = x = [1] | Degree 1, taps [0, 1]: the leading column is zero. |
| Companion of t³ + 4t² + 2t + 1, Q, cap 4 | `optimal` [−1/2, 0, 0, 7/2, 1]: three terms at degree 4. |
| Same, Z, max_terms 4 | `optimal` [1, 2, 4, 1]: the degree-three minimal law. |
| Same, Z, max_terms 3 | `excluded_through`: the three-term rational law is the unique solution on its support and is not integral. |
| Same, Q, max_terms 3, work 30 | `open`, lower bound 2 terms. |

Every degree-four monic multiple of the companion polynomial is (t + s)(t³ + 4t² + 2t + 1). Three terms need s = −1/2, so Q and Z optima differ. Changing the goal's domain from Q to Z makes the rational optimum fail admission.

## Select a law by scope

The offline [selector](recurrence_route.py) finds a checked law. Use the fewest-term route above for optimality claims. In the [example](examples/recurrence-route.json), a stored law predicts a factor of five. The target orbit doubles. The selector rejects the old coefficients, refits on the allowed shifts and checks the new law on the supplied model.

```sh
out=$(mktemp -d)
p=companions/discovery/examples/recurrence-route.json
python3 -IB companions/discovery/recurrence_route.py "$p" --strategy auto --work 2000000 --out "$out/law.json"
python3 -IB verification/check_recurrence_route.py "$p" "$out/law.json"
```

A problem has format `encabulator/recurrence-route-problem-v1`, a scope and a degree cap from 0 to 64. Use one of these input shapes.

| Scope | Input | Replay |
| --- | --- | --- |
| `all_states` | Integer model with matrix and output. Initial state optional. | Check c p(A) = 0 as a full row. The direct route uses observable rows. |
| `given_initial_state` | Same model with initial state required | Check n consecutive windows of c Aᵏ x. The direct route uses a Hankel matrix. |
| `samples` | 2–256 reduced rational strings in `samples` | Check every complete observed window. The status `sample_fit` says nothing about unseen terms. |

Optional `stored` holds up to 32 lists of ascending monic taps. A missing bank disables transfer. Automatic selection screens stored laws in ascending degree and then bank order. With a model it next refits coefficients on the stored supports. Every success requires [independent replay](../../verification/check_recurrence_route.py) on the current target. The `fixed` route solves at `fixed_order`, which defaults to one within the cap. On samples, the selector tries the fixed order and then ratios before support refitting. A ratio satisfies Q(i) u[i+1] = P(i) u[i] with both degrees at most three and Q nonzero at every observed transition. The final direct scan uses observable rows or Hankel windows.

The input, proof and argument limits are 256 KiB per document, 257 characters per rational string, 4,096 aggregate denominator bits per vector and 16,384 arithmetic bits. The two-million-unit work ceiling includes input generation, transfer screening, conservative elimination estimates, proof construction and a fresh replay allowance. Attempts, failures and unused work appear only in diagnostics. An unresolved search emits `open` and creates no proof file. The checker verifies only the stated law, scope and problem binding.

### Matched route benchmark

Run `python3 -IB research/recurrence-benchmarks/route_selection.py --count 6`. The [driver](../../research/recurrence-benchmarks/route_selection.py) gives every arm the same target, fixed order, degree cap, four frozen training laws and work limit. It uses six archived holdout models for each model scope and six archived polynomial prefixes of length 32. The external control checks basis vectors for all-state results, longer traces for orbit results and every observed equation for samples.

| Scope | Auto | Transfer | Refit | Fixed | Ratio | Hankel | Observable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All states | 6 | 0 | 6 | 1 | — | — | 6 |
| One orbit | 6 | 0 | 6 | 2 | — | 6 | — |
| Samples | 6 | 0 | 1 | 0 | 6 | 1 | — |

Entries count checked answers out of six. Dashes mark ineligible routes. No false promotions appeared in this small run. The script reports all arms including refusals. Here are the automatic route measurements on Python 3.12.16 with tracemalloc active, including proposal, checking and proof encoding. Proof bytes are totals, peak bytes are the largest traced allocation peaks and the 95th percentile is the slowest of six cases.

| Scope | p50 ms | p95 ms | Peak bytes | Proof bytes |
| --- | ---: | ---: | ---: | ---: |
| All states | 14.07 | 107.20 | 39,472 | 1,432 |
| One orbit | 14.97 | 99.54 | 39,888 | 1,447 |
| Samples | 61.26 | 90.09 | 61,212 | 1,408 |

## Next measurement (U6b)

### Problem

`encabulator/distinguish-models-problem-v1`:

- **Candidates.** 2 to 64, all monic laws `{id, taps}` (ascending, ending in 1, seeded by the prefix) or all finite models `{id, model}`.
- **Observations.** `prefix` gives indices 0, 1, …; `observations` adds `[index, value]` pairs.
- **Menu.** 1 to 128 queries `{id, index, cost}`, indices 0 to 4,095, exact nonnegative costs.

### Objective

- **Eliminations.** The first observed index whose prediction differs eliminates a candidate. The record keeps that index, the observed value and the prediction.
- **Two survivors.** The separating query with the least (cost, index, id). An `optimal` claim lists every query with a smaller key, with its agreeing predictions.
- **Three or more.** The query with the least (largest group, cost, index, id), grouping by exact prediction. An `optimal` claim evaluates the whole menu.
- **Basis.** Predictions of laws are `conditional_on_candidate_law`: a forecast is no claim that the source follows that law. Predictions of models are exact for the `supplied_model`.

| Status | Meaning |
| --- | --- |
| `optimal` | The chosen query is best on this menu. |
| `best_known` | The best of the evaluated queries; coverage is reported. |
| `open` | Part of the menu evaluated, no separator yet. |
| `indistinguishable_on_menu` | Every query agrees on the survivors. A finite menu cannot prove equivalence. |
| `single_survivor`, `no_survivor` | Conditional on the original list. With no survivor, the unexplained observations are named, and no interpolating model is added. |

### Results

[`qa/integration/research-capabilities/observations/`](../../qa/integration/research-capabilities/observations/manifest.json). Regenerate with `python3 -IB qa/integration/research-capabilities/observations/make.py --out DIR`.

| Case | Result |
| --- | --- |
| Pilot: prefix 0, 1; x(k+2) = x(k) versus x(k+2) = 2x(k) | They agree at 2 and 4, and predict 1 versus 2 at 3 and 1 versus 4 at 5. `q5` at cost 2 is chosen over `q3` at cost 7. |
| Menu restricted to indices 2 and 4 | `indistinguishable_on_menu`. |
| Observe 3 at index 5 | `no_survivor`; unexplained [5, 3]. |
| Observe 4 at index 5 | `single_survivor` b. |
| Seven terms 2, 6, 19, 45, 110, 282, 730 | Taps [−4, −2, 0, −2, 1] and [35, −3, 27, −15, 1] predict 1,860 and 2,091 at index 7. |
| Four one-state models A = −2, −1, 1, 2 | Index 1 gives four singletons and wins at cost 5. Index 2 gives two pairs at cost 1. |

Eight committed mutations are refused, with fresh digests: an omitted cheaper separator, a changed cost, a duplicate prediction row, a falsely unconditional forecast, a wrong prediction, a cost-first minimax choice, a hidden elimination and a missing seed.

## Operator words

The offline [word adapter](operator_words.py) accepts [finite rational models](examples/operator-words.json) with a shared alphabet. The empty word gives `c x`. The word `[0,1]` gives `c A₀ A₁ x`. The proposer applies the matrices to the initial column from the last letter backward. The [independent checker](../../verification/check_operator_words.py) applies the output row from left to right, reusing shared prefixes with the quotient checker's convention.

```sh
out=$(mktemp -d)
p=companions/discovery/examples/operator-words.json
cmd=companions/discovery/operator_words.py
python3 -IB "$cmd" propose "$p" --out "$out/evidence.json"
python3 -IB verification/check_operator_words.py "$p" "$out/evidence.json"
python3 -IB "$cmd" observe "$p" --word '[0,1]' --value 3 --out "$out/updated.json"
python3 -IB "$cmd" propose "$out/updated.json" --out "$out/updated-evidence.json"
```

The two noncommuting models agree on the free query. At cost 1/2, `[0,1]` precedes `[1,0]` lexicographically and predicts 1 versus 0. Observing 3 leaves no survivors. Evidence uses the same finite-menu contract as index queries, with word arrays in place of indices. Costs default to one. The checker recomputes the first mismatch in lexicographic order and applies the same cheapest-separator and minimax rules.

Use 2–64 models of dimension 1–24, 1–6 operators, 1–128 distinct menu words, at most 4,096 observations and at most 128 letters per word. Limits are 256 KiB for input, 1 MiB for evidence, 256 digits per rational component, 16,384 bits for arithmetic and 2,000,000 multiply-add slots before prefix reuse. A resource refusal leaves the model unresolved. The separate `--work` budget counts survivor predictions for query selection. Partial searches return `best_known` or `open`.

## Tests

- `python3 -IB -m unittest discover -s verification -p test_operator_words.py -v`
- `python3 -IB -m unittest discover -s verification -p test_recurrence_route.py -v`
- `python3 -IB -m unittest discover -s verification -p test_law_support.py -v`
- `python3 -IB -m unittest discover -s verification -p test_distinguish_models.py -v`
- `companions/mcp/tests/test_law_min_support.py` and `companions/mcp/tests/test_distinguish_models.py`.
