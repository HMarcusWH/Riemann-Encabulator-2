# Analytic core

This optional, dependency-free Rust crate checks two finite inequalities with checked signed 128-bit rational arithmetic. Both calls are conditional on caller-established mathematical premises. This compact checker does not reconstruct source matrices or prove their analytic origin.

## Run

Build with **cargo build --release --locked --offline** and test with **cargo test --locked --offline** from this directory. Run the executable under the configured Cargo target directory. For example,

~~~text
analytic-core trace-rank 3 9 84 1 9
analytic-core psd-budget 5 3 2
~~~

The expected outputs are 3 and 1 respectively. The output on success is one decimal integer. An invalid input gives exit code 2 and **invalid-input** on standard error. Arithmetic capacity exhaustion gives exit code 3 and **arithmetic-limit**. Each refusal leaves the mathematical goal open.

All inputs are canonical signed decimal integer strings or reduced fractions with positive denominator exceeding one. The positive-index cap is an integer. Components and intermediate values must fit the range $[-(2^{127}-1),2^{127}-1]$. The implementation cross-cancels product factors and checks intermediate sums and products. Even an ultimately representable answer can encounter an oversized intermediate value.

## Mathematical premises

**trace-rank** accepts $a,b,F,p,\lambda$. For a positive semidefinite matrix $A$ and a Hermitian $B$ in the same orthonormal frame, these are their two exact traces, $\|A+B\|_F^2$, an integer upper bound on the positive index of $B$, and a chosen rational relative weight $\lambda\ge1$. The result for $F>0$ is

$$\max\left(0,\left\lceil\frac{(a+\lambda b)_+^2}{F}-p\lambda^2\right\rceil\right).$$

At $F=0$ the certified floor is zero. The Python profile computes the source moments, verifies the factor data and selects an optimal weight. This Rust checker evaluates the supplied weight only. It checks basic moment consistency, while realization of the full data remains a premise. The relative weight two case extends the scaling of a theorem of Anthropic by optimizing the common scale. See RANKBOUND.md in the Python analysis profile for the two-weight derivation and stronger interpretation under bounds. [Source theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean)

**psd-budget** accepts $\varepsilon,\eta,\gamma$ with $\varepsilon>0,\ 0\le\eta<\varepsilon,\ \gamma\ge0$. Supply a self-adjoint $H$, orthogonal $P$, a whole-complement norm bound $\|(I-P)H\|\le\eta$ and a lower bound $\gamma I$ on the core restriction of $H+\varepsilon I$. Output 1 suffices to infer $H+\varepsilon I\succeq0$. Output 0 is inconclusive. For $\gamma\ge2\varepsilon$ the scalar criterion holds. In the remaining range it is equivalent to $\eta^2\le\gamma(\varepsilon-\gamma/4)$. To see sufficiency, compress to the core and complement and write the off-diagonal and unshifted complement as $B,C$. The norm hypothesis gives $B^*B+C^2\preceq\eta^2 I$. For $g=\min(\gamma,2\varepsilon)>0$, completing $(C+gI/2)^2$ gives $B^*B\preceq g(\varepsilon I+C)$, then completing the core square gives positivity. If $g=0$ the criterion forces $\eta=0$, and both residual blocks vanish.

## Reference checks

Run **python -B cross_check.py PATH_TO_EXECUTABLE PATH_TO_ANALYSIS_DIRECTORY**. The second path identifies the folder containing rankbound.py. The script compares 48 deterministic rational matrix goals, 48 scalar threshold decisions and three refusal paths. The squared threshold reference is independent of the Rust budget expression. The Python and Rust versions share the mathematical rules. These checks are regression tests and provide no general executable refinement proof.
