# C06 · Can both inequalities use the same arithmetic window?

The benchmark fixes a finite source and parameters before selecting the first admissible level in an arithmetic progression. The result is a conjunction on that level. Finding two unrelated witnesses cannot establish the conjunction. An open first attempt leaves later levels undecided.

## Arithmetic and the two energy calculations

Select the first level r with r³ strictly beyond the threshold and log(r²) ≥ n+2. The producer converts the onset and rounds up in the progression. The reviewer enumerates it. The bounded grammar admits 5 ≤ r ≤ 28. With Y=r², X=r³, a=log Y and K=ceil(a⁴), both receivers retain the exact integer level. The receipt stores an outward aperture interval in units of 10⁻¹².

For each prime power m=pᵏ, add log(p)/m to C and log p to B, starting with 1+γ and 0 respectively. Include the event at the left endpoint before integrating. Count a final event exactly once. On every cell set G(x)=x(C−log x)−B. Compute E and E₊ by integrating G² and max(G,0)² against dx/x². The positive moment in log coordinates is the square of max(G,0)/√x against d(log x).

The producer uses prime powers and the primitive x((D+1)²+1)+BD²−B²/x with D=C−log x. The reviewer factors integers and evaluates the expanded log-coordinate primitive on every unit interval. The two formulas are algebraically equivalent. The producer bounds interpolation error using G″=−1/x. The reviewer uses the maximum of G/x at x=B if interior. They share FLINT and a subdivision helper. At an unresolved sign, both enclose an integral between zero and the full upper bound. The fixed grid must agree before the proof passes.

## What the spectral test proves

The named synthetic operator has off-diagonal divided differences of ψ(i)=ρi, diagonal c+ρ, ρ≥0 and indices −K,…,K. Hence its quadratic form on the entire Euclidean space is

$$
Q(v)=c\|v\|^2+\rho\left|\sum_i v_i\right|^2.
$$

Reflection commutes with the operator. Even and odd dimensions are K+1 and K. The constant vector has eigenvalue c+ρ(2K+1) and the orthogonal complement has eigenvalue c. This single identity proves a bound for every vector on both channels and therefore their restrictions. No test-vector extrapolation, discretization error or dense allocation is needed. It bypasses the construction of the canonical source, trial transport, physical moment bases, pole neutrality and truncation estimates. The synthetic calculation supplies none of those certificates. A request to upgrade the claim to the canonical operator returns an open objective.

The C1 test uses δ=1/3. If [l,h] encloses E₊, verify nh ≤ Y^(1/3) and c ≥ −l/Y^(1/3) separately by exact cubing. A weaker lower estimate can leave C1 open. The [direct order-one Green calculation](GREEN.md) uses full E and covers the extra interval down to A. The S5 tests separately compare q and 1+q with X raised to 1/epsilon_den. A loose upper bound can miss either target without refuting the underlying inequality.

## Required controls

- With origin 5, stride 3 and X>125, the first hit is 8. At ε=1/8, n=1 and c=ρ=1 both branches succeed.
- Keep c=−1/50 fixed and vary only the strict threshold from 124 to 125. At 5 the C1 bound passes while the 1+q test remains open. At 8 the S5 tests pass while the C1 lower test remains open. Even relabelling the earlier parity proof fails review. Neither run establishes a combined witness.
- At levels 5 through 27 the two rounded energy intervals agree. At 28 they separate. Require the regenerated false full-energy receipt to fail at this level. Use the actual supplemental integral since A<Y.
- No hit up to the cap, missing canonical input, a weak estimate, and an invalid receipt have different meanings. No claim follows for all future levels.

Run from the comparison directory with `GREEN_STRESS=1 python -m unittest c06.tests c06.green_tests`. The [physical slice definitions](https://github.com/HMarcusWH/zeta-23-lean/blob/f2df1d937f1da73bd216174cf21344da90aeea81/Zeta23/OPICARound4/ArithmeticFrontier/MomentSlices.lean) and [S5 target](https://github.com/HMarcusWH/zeta-23-lean/blob/f2df1d937f1da73bd216174cf21344da90aeea81/Zeta23/Step4Compression/Native/S5/Targets.lean) define the stronger research context.
