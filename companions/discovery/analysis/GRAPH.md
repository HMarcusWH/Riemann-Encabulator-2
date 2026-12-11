# Analytical proof graphs

A graph specifies a mathematical target and its proposed dependency structure. Supply the graph separately from the evidence. The graph verifier reads both, replays the original analytical contracts at the leaves, applies fixed typed rules, and derives the root conclusion. The existing analytical, strategy, and portable proof formats have their own entry points.

## Reproduce the full canonical matrix check

From the repository root with Python 3.12:

~~~text
python -B companions/discovery/analysis/proof_graph.py prove companions/discovery/analysis/examples/graph-weil.goal.json weil.proof.json --cache graph-cache
python -B companions/discovery/analysis/proof_graph.py verify companions/discovery/analysis/examples/graph-weil.goal.json weil.proof.json
python -B verification/check_analysis_graph.py
~~~

The last command also requires Node.js. The first command requires a fresh proof output path. The source leaf fixes aperture $49/4$, orders the nine coordinates from $-4$ through $4$, and independently regenerates the canonical formula channels and entry intervals. The root accepts only a strict bracket for the original finite real symmetric form in these Euclidean coordinates.

Let $M$ be the exact rational midpoint and $\delta$ the largest sum of entry radii by row. For any enclosed symmetric $H$, the inequalities $2|x_i x_j|\le x_i^2+x_j^2$ and symmetry of the radii give

$$
\left|x^{\mathsf T}(H-M)x\right|\le \delta \|x\|_2^2.
$$

The checker reconstructs $M-(a+\delta)I=LDL^{\mathsf T}$ with unit lower triangular $L$ and all diagonal entries of $D$ strictly positive. This proves $\lambda_{\min}(H)>a$. It verifies a separate nonzero rational vector whose interval upper Rayleigh bound is strictly below $b$, proving $\lambda_{\min}(H)<b$. Every operation after the source enclosure uses exact rationals. A candidate factorization that encounters a zero pivot or fails to give both strict witnesses leaves that request open. [Source construction and error bounds](WEIL-SOURCE.md)

The portable action exports the rational shifted-midpoint positive-definiteness goal and a candidate in proof-v1 form. Replay the exported files with the Python or Node verifier. The graph checks that the rational matrix is the right one before it generates the files. The portable checker's proposition concerns the rational matrix. The full graph also includes source generation and the separate strict upper witness.

~~~text
python -B companions/discovery/analysis/proof_graph.py portable companions/discovery/analysis/examples/graph-weil.goal.json weil.proof.json --export portable --slack 1/1000000000000000000000000000000000
python -B verification/check_proof_v1.py portable/matrix.proof.json portable/matrix.goal.json
node companions/proof-runtime/cli.mjs admit portable/matrix.proof.json portable/matrix.goal.json
~~~

## Other compositions

| Edge | Required parents | Verified conclusion |
|---|---|---|
| weil-spectrum-bracket | Canonical Weil source at the registered aperture | Strict lower and upper bounds on the complete centered matrix spectrum floor |
| inertia-to-positivity | Direct, reducing-sector or automatically routed inertia | Positivity on the requested covered interval. When a boundary overlaps an unresolved isolator, the rule requires positivity on every possibly intersecting stratum |
| positive-weil-direction | Checked positive directional enclosure | The supplied direction has positive form value under the same channel hypotheses |
| join-literal-energy | Adjacent certified literal quadratic energy windows from the same source | Sum enclosure on the combined closed window |
| energy-to-literal-moment | Literal quadratic energy enclosure | Strict first positive-part moment bound under $dx/x^2$ on the caller's contained interval |

An energy-to-moment certificate uses Cauchy–Schwarz. If the quadratic energy upper bound is $U$ on the parent interval and $[l,r]$ is contained, the first moment squared is at most $U(1/l-1/r)$. The requested positive bound $q$ is accepted only if the latter expression is strictly below $q^2$. The [moment example](examples/graph-moment.goal.json) uses the complete $[25,125]$ window via two pieces. The [positivity example](examples/graph-positivity.goal.json) exercises direct fallback for a pencil without a common reducing frame.

## Evidence and reuse

Each plan contains an ordered list of uniquely named nodes and one target. A leaf has a complete independent goal. An edge declares its registered name, ordered parents, and parameters. The verifier checks earlier edges, domain containment, exact parent types and complete reachability. It derives the subject, conclusion, parent provenance and explicit unresolved assumptions. Conditional premises from a leaf are preserved by any consuming edge. For example, a positive result using supplied canonical direction channels remains conditional. The finite signed-comb result and its separate infinite lift retain the scope recorded by the underlying profile.

The optional local cache stores evidence candidates. Each address binds the rule and exact parameters, previously replayed dependency identities, and fingerprints for the Python interpreter and checker sources. Hits always replay against current targets. Altered or stale entries cannot admit a conclusion. A change to a dependent result or checker fingerprint selects a new address. Separate processes can use the same path. A cache miss or rejected candidate starts a new proposal. The caller manages cache retention.

The graph checks at most 64 nodes of depth at most 16. The existing input and evidence byte budgets apply. There are five registered rule types. The local mathematical verifier can still leave an admissible goal unresolved. A successfully replayed conditional result carries its assumptions in the response.

The Lean composition proof formalizes the acyclic, conditional soundness principle inspired by PermanssonLean. A separate Lean proof establishes the row-radius error estimate and strict lower transfer from authenticated entry intervals. Formal refinement of the Python source evaluator and the cofinal positivity argument remain open. The exact finite test covers aperture $49/4$. [Composition](composition-lean/README.md) · [Source transport](composition-lean/source-transfer/README.md) · [PermanssonLean pipeline soundness](https://github.com/HMarcusWH/PermanssonLean/blob/5d15113348be61000e2bf764a3eaf1fd88c10099/PermanssonResearch/Composition/PipelineSoundness.lean) · [Zeta23 composition](https://github.com/HMarcusWH/zeta-23-lean/tree/f6471f0e2027e2aaaca1315e0768826ee01e5840/research/RHRC/integration/opica_composition)
