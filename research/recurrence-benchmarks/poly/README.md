# When the recurrence coefficients depend on the index

For a sequence with a short, fixed linear recurrence and clean data, use ordinary Hankel or Berlekamp–Massey. For sequences such as factorials, try a first-order polynomial relation. If you already expect a low-degree rational ratio, direct interpolation also works and was faster here.

## Example you can check by hand

Give each fitter the values of n! from 0! through 31!. Full scalar Hankel and exact rational BM both fit the entire prefix and return order-16 rules. Their first prediction is short by exactly (16!)².

| Method | Prediction for 32! |
|---|---:|
| Full scalar Hankel and rational BM | 263130836495930393469822959616000000 |
| Rust sequence search and direct ratio interpolation | 263130836933693530167218012160000000 |
| Actual 32! | 263130836933693530167218012160000000 |

The Rust search returned `[-1,-1,1,0]`, encoding $-(1+n)a_n+a_{n+1}=0$. Both ratio methods predicted all 48 remaining terms. To verify the relation for every nonnegative index, the separate checker used the supplied factorial law. The finite prefix alone does not determine an infinite sequence.

## Results

At commit `dc1c65393cf2e6f25d27aaace2162cd1d4782001`, every fitter received the same 32 integers for each case. Success requires exact forecasts through index 79 with no corrections or feedback. The two constant-coefficient methods fit every prefix and agreed on the first new value in every case. They failed on that value every time.

| Method | Archived successes | Archived median fit (ms) | New successes | New median fit (ms) | New median fit + decision (ms) |
|---|---:|---:|---:|---:|---:|
| Rust sequence search | 7/7 | 1.385 | 100/100 | 2.127 | 2.316 |
| Rust full scalar Hankel | 0/7 | 0.935 | 0/100 | 2.411 | 2.477 |
| Python rational BM | 0/7 | 1.291 | 0/100 | 2.274 | 2.340 |
| Direct SymPy ratio interpolation | 7/7 | 0.545 | 100/100 | 0.634 | 0.805 |

The archived panel includes every ratio task in `research/theorems/data/private.json`. These cover factorials, squared factorials, perfect matchings, central binomial coefficients, their squares, Catalan numbers and three-way multinomial coefficients.

The 100 new cases are 25 shifts of each of four deliberately selected families. With $B_k=\binom{2k}{k}$, $C_k=B_k/(k+1)$ and $1\le r\le25$, these are $(n+r)!/r!$, $B_{n+r}$, $C_{n+r}^2$ and $B_{n+r}^3$. All 107 training prefixes are distinct. Nearby shifts are closely related and often overlap. These are targeted examples of model selection, with no estimate of success on arbitrary unseen problems.

## What was measured

- This benchmark driver calls the existing research code. The Rust executable is `research/accumulation/engine`. Its `seq` search first tries constant lags 1–8, then relations $P(n)a_n+Q(n)a_{n+1}=0$ of degree at most three in each polynomial. It requires a positive constant term and nonnegative coefficients for $Q$. The driver checks that the source from `kernel` through `fit` matches the theorem lab. The comparison uses the `single` arm. The engine's `machine` branch with `wide=true` computes the full 16-by-17 scalar Hankel kernel.
- The other methods are exact BM in `research/theorems/conventional.py` and an independent direct control in `run.py`. The latter tries degrees 0–3, solves a rational nullspace problem on the first $2d+1$ transitions and checks the remaining training transitions. It knows to try first-order ratios immediately.
- Only the prefix reaches each fitter. After search, the driver separately computes free-running forecasts. The decision stage checks exact residuals on the 80 terms until the first failure. Successful candidates then receive the supplied law $q(n)a_{n+1}=p(n)a_n$. The theorem lab's `score.construct` builds a witness and `verify.check` independently checks the law against the samples, positive denominators and the polynomial identity $Pq+Qp=0$. This proves equivalence under the supplied model for every nonnegative index. All 214 certificates passed and changing the left product to zero led to rejection in all 214 trials.
- This experiment combines research interfaces outside the repository. It makes no claim of automatic routing through the default screened policy, a published crate endpoint, a Lean proof or general higher-order holonomic discovery.
- Linux, CPU 4 on a shared AMD EPYC 9V74, Python 3.12.16, SymPy 1.14.0, Rust 1.85.1 release. Each case used four fit trials and four decision trials in rotated order after an untimed warmup. Fit time includes serialization to and from a persistent Rust process for both Rust methods. The Python methods run in process. Timing excludes startup, free-running forecast diagnostics and corruption tests. Combined time is the median of paired fit and decision durations for each case, then the median across cases. Failure stops early, while success includes full verification. Treat these small wall times as illustrative. The outcome is primarily a difference in applicable model classes.

## Why no constant order can fix these examples

This mathematical argument is separate from the benchmark checker. Suppose a nonzero constant-coefficient relation $\sum_{j=0}^d c_j a_{n+j}=0$ holds eventually with $c_d\ne0$. All tested sequences are positive. Writing $R(n)=a_{n+1}/a_n$ and dividing by $a_n$ gives

$$
\sum_{j=0}^d c_j\prod_{k=0}^{j-1}R(n+k)=0.
$$

The rational function vanishes at infinitely many integers, so it must be identically zero. For factorials $R(n)=n+1$, the final term is the only one of degree $d$. The same contradiction works whenever $R$ is a polynomial of positive degree, including the other factorial and matching examples.

For the other families the ratio has a single integral pole at $-b$ and no integral numerator zero. The unshifted ratios are $(4n+2)/(n+1)$, $(4n+2)/(n+2)$ and $(27n^2+27n+6)/(n+1)^2$, with positive powers and integer shifts preserving this property. For $d\ge1$ the final product has a pole at $-b-(d-1)$ while every shorter product is regular there. This is impossible in a zero identity. The case $d=0$ contradicts positivity immediately.

This rules out an eventual fixed finite-order homogeneous scalar recurrence with constant coefficients for the specified infinite families. More general structured matrices, transformations or polynomial-coefficient methods remain possible.

## Reproduce

From this directory, set `CHECKOUT` to a clean local checkout at the pinned commit. The audit requires Python only. To time a new run, install SymPy 1.14.0 in the active environment and build the research executable. Substitute an available CPU on other Linux hosts.

```bash
python -IB audit.py "$CHECKOUT"
cargo build --locked --release --manifest-path "$CHECKOUT/research/accumulation/engine/Cargo.toml" --target-dir "$PWD/target"
export ACC_BIN="$PWD/target/release/accumulate"
taskset -c 4 python -IB run.py "$CHECKOUT" fresh
python -IB audit.py "$CHECKOUT" fresh
```

The output path for a timed run must be new. The supplied `results/` contains exact cases and reference laws in `inputs.json.gz`, answers, first forecasts, proofs and individual timings in `predictions.json.gz`, per-case medians in `cases.csv` and grouped metrics in `summary.json`. The audit recomputes forecasts, certificate replays, corruption checks, first failures and timing summaries from these files.
