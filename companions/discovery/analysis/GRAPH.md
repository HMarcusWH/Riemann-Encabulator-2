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

The checker reconstructs $M-(a+\delta)I=LDL^{\mathsf T}$ with unit lower triangular $L$ and all diagonal entries of $D$ strictly positive. This proves $\lambda_{\min}(H)>a$. It verifies a separate nonzero rational vector whose interval upper Rayleigh bound is strictly below $b$, proving $\lambda_{\min}(H)<b$. Every operation after the source enclosure uses exact rationals. A request requires both strict witnesses. [Source construction and error bounds](WEIL-SOURCE.md)

The portable action exports the rational shifted-midpoint positive-definiteness goal and a candidate in proof-v1 form. Replay the exported files with the Python or Node verifier. The graph checks that the rational matrix is the right one before it generates the files. The portable checker's proposition concerns the rational matrix. The full graph also includes source generation and the separate strict upper witness.

The upper-witness proposer can pivot by exact symmetric congruence when a diagonal pivot vanishes. A positive pivot reduces to its Schur complement. If all diagonals vanish, any nonzero off-diagonal entry gives a negative direction by an appropriate sum or difference of two basis vectors. The proposer can also search the unshifted midpoint relative to the requested upper bound and check its candidate against each entry interval. The bound is accepted only with an exact interval Rayleigh check. The default lower-bound criterion uses the largest row-radius sum. If the first two upper directions fail, the proposer can try the corner maximizing the last direction. Each new direction still has to pass the entire interval check. [Classical symmetric indefinite pivoting](https://nhigham.com/wp-content/uploads/2022/11/high97d.pdf)

To request smaller lower factors, set the bracket parameter `"factorization": "reversal-ldl/1"`. The checker verifies reversal symmetry of the shifted midpoint and reconstructs both blocks under the invertible basis of pairwise sums and differences of reflected coordinate vectors. The middle coordinate belongs to the even block. The ordinary dense proof remains available.

To use each row radius individually, set `"uncertainty": "row-diagonal/1"`. The same symmetric-radius inequality bounds the form error above by $\sum_i r_i x_i^2$, where $r_i$ is the sum of radii on row $i$. The lower proof uses $M-aI-\operatorname{diag}(r)$, and the portable target binds that exact rational matrix. You can combine both options when the row-diagonal shift preserves reversal symmetry.

~~~text
python -B companions/discovery/analysis/proof_graph.py portable companions/discovery/analysis/examples/graph-weil.goal.json weil.proof.json --export portable --slack 1/1000000000000000000000000000000000
python -B verification/check_proof_v1.py portable/matrix.proof.json portable/matrix.goal.json
node companions/proof-runtime/cli.mjs admit portable/matrix.proof.json portable/matrix.goal.json
~~~

## Tight bounds for the same source

The [sharp bracket](examples/graph-weil-sharp.goal.json) requests `"uncertainty": "adaptive-box/1"`. Use these commands from the repository root with fresh output paths. The portable slack is $10^{-72}$.

~~~sh
analysis=companions/discovery/analysis
goal="$analysis/examples/graph-weil-sharp.goal.json"
python -B "$analysis/proof_graph.py" prove "$goal" sharp.proof.json
python -B "$analysis/proof_graph.py" verify "$goal" sharp.proof.json
python -B "$analysis/proof_graph.py" portable "$goal" sharp.proof.json --export sharp-child --slack "1/1$(printf '%072d' 0)"
python -B verification/check_proof_v1.py sharp-child/matrix.proof.json sharp-child/matrix.goal.json
node companions/proof-runtime/cli.mjs admit sharp-child/matrix.proof.json sharp-child/matrix.goal.json
~~~

Both `weil-spectrum-bracket` and `weil-spectrum-lower` accept the following additional policies. Omit `factorization` with these policies. The checker recomputes positive leading minors by fraction-free elimination and checks each division. The old dense, reversal and row-diagonal forms keep their existing evidence formats.

| Uncertainty | Proposal and replay |
|---|---|
| `weighted-diagonal/1` | Propose equal weights, then round the absolute coordinates of one small-pivot direction at up to five scales. Replay needs only the supplied positive integer weights and the source. |
| `sign-corners/1` | Generate all $2^{n-1}$ sign cases internally. A failed case precludes a strict uniform lower bound over the independent box. |
| `adaptive-box/1` | Try weights first. If the midpoint passes and no weight proposal succeeds, use sign enumeration. The checker independently verifies the selected method. |

A box proof has a `transport` object with a `method` field. Weighted proofs include `weights`, a list of exactly one positive 64-bit unsigned integer per row, each written as a decimal string without leading zeros. Sign proofs carry no caller-defined sign list. Brackets still require a separate `vector` for the strict upper Rayleigh bound. The result names the method and reports the verified weights or number of sign cases. The matrix bound applies to 1–9 rows. The new lower transports require at most 512 bits for each endpoint numerator, the lower threshold numerator and the common denominator of these entries and the lower threshold. Graphs continue to use only the registered nine-coordinate source.

A weighted child exports the exact rational shifted matrix with the checked diagonal penalties in the original coordinates. Its rounded factor uses a 320-bit binary scale. Export checks the strict residual and proof-v1 scalar limits. Sign enumeration needs several independent checks and cannot be exported as a single portable matrix. [Derivations, sharpness and a case requiring enumeration](WEIL-SOURCE.md#tight-independent-box-bounds)

## Other compositions

| Edge | Required parents | Verified conclusion |
|---|---|---|
| weil-spectrum-bracket | Canonical Weil source at the registered aperture | Strict lower and upper bounds on the complete centered matrix spectrum floor |
| weil-spectrum-lower | Canonical Weil source at the registered aperture | Strict lower bound on the centered matrix spectrum floor |
| weil-spectrum-upper | Canonical Weil source at the registered aperture | Strict upper bound on the centered matrix spectrum floor |
| canonical-weil-direction | Canonical Weil source at the registered aperture | Strict sign of the interval Rayleigh quotient on the supplied rational vector |
| inertia-to-positivity | Direct, reducing-sector or automatically routed inertia | Positivity on the requested covered interval, with exact comparisons against checked algebraic transitions |
| positive-weil-direction | Checked positive directional enclosure | The supplied direction has positive form value under the same channel hypotheses |
| join-literal-energy | Adjacent certified literal quadratic energy windows from the same source | Sum enclosure on the combined closed window |
| compare-literal-energy | Literal energy and a checked signed-window solver result at the same level from 2 through 5 | Containment in the full native interval with the cofinal obligations still explicit |
| energy-to-literal-moment | Literal quadratic energy enclosure | Strict first positive-part moment bound under $dx/x^2$ on the caller's contained interval |

The MCP guide `graph:compare-literal-energy` loads [the level 3 example](../examples/compare-literal-energy.json). The rule binds the literal source and revision, level, full quantity and window $[L^2,L^3]$. It checks the signed-window evidence and compares the literal interval against the native full enclosure divided by one million. The signed-pair contribution and diagonal remain separate. The result retains the cofinal one-sided cross bound, S5 transport and both-parity C1 comparison as open source obligations.

An energy-to-moment certificate uses Cauchy-Schwarz. If the quadratic energy upper bound is $U$ on the parent interval and $[l,r]$ is contained, the first moment squared is at most $U(1/l-1/r)$. The requested positive bound $q$ is accepted only if the latter expression is strictly below $q^2$. The [moment example](examples/graph-moment.goal.json) uses the complete $[25,125]$ window via two pieces. When both endpoints are integers, the [literal ramp moment profile](RAMP.md) can also certify a two-sided enclosure directly.

The [positivity example](examples/graph-positivity.goal.json) exercises direct fallback for a pencil without a common reducing frame. Inside a checked one-root isolator a square-free rank factor that vanishes there has opposite signs on either side of the root. When a requested rational endpoint lies inside that box, exact evaluation determines its order relative to the transition, including equality. The edge reuses the already checked rank polynomials. If exact comparison exceeds the arithmetic budget, it requires positivity on every possibly intersecting stratum. For example, an isolator $[181/128,1449/1024]$ for $\sqrt{2}$ suffices to certify strict positivity of $\operatorname{diag}(t^2-2,1)$ on $[14143/10000,2]$. [Exact algebraic root representation](https://who.paris.inria.fr/Elias.Tsigaridas/files/emt-lncs-2006.pdf)

## Inspect a checked claim

Run `python3 -B proof_graph.py scope PLAN PROOF` here with the same files accepted by `verify`. This command independently replays the proof. It reports the original result, each node’s request, statement, proof and claim digests, its ordered parent identities, and the hashes of its unresolved premises. The top-level result includes the full inherited premises. The rules table identifies the active checker sources and runtime fingerprint. The report hashes machine-specific settings without exporting their values.

Scope reports require an audited dependency closure. They refuse a stale manifest even when ordinary replay can proceed. A report describes the exact finite execution and its premises. It cannot establish an external paper claim, a Lean theorem or a nested conditional lift. Supply the original plan and proof for independent replay.

## Evidence and reuse

Each plan contains an ordered list of uniquely named nodes and one target. A leaf has a complete independent goal. An edge declares its registered name, ordered parents, and parameters. The verifier checks earlier edges, domain containment, exact parent types and complete reachability. It derives the subject, conclusion, parent provenance and explicit unresolved assumptions. Conditional premises from a leaf are preserved by any consuming edge. For example, a positive result using supplied canonical direction channels remains conditional. The finite signed-comb result and its separate infinite lift retain the scope recorded by the underlying profile.

The optional local cache stores evidence candidates. Each address binds the rule and exact parameters, previously replayed dependency identities, and fingerprints for the Python interpreter and checker sources. Hits always replay against current targets. Altered or stale entries cannot admit a conclusion. A change to a dependent result or checker fingerprint selects a new address. Separate processes can use the same path. A cache miss or rejected candidate starts a new proposal. The caller manages cache retention.

The [source dependency manifest](checker_dependencies.json) lists the transitive Python files for each rule. The cache uses that scope after checking the closure, module origins, and reviewed dispatch and runtime boundaries. Deferred and relative imports participate in the audit. Python settings bind every address, and the canonical source address also binds its pin, formula, aperture, and arithmetic scale. An unknown dependency or a stale manifest uses a broad source fingerprint. Run `python -B checker_dependencies.py --check` from this directory to verify the manifest. The same command without `--check` emits the current closure for review when checker routing or runtime boundaries change.

Use `prove-batch` or `verify-batch` with a JSON array of 1–32 graph plans in place of a single plan. The proof file is an array of individually replayable graph proofs in the same order. The batch independently rebuilds the registered canonical source at most once and checks each supplied source transcript against that immutable value. The report lists results in request order and gives the actual `source_rebuilds` count. Proposal reports also include `cache_replayed` for evidence cache hits. Apply the lower bracket parameters to `weil-spectrum-lower` by omitting `upper`. The sole parameter for `weil-spectrum-upper` is `upper`. For `canonical-weil-direction`, pass `vector` and strict `sign` (`positive` or `negative`). Replay computes both Rayleigh endpoints from the canonical matrix.

Within one proposal batch, different plans can also reuse freshly proposed nodes. The key binds the rule, typed input and ordered parent claims, including their premises and evidence. A copied proposal still passes through the verifier for its own node. The `shared_proposals` count excludes complete-plan copies, persistent cache hits and the dedicated source rebuild. Every emitted receipt consumes its full serialized byte allowance.

Within one proposal batch, an exact repeat of a plan reuses a separately copied proof and result. This reuse does not count as a persistent cache replay. Verification checks each submitted proof independently, including duplicate positions. Every output position counts toward the batch evidence limit.

The graph checks at most 64 nodes of depth at most 16. The existing input and evidence byte budgets apply to each request and to the batch as a whole. The local mathematical verifier can leave a goal open. A successfully replayed conditional result carries its assumptions in the response.

The Lean composition proof formalizes the acyclic, conditional soundness principle inspired by PermanssonLean. A separate Lean proof establishes the row-radius error estimate and strict lower transfer from authenticated entry intervals. Formal refinement of the Python source evaluator and the cofinal positivity argument remain open. The exact finite test covers aperture $49/4$. [Composition](composition-lean/README.md) · [Source transport](composition-lean/source-transfer/README.md) · [PermanssonLean pipeline soundness](https://github.com/HMarcusWH/PermanssonLean/blob/5d15113348be61000e2bf764a3eaf1fd88c10099/PermanssonResearch/Composition/PipelineSoundness.lean) · [Zeta23 composition](https://github.com/HMarcusWH/zeta-23-lean/tree/f6471f0e2027e2aaaca1315e0768826ee01e5840/research/RHRC/integration/opica_composition)
