# Certified analysis companion

Use Python 3.12 or later with the standard library for the examples below. Run the commands from this directory with its parent strategy companion in place.

[Supported requests](#supported-requests) · [Proof composition](#how-the-compositions-work) · [Verification scope](#verification-scope) · [Optional filter search](../../../docs/RESEARCH_METHODS.md#try-both-signs)

~~~text
python -B analysis_cli.py samples
python -B analysis_cli.py prove ../../../qa/analysis/samples/29-hidden-rank.goal.json fresh.json
python -B analysis_cli.py verify ../../../qa/analysis/samples/29-hidden-rank.goal.json fresh.json
python -B -m unittest discover
python -B qualify.py fresh-results
~~~

Outputs for proof construction must be new paths. Demo requests use named examples, and the checker accepts any valid caller-specified request within the corresponding rule's declared limits. Each result is derived on replay. The independent target file is required even when the certificate contains a digest. A successful CLI invocation exits zero. Rejection, unsupported requests and open construction attempts exit 2 with a reason. A conditional result always retains its assumptions. A spectral obstruction to positivity may leave a request for a positive proof open. Ask for inertia to get the signed classification.

Use the proof graph for source-to-spectrum, inertia-to-positivity and finite energy-to-moment deductions, including persistent proof reuse. [Proof graph and examples](GRAPH.md)

Qualification requires a new destination directory. It records the 35 sample replays and 216 independent rank comparisons in `samples.csv` and `rank.csv`. The six historical comparisons remain in `policies.csv`. The separate `policy-panel.csv` runs each late-coupling coefficient through all five general scheduling policies. It reports search work, cumulative admission work (`replay`), selected coefficients and stop reasons. Verified rows include canonical proof bytes and the work of a separate admission from serialized evidence (`fresh_admission`). These controls cover one fixture family and do not determine the default policy.

The [follow-up qualification](../../../verification/measurements/2026-12-27-followup/qualification.json) recorded 33 established and two conditional sample results. All 216 rank cases were checked separately. For the canonical Weil matrix, see the [cost of rebuilding the source](WEIL-SOURCE.md).

## Supported requests

| Input kind | Meaning of an accepted receipt | Implementation and scope |
|---|---|---|
| positive-real-filter | Exact finite optimum across the allowed signs or, with `--filter-bounds`, a certified interval | [Filter specification](../strategy/RESEARCH-METHODS.md), [optional LP search](../../../docs/RESEARCH_METHODS.md#try-both-signs) and [interval replay](../../../docs/RESEARCH_METHODS.md#replay-intervals-independently) |
| spectral-inertia | All endpoint, generic and exceptional inertias with algebraic root isolators and unsigned orders | [Exact univariate polynomial matrices](SPECTRAL.md) |
| spectral-complement | Full positive semidefiniteness from the squared joint operator budget | [Block criteria](SPECTRAL.md) |
| spectral-schur-germ | Pointwise range and canonical response or obstruction, plus Laurent orders and local series | [Rational germs](SPECTRAL.md) |
| spectral-sectors | Full interval inertia by verified common reducing sectors in a user-supplied rational metric | [Composition code](sectors.py) |
| spectral-auto | Full interval inertia with reducing sectors when available and direct fallback for the same pencil | [Route selection](routing.py) |
| uniform-positive | Semidefiniteness or strict positivity on a closed interval from at most 16 overlapping or touching verified cells | [Coverage and restriction](positivity.py) |
| delayed-jets | Sharp squared-norm lower bound and residual energy for damped exponential-polynomial signals | [Confluent Gram](LAPLACE.md) |
| causal-neumann | Exact source, finite Neumann trial, squared error bracket, direct solution check | [Exponential Volterra family](LAPLACE.md) |
| uncertain-jets | Primal and dual bounds on minimum energy over complex ellipsoidal measurement uncertainty | [Robust projection](LAPLACE.md) |
| signed-comb | Finite Fourier gap and signs or, for a feasibility query, a degree obstruction. Positive witnesses have a separate conditional lift. | [Mixed-sign comb](COMB.md) |
| reciprocal-ray | Exact cancellation or a strict sign and magnitude bound on a complete reciprocal ray | [Germ dominance](ray.py) |
| nested-compression | Squared error enclosure for successive coordinate compressions in a diagonal metric | [Shell calculation](nesting.py) |
| power-energy | Enclosure of generalized synthetic power energy for positive rational orders | [Energy conventions](WEIL.md) |
| literal-ramp-energy | Integrated positive-part literal arithmetic energy over whole integer-bounded windows through 125 | [Analytic estimates](RAMP.md) |
| literal-ramp-moment | Two-sided enclosure of the first literal positive-part moment under $dx/x^2$ on the same integer windows | [Analytic estimates](RAMP.md) |
| weil-direction | Conditional directional bounds on a canonical even or odd moment carrier with shared mode intervals | [Needed source channels](WEIL.md) |
| canonical-weil-source | Verified interval construction of all entries of the nine-dimensional canonical form at aperture 49/4 | [Source construction](WEIL-SOURCE.md) |
| trace-rank | Relative-weight trace inequality, optional verified positive span and exact optimum for the resulting aggregates | [Source inequality](RANKBOUND.md) |
| hidden-rank | Least rank from one-sided measurements, optionally under a positive-eigenvalue multiplicity constraint | [General solution](OPTIMALITY.md) |

The wrapper also accepts a top-level object with kind **all** and a **goals** list of 1–32 supported leaves. Each distinct canonical goal is checked once. Reordering targets changes the target digest. Unreferenced proofs and missing proofs fail replay. The response summary applies to the primary claims. A positive comb witness has a separate **lift** field for the conditional implication. File limits are 512 KiB per goal file and 4 MiB per evidence file. Floating JSON values, repeated object keys and oversized integers are rejected. Algebraic field coefficients for the comb are JSON integers. Other mathematical rationals use reduced strings. The finite Rust and Python proof-v1 verifiers remain available for their original languages. This optional analytical format uses its own bounded mathematical profiles within the discovery companion.

The [power-window audit](POWER-WINDOWS.md) and [modular pencil proposer](MODULAR-PENCIL.md) produce ordinary analytical evidence. For per-node checker identities and assumptions, use the [graph scope report](GRAPH.md#inspect-a-checked-claim).

## Affine matrix families

[AFFINE.md](AFFINE.md) describes `affine_family.py` and its independent checker. It proves H(t) + E − cI positive definite over a whole parameter box at every vertex, and is not one of the profiles above. The MCP tool is `affine_matrix_bound`.

## How the compositions work

**Automatic inertia.** The `spectral-auto` profile validates the original pencil and metric first. A sector search that stays open or exceeds the rational width budget on derived data can retry direct inertia on the same input. A checker rejection ends the attempt. The `prove` command records `route_attempts` by goal digest outside the proof. If both routes reach their width limits the result remains open and includes both attempts. Replay checks only the submitted route and never switches routes to rescue a failed proof.

**Reducing sectors.** For a symmetric pencil $H(t)$ and fixed SPD metric $G$, construct the coefficient operators $G^{-1}H_j$. The earlier strategy engine supplies a reducing basis $S$, its inverse and the underlying proof. Replay calls the earlier checker, then independently checks every $S^T H_j S$ for inter-sector leakage. Each block pencil gets an exact interval proof. The product of their characteristic polynomials gives the characteristic polynomial of the congruent form. The checker re-isolates the union of rank drops and replays the whole-domain classification. Congruence preserves inertia. The eigenvalues of the congruent matrix can differ from those of the input. Constant invertible congruences preserve the local orders of elementary divisors. Example 06 has two identical sectors and reuses one proof. The existing finite matrix limits apply, with at most six coefficient maps. A failure to find a proper rational sector decomposition leaves the request open.

**Restriction and cover.** The positive-profile input adds a boolean strict flag to the pencil data. Each cell proof binds the same coefficients to its own complete interval. Passing a larger interval suffices for its subinterval. Each successive cell must begin at or before the endpoint already reached and extend the cover. The classification includes singular points, both endpoints and intervening open cells. Direct replay on a single cell is the default. Integral and asymptotic claims have separate semantics.

**Nested residuals.** For $P_0=I\succeq P_1\succeq\cdots\succeq P_k$, let $E_j=P_{j-1}-P_j$, $\eta_j=\|E_jHP_{j-1}\|$. The profile removes scalar axes in ascending order from 1 through $k$ and retains axis 0. Its dual computation uses the weighted adjoint identity. For any unit vector, set $a_j=\|E_jx\|^2$ and $a_0=\|P_kx\|^2$. Telescope the quadratic error as $\sum_j\operatorname{Re}\langle E_jx,H(E_jx+2P_jx)\rangle$. Squaring and using Cauchy–Schwarz gives an upper bound $\sum_j\eta_j^2$ times

$$
\sum_j a_j(a_j+4\|P_jx\|^2)=2(1-a_0^2)-\sum_{j=1}^k a_j^2\le\frac{4k}{2k+1}.
$$

Take the supremum using self-adjointness. A supplied direction gives a Rayleigh lower bound. The tests attain both bounds for every supported shell count from 1 through 23. This extends to bounded self-adjoint operators with nested orthogonal projections by the same argument. With $P_m$ strongly decreasing and square-summable successive norms, applying the bound to a tail then passing to the strong limit gives error at most $\sqrt{2\sum_{j>m}\eta_j^2}$ from $P_mHP_m$ to $P_\infty HP_\infty$. The executable covers finite scalar shells, and the formal proof covers the scalar maximization step.

**Signed comb.** For $m=4$ or $8$, let $N=m^2$ and let $g$ be the integer `gap_steps` in $[m,N/2]$. Even Fourier eigenvectors with both off-integer signs and an open gap $|j|<g$ exist exactly when $g\le N/4$. The proposer constructs the largest gap once per spacing and reuses the weights for every smaller gap. The checker independently embeds $x=2\cos(2\pi/N)$ by $x=\zeta+\zeta^{-1}$ in $\mathbb Z[\zeta]/(\zeta^{N/2}+1)$, checks all Fourier equations and certifies signs by nested square-root intervals. Replay retains the 2048-bit per-coefficient limit.

Include `"query":"feasibility/1"` to obtain a checked `feasible` boolean. On a negative answer the checker reconstructs the distinct missing frequencies and compares their count with the polynomial degree bound. Requests without `query` still require an actual witness. The [finite gap derivation and CLI example](COMB.md) describe both modes.

Poisson summation on the cosets of $m\mathbb Z$ gives the global tempered lift $\nu=\sum_{j\in\mathbb Z}w_{j\bmod N}\delta_{j/m}$ with the $e^{-2\pi i x\xi}$ convention. Linear variation growth follows by counting sites. For radius $R=m/2$ and distance $d=1/m$ the positive off-lattice mass is bounded from below by summing certified positive sites. Apply $4d^2/(\pi^2R^2)$ times this mass using $\pi<22/7$ to obtain the displayed lower bound on the negative off-lattice sinc-squared pairing. The paired signs show why the vanishing result needs the sign hypothesis. The continuous conclusion is marked conditional on the Poisson and signed-gap laws. [Signed gap source](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICA/SignedHeatSeparator.lean) · [Poisson summation](https://candes.su.domains/teaching/math262/Lectures/Lecture05.pdf)

**Reciprocal rays.** Each row represents $c(i/z)^p\exp(i\omega/z)$, supplied as frequency, power, coefficient, in that order. On $z=i/x$ the expression becomes $cx^p e^{\omega x}$. Collect identical keys before choosing the lexicographically largest surviving frequency and power. Divide by its positive scale $x^P e^{\Omega x}$. For $x\ge X>0$ a smaller frequency contributes in absolute value at most $|c| k! X^{p-P-k}/(\Omega-\omega)^k$ for any $k\ge\max(0,p-P)$, by the exponential series. Use $k=0$ for a frequency tie. The certificate records a cutoff up to 65536 and orders up to 128. The verifier sums exact rational bounds and requires a strictly positive margin. A ray sign result does not count zeros elsewhere. [Zeta23 frequency source](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/OPICARound4/RegularCells/MeromorphicFrequencyIndependence.lean)

## Verification scope

A successful analytical replay checks the finite implementation of the relevant mathematics. Separate [analytical Lean proofs](formal/README.md) and [optimization Lean proofs](optimality-lean/README.md) cover specified general principles. The wire encoding, source-to-program correspondence and all domain-specific execution paths still require full formal refinement. Shared arithmetic, parsers and helper code can cause common-mode errors. Independent dense evaluations, altered evidence, mathematical derivations and the pinned sources supply different checks on the same claims.

### Refine a finite Weil bracket

Run from the repository root with two new output paths.

~~~sh
python3 -B companions/discovery/analysis/proof_graph.py refine \
  companions/discovery/analysis/examples/graph-weil.goal.json refined.proof.json \
  --export refined.goal.json
python3 -B companions/discovery/analysis/proof_graph.py verify refined.goal.json refined.proof.json
~~~

Refinement searches within the supplied bracket at its existing source precision.
The midpoint search only proposes endpoints. The original interval-matrix verifier
must accept the shifted LDL factor and upper Rayleigh witness against the refined
goal. If no narrower pair passes, the original pair is retained.
