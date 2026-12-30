# Analytic core

**Rust 2.0.0-alpha.13** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.13) and its [API reference](https://docs.rs/riemann-encabulator-2-analytic-core/2.0.0-alpha.13/analytic_core/).

The dependency-free `riemann-encabulator-2-analytic-core` crate provides two finite decisions and two conditional inequality checks. Import the library as `analytic_core` or run the `analytic-core` executable. The calculations use checked signed 128-bit rational arithmetic. The analytical Python companion separately checks source data and witnesses.

## Install the command

With Rust 1.100.1, run the example from the root of this checkout.

```sh
cargo +1.100.1 run --locked --manifest-path companions/analytic-core/Cargo.toml -- hidden-rank 1000000000 100 100 100 1/100
```

Install the executable from crates.io to run the same calculation.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.13" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

Expect `999900`. The [worked rank example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) gives the input assumptions and replays the separate proof.

## Check neighboring gaps in Rust

For a sibling application, put `riemann-encabulator-2-analytic-core = { path = "../Riemann-Encabulator-2/companions/analytic-core" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `analytic_core`.

```toml
riemann-encabulator-2-analytic-core = "=2.0.0-alpha.13"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use analytic_core::signed_comb_feasible;

fn main() {
    assert_eq!(signed_comb_feasible(8, 16), Ok(true));
    assert_eq!(signed_comb_feasible(8, 17), Ok(false));
    assert!(signed_comb_feasible(4, 3).is_err());
}
```

The first two calls decide feasibility within the finite signed-comb problem. The third gap is outside the input domain. A refusal leaves the mathematical question open.

## Run

To build the command from source, start with the [source checkout guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/GETTING_STARTED.md#install-from-a-local-checkout). Run these commands in `companions/analytic-core` with Rust 1.100.1.

~~~sh
cargo +1.100.1 test --locked --offline
cargo +1.100.1 run --quiet --release --locked --offline -- signed-comb 8 16
cargo +1.100.1 run --quiet --release --locked --offline -- signed-comb 8 17
~~~

The two runs print `1` and `0`. At inverse spacing 8, the largest feasible gap has 16 steps. To see the obstruction at 17, [construct and check a certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md#check-an-analytical-result) in the Python companion.

The examples below use the executable directly. With default Cargo settings, replace `analytic-core` by `./target/release/analytic-core` on Unix or `.\target\release\analytic-core.exe` on Windows.

~~~text
analytic-core trace-rank 3 9 84 1 9
analytic-core psd-budget 5 3 2
analytic-core signed-comb 8 16
analytic-core signed-comb 8 17
analytic-core hidden-rank 4 1 3 12 84
analytic-core hidden-rank 4 1 3 12 83
~~~

The expected outputs are `3`, `1`, `1`, `0`, `3` and `-1` in order. The output on success is one decimal integer. An invalid input gives exit code 2 and **invalid-input** on standard error. Arithmetic capacity exhaustion gives exit code 3 and **arithmetic-limit**. Each refusal leaves the mathematical goal open.

All inputs are canonical signed decimal integer strings or reduced fractions with positive denominator exceeding one. The positive-index cap is an integer. Components and intermediate values must fit the range $[-(2^{127}-1),2^{127}-1]$. The implementation cross-cancels product factors and checks intermediate sums and products. Even an ultimately representable answer can encounter an oversized intermediate value.

Use `analytic-core batch` for up to 128 requests, one per line with a 1,024-byte limit per line including its newline. The response has one integer or refusal name per line. A malformed individual request leaves later decisions independent. If the batch itself exceeds a limit the process stops with exit code 2. Discard partial output on a nonzero exit.

## Finite decisions

**signed-comb** takes the inverse spacing $m\in\{4,8\}$ and the integer gap $m\le g\le m^2/2$. The library call `signed_comb_feasible(m, g)` returns a boolean. The CLI writes 1 for existence of an even mixed-sign Fourier eigenvector in that finite profile, 0 for impossibility. For $N=m^2=4h$, the support forces a polynomial of degree at most $N-2g$ with $2g-1$ distinct roots. Thus $g\le h$. At equality use the coefficients of

$$z^h\prod_{r=0}^{h-1}(z^2-2\cos(2\pi r/N)z+1).$$

The same weights work for smaller gaps. The [complete derivation and independent coefficient checker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/COMB.md) specify the transform, signs and proof format. The Rust decision does not certify a continuous lift.

**hidden-rank** takes $n,p,a,T,F$ with integer $1\le n\le 10^9$ and $0\le p\le n$, and nonnegative budgets $a,F$. Over Hermitian pairs with $A\succeq 0$, $n_+(B)\le p$, $\operatorname{tr}A\le a$, $\operatorname{tr}(A+B)\ge T$ and $\|A+B\|_F^2\le F$, the library call `minimum_rank` returns `Some(r)` for the least attainable rank of $A$ and `None` if no pair meets the constraints. The CLI maps infeasibility to $-1$. There is no eigenvalue multiplicity constraint in this native operation.

Write $t=\max(T,0)$. At rank capacity $0\le r\le n-p$ minimize $x^2/r+(t-x)^2/p$ over $0\le x\le\min(a,t)$. An empty block can carry only zero trace. The nonempty optimum splits at $x=\min(a,tr/(r+p))$. As capacity increases, feasible splits remain feasible and their energy cannot increase. A binary search therefore needs at most 31 probes. The zero-trace case needs none. See the [matrix argument and opposing witnesses](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/OPTIMALITY.md).

## Mathematical premises

**trace-rank** accepts $a,b,F,p,\lambda$. For a positive semidefinite matrix $A$ and a Hermitian $B$ in the same orthonormal frame, these are their two exact traces, $\|A+B\|_F^2$, an integer upper bound on the positive index of $B$, and a chosen rational relative weight $\lambda\ge1$. The result for $F>0$ is

$$\max\left(0,\left\lceil\frac{(a+\lambda b)_+^2}{F}-p\lambda^2\right\rceil\right).$$

At $F=0$ the certified floor is zero. The Python profile computes the source moments, verifies the factor data and selects an optimal weight. This Rust checker evaluates the supplied weight only. It checks basic moment consistency, while realization of the full data remains a premise. The relative weight two case extends the scaling of a theorem of Anthropic by optimizing the common scale. See RANKBOUND.md in the Python analysis profile for the two-weight derivation and stronger interpretation under bounds. [Source theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean)

**psd-budget** accepts $\varepsilon,\eta,\gamma$ with $\varepsilon>0,\ 0\le\eta<\varepsilon,\ \gamma\ge0$. Supply a self-adjoint $H$, orthogonal $P$, a whole-complement norm bound $\|(I-P)H\|\le\eta$ and a lower bound $\gamma I$ on the core restriction of $H+\varepsilon I$. Output 1 suffices to infer $H+\varepsilon I\succeq0$. Output 0 is inconclusive. For $\gamma\ge2\varepsilon$ the scalar criterion holds. In the remaining range it is equivalent to $\eta^2\le\gamma(\varepsilon-\gamma/4)$. To see sufficiency, compress to the core and complement and write the off-diagonal and unshifted complement as $B,C$. The norm hypothesis gives $B^*B+C^2\preceq\eta^2 I$. For $g=\min(\gamma,2\varepsilon)>0$, completing $(C+gI/2)^2$ gives $B^*B\preceq g(\varepsilon I+C)$, then completing the core square gives positivity. If $g=0$ the criterion forces $\eta=0$, and both residual blocks vanish.

## Reference checks

From `companions/analytic-core`, build the executable and compare its output with the Python references in the checkout. On Windows append `.exe` to the executable path.

```sh
cargo +1.100.1 build --release --locked --offline --target-dir target
python -B cross_check.py target/release/analytic-core ../discovery/analysis --compare-individual
```

The script checks 30 Fourier decisions, 90 hidden-rank decisions, 48 deterministic rational matrix goals, 48 scalar threshold decisions, 27 wide comparisons and typed refusal paths. With `--compare-individual` it also compares the 216 primary responses with separate invocations. The squared threshold reference is independent of the Rust budget expression. The Python and Rust versions share the mathematical rules. These checks are regression tests and provide no general executable refinement proof.
