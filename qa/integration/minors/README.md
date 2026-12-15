# Rational minors with two error budgets

Use the [Python source module](../../../companions/discovery/analysis/minor_errors.py) on a specified rational matrix after fixing the row and column selections. The arithmetic motivation is Theorem 2.1 and Lemma 9.2 of *Arithmetic tensor geometry*. The finite algorithm below checks mixed determinants on the selected minor. The per-row and per-column divisor tests are refinements for rational inputs.

Run the example in `companions/discovery/analysis` with Python 3.12.

```python
from minor_errors import analyze_cut, verify_cut

goal = {
    "field": "Q", "rows": [0, 1], "columns": [0, 1],
    "modulus": 4, "maxErrorSquared": "5/64",
    "Y": [["1", "0"], ["0", "1"]],
    "Z": [["-13/4", "0"], ["0", "7/8"]],
    "G": [["4", "0"], ["0", "0"]],
    "E": [["1/4", "0"], ["0", "1/8"]]
}
report = analyze_cut(goal)
print(report["row"]["factor"], report["uniform"]["factor"])  # 32 64
print(verify_cut(goal, report))                                # True
print(verify_cut(dict(goal, rows=[1, 0]), report))             # False
```

All rational literals are reduced strings. The source rectangle has at most 24 rows and 24 columns. The selected square minor has order 1 through 6. The verifier checks the decomposition Y = Z + G + E on the selected entries. The entries of G must be integer multiples of the modulus. The sum of squares of E must fit the supplied budget. The selected matrix B = Z + G must be nonsingular.

The mixed expansion chooses either Z or G in each row. If rank Z is at most r, only terms with at most r rows of Z survive. Multiplying row i by its denominator clearer dᵢ makes each row selected from G divisible by the modulus times dᵢ. The gcd across surviving choices, divided by the product of the clearers, yields a spacing for the determinant of B. Only a spacing strictly above the Frobenius upper bound can exclude that rank. The module compares this bound using squared rational quantities, checks the column expansion as well, and reports what a uniform denominator would have achieved.

## Dyadic substitutions

Call `dyadic_window(z=2, b=2, units=1, low_cap=1, high_cap=1, terms=terms)` with a finite list of dictionaries. Each dictionary has an integer `exponent`, a rational dyadic `coefficient` and two nonnegative integer multiplicities `low` and `high`. A coefficient incorporates the contraction weight for that output coordinate.

The example window is [−6, 2). A term with exponent 2 and coefficient 1 contributes 4 to the discarded high part. Changing its coefficient to 1/2 causes loss of divisibility and fails verification. Only for terms inside the window do excess multiplicities trigger discards, first low and then high. The sum of absolute low contributions must be at most 1/4. Use `verify_window(goal, report)` to check a supplied report against the complete original input. The supplied terms must already describe one expanded scalar substitution. Every other pin, step and template needs its own evidence.

## Regression scope

Run `python3 -B qa/integration/minors/reference.py` from the repository root. It tests 360 chains, three losses from uniform denominator clearing, and three local-unit counterexamples. These cases distinguish divisibility at a selected prime from integer divisibility. They give no asymptotic rank conclusion.
