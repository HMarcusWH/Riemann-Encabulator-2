# Plan for issue #48: full-size exact linear algebra and algebraic domains

22 December 2026 · Plan for [issue #48](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/48) · Engine at `4cdfa5e` (main after #47) · Brief at [beilinson-soule-encabulator@dbffa03](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/dbffa0333376fbe249b0eed0bae8faf53ffda1e7/roadmap/ENCABULATOR-GAPS.md)

**Status: proposal.** Nothing here is built yet. [§7](#7-decisions-and-recommendations) recommends an option for each of six open decisions. The rest of the plan assumes those recommendations.

## Summary

- **Start with what already works.** The core certifies every pilot matrix today. The first milestone (M1) does three things:
  - exposes those routines without the 24×24 cap, through a command-line tool and stateless MCP tools;
  - adds the one-call gap computation;
  - lifts the proof-v1 size limit for linear rules.

  That clears both P0 linear-algebra requests (G1, G2).
- **Split the work by generality.**
  - General mathematics goes into the engine: linear algebra, factorization, parametric elimination, LP and LLL, and Lean proofs.
  - Code that encodes the polylogarithm programme's conventions stays in the research repository and calls the engine: the symbol builder, relation search, curves, claim evidence and mining.
- **Factorization comes before the symbol builder.** Every matrix entry rests on a factorization certificate.
- **Every new engine operation keeps this repository's rule:** an untrusted solver proposes, and an independent checker replays the certificate against the caller's original input.
- **Four spikes come first** (§6). Each one can change a design below.

## 1. Baseline verified for this plan

I built the brief's probe programs (`re2-rank`, `re2-gap`, `re2-smith`) against this checkout and ran the brief's commands with SymPy 1.14.0 and python-flint 0.9.0. Every number matches the brief.

| Matrix | Shape | FLINT | Core exact (certified) | Modular, p = 2⁶¹−1 |
|---|---|---:|---:|---:|
| Control $x^2-y$, degree 4 and 5, J | 339 × 150 | 69 | 69 | 69 |
| Control, S | 150 × 115 | 81 | 81 | 81 |
| Elliptic $x^2-(y^3-y)$, degree 4, J | 377 × 156 | 56 | 56 | 56 |
| Elliptic, degree 4, S | 156 × 151 | 99 | 99 | 99 |
| Elliptic, degree 5, J | 515 × 165 | 60 | 60 | 60 |
| Elliptic, degree 5, S | 165 × 160 | 104 | 104 | 104 |

| Check | Result |
|---|---|
| `re2_ranks.py --gap 4 5` | Kernel bases checked. Control: 81/81 kernel vectors in the span. Elliptic: 6 vectors outside at each degree, each with a checked obstruction (105 and 100 certificates) |
| `nonsplit.py` rows | Elliptic gap 1 (inherited 1, new 0) at degrees 4 and 5. Control gap 0 |
| `re2_ranks.py --smith 4` | Refused with `Lattice(Capacity)` on 150 × 115 and 156 × 151 |
| `check_relations.py` | PASS |

**Sizes.** In sparse form the pilot matrices are small.
- J has 2,766 to 4,002 nonzero entries, each at most 8 in absolute value. That is 37 to 53 KiB as JSON triples.
- S has 859 to 950 nonzero entries, each at most 4. That is about 11 KiB.
- The largest J and S pair is 65 KiB, a quarter of the MCP request limit.

Two notes on the brief:
- The control arm at degree 5 is identical to degree 4 (150 symbols). Its alphabet saturates, so "control gap 0 at degree 5" adds no new case.
- `roadmap/re2` gitignores its `Cargo.lock`, so its builds are not reproducible: `--locked` cannot work there. A plain `--release` build, as in the brief, succeeds today. Moving the research scripts to `encabulator-linear` (G1) removes this dependency.

## 2. Rules carried over from this repository

- **Propose, then check.** A solver returns a candidate. A separate checker replays it against an independent copy of the problem ([ARCHITECTURE.md](ARCHITECTURE.md)).
- **The core stays `no_std`, allocation-free and fixed-width** ([src/lib.rs](../src/lib.rs)). Big integers and sparse storage go into a crate that allocates.
- **Existing tool contracts stay frozen.** New capability arrives as new tools with their own examples, probes and recovery entries, following the [MCP guide](../companions/mcp/README.md#exact-alternatives-after-a-tool-error). Raised limits apply to new tools only.
- **Caps fail closed with typed errors** (`RESOURCE_LIMIT`, `ARITHMETIC_CAPACITY_EXCEEDED`) and recovery advice.
- **Research operations go through an extraction contract** before they become engine operators ([outer research cycle](ARCHITECTURE.md#two-research-cycles), [extraction map](RESEARCH_EXTRACTION_MAP.md)). That review is why the programme-specific requests stay in the research repository until their conventions settle (§7, decision 6).
- **Every new check gets adverse controls:** a mutated witness, goal or input must be rejected.

## 3. Milestones

| Milestone | Engine | Research repository | Depends on | Size |
|---|---|---|---|---|
| **M0 Groundwork** | Four spikes | Export pilot fixtures | — | S |
| **M1 Pilot-size linear algebra** | G1, G2, proof limits step 1 | Switch `re2_ranks.py` to `encabulator-linear` | M0 | M–L |
| **M2 Algebra** | G5 factorization | G4 symbol builder, G7 curves, G10 evidence digests | M1 | M engine, L research |
| **M3 Scale and search** | G3 → G12, G9 | G6 relation search | M1, M2 | XL |
| **M4 Parameters** | G8 | — | M2 | M–L |
| **M5 Formal and mining** | G11 Lean proofs, proof limits step 2 | G15 mining | M1, M3 | L |
| **Later** | G13 other fields | G14 higher weight | M2–M4 | XL |

Sizes: **S** is one small PR. **M** is one PR with tests and docs. **L** is a new module or several PRs. **XL** is a new crate or a change across the three proof verifiers.

```mermaid
flowchart LR
  M0[M0 fixtures and spikes] --> G1
  subgraph engine [Engine]
    G1[G1 command-line and MCP tools] --> G2[G2 relative kernel]
    L1[proof limits, step 1] --> G2P[G2 portable gap proofs]
    G2 --> G2P
    G5[G5 factorization]
    G1 --> G3[G3 past 128 bits]
    G3 --> G12[G12 Smith past 128 bits]
    G3 --> G9[G9 minimum supports, LP, LLL]
    G5 --> G8[G8 parametric elimination]
    L1 --> G11[G11 Lean proofs in CI]
  end
  subgraph research [Research repository]
    G4[G4 symbol builder]
    G6[G6 relation search]
    G7[G7 elliptic curves]
    G10[G10 claim evidence]
    G15[G15 mining]
  end
  G1 --> G4
  G5 --> G4
  G5 --> G7
  G4 --> G6
  G6 --> G8
  G1 --> G10
  G2 --> G15
```

## 4. Work items

Each heading says where the work lives.

### G1 · Reach the Rust routines without writing Rust (P0, M1, engine)

**Today.**
- `core_linear` and `core_rank_check` read at most `DIM = 24` ([native core_ops.rs:48](../companions/mcp/native/src/core_ops.rs)). The lattice tools read at most `ORDER = 12` ([native profiles.rs:132](../companions/mcp/native/src/profiles.rs)).
- Requests are capped at 256 KiB and results at 512 KiB ([worker.py:17](../companions/mcp/src/encabulator_mcp/worker.py), [native main.rs:11](../companions/mcp/native/src/main.rs), [bridge.py](../companions/mcp/src/encabulator_mcp/bridge.py)). The default deadline is 25 s, and a native call gets 18 s.
- Two workers run. A third call fails with `BUSY` ([service.py:178](../companions/mcp/src/encabulator_mcp/service.py)). Every worker is one-shot, and the server writes only to temporary directories.

**Build, in this order.**
1. **Sparse matrix format** `encabulator/sparse-matrix-v1`: rows, columns and sorted, unique nonzero triples with integer or reduced-rational strings. Canonical bytes give a SHA-256 digest. Rust and Python parsers must agree on the canonical form.
2. **`encabulator-linear` command-line tool**, in an unpublished crate next to the native MCP binary and sharing its code. Subcommands: `rank` (with optional `--modulus`), `kernel`, `solve`, `gap` (G2) and `check`.
   - It reads matrix files, writes the full certificate to a file and prints a one-line JSON summary with the certificate's SHA-256.
   - At pilot size it copies into dense `Rational128` and calls the existing core routines. The largest pilot matrix, 515 × 165, has 85,000 entries.
   - This is the route for large inputs. The research repository can retire `re2`.
3. **Stateless MCP tools over the same code**: `linear_rank`, `linear_kernel`, `linear_solve`, `linear_gap` and `linear_check`.
   - Each takes an inline sparse matrix. Every pilot J and S pair fits in one request (§1).
   - Replies are summary-first and under 2 KiB: verdict, shape, ranks and the certificate's SHA-256. The server checks the certificate before it replies.
   - A `detail` option returns the full certificate when it fits the 512 KiB result limit. Larger certificates come from the command-line tool.
4. **Work budgets instead of the fixed cap, for the new tools only.** Refuse early with `RESOURCE_LIMIT` and recovery advice when the entry count or estimated elimination work exceeds a configured bound.

**Deferred: a store and a job queue.** The brief asks for handles and queued jobs. Neither is needed yet (§7, decision 1):
- The command-line tool handles files, and inline input covers pilot sizes.
- Existing per-tool deadlines reach 420 s, which covers G3's 60 s target.
- Add write-once files named by SHA-256 only when an MCP-only client must chain outputs larger than one request.

**Certificates.** The existing ones, replayed by `linear_check` and `encabulator-linear check`:
- `check_rank_certificate`: an invertible minor plus dependency coefficients ([elimination.rs:529](../src/elimination.rs)).
- `check_kernel_basis`, `check_solution` and `check_inconsistency_witness` ([solve.rs](../src/solve.rs)).

Modular ranks become checkable in G3.

**Accept.**
- One call per matrix, `encabulator-linear rank` or `linear_rank`, with the modulus in the same call, reproduces every engine number in the §1 table. Each MCP reply is under 2 KiB.
- Engine-side fixture tests on the M0 matrices pass.
- Adverse controls pass: a mutated certificate, a malformed sparse matrix and an oversized request are each rejected.

**Size.** M for the command-line tool. M for the MCP tools.

### G2 · One relative-kernel call with certificates (P0, M1, engine)

**Today.** `re2-gap` tests kernel vectors one at a time. A gap of 1 shows as 6 vectors outside the span (§1). The inherited and new parts come from `nonsplit.py` with FLINT.

**Build** `linear_gap(J, S, old_columns?)`, plus `encabulator-linear gap`. Every step uses existing core routines.
1. Rank certificate of J. Kernel basis Z, checked.
2. Exact check that $JS=0$, so $\operatorname{span}S\subseteq\ker J$.
3. Rank certificate of S.
4. $\text{gap}=(\text{cols }J-\operatorname{rank}J)-\operatorname{rank}S$. Steps 1–3 make this exact.
5. **Representatives.** Append kernel vectors to S one at a time and keep each one that raises the rank. This yields $g$ vectors.
6. **Obstruction functionals.**
   - Take a basis of the left kernel of S, so $\varphi S=0$.
   - Choose $g$ functionals whose pairing matrix $P=[\varphi_i z_j]$ is nonsingular, then change basis so that $P=I$.
   - Checked by $\varphi S=0$ and $\det P\neq0$.
7. **Inherited and new parts.**
   - Let $Z_{\text{old}}$ be the kernel of J restricted to the old columns, zero-extended.
   - Inherited is $\operatorname{rank}[S\mid Z_{\text{old}}]-\operatorname{rank}S$, and new is the gap minus inherited.
   - Each part gets representatives and functionals.

The reply gives kernel, rank of S, gap, inherited and new, plus the digests of the representatives, functionals and certificate.

**Portable proof.** Prefer composing existing proof-v1 rules:
- `kernelBasis` for J, and a rank fact for S.
- A product-zero check for $JS=0$.
- `linearInconsistency` for each representative.
- One new step that checks joint independence ($\det P\neq0$) and states the gap.

Decide between this composition and a single `relativeKernelGap` rule after reading [RULES.md](../companions/proof-verifier/RULES.md) closely in the implementation PR. The single obstruction in the acceptance test needs only step 1 of the proof limits below. A full gap proof that includes J needs step 2.

**Accept.**
- Elliptic gap 1, inherited 1 and new 0, at degrees 4 and 5. Control gap 0. Encoder-2 control gap 2.
- The degree-5 elliptic obstruction (S is 165 × 160) is packaged as proof-v1 and accepted by all three verifiers.
- The Lean export of that obstruction is tracked under G11. Spike B tests whether it is feasible.

**Size.** M for the computation. L for the obstruction proof. XL for a full gap proof.

### Proof-v1 limits for linear rules (from G11, two steps, engine)

**Today.**
- `MAX_DIMENSION = 24` in three independent verifiers:
  - Rust: [wire.rs:11](../companions/proof-verifier/src/wire.rs).
  - Node: [exact.mjs:1](../companions/proof-runtime/exact.mjs) and [finite-certificate-rules.mjs:11](../companions/proof-runtime/finite-certificate-rules.mjs).
  - Python: [check_proof_v1.py:16](../verification/check_proof_v1.py).
- Other limits: 1 MiB of wire, 131,072 nodes and 10⁶ work units ([wire.rs:9–16](../companions/proof-verifier/src/wire.rs), [the SDK's _wire.py](../companions/python-sdk/src/encabulator_proof/_wire.py)).
- [bernstein.rs:14](../companions/proof-verifier/src/bernstein.rs) asserts that the global cap is at most 24, so the global cap cannot simply be raised.

**Step 1, in M1: lift the size cap for linear rules only.**
- A new opt-in policy, `rust-proof-policy-v2`. Version 1 documents and the default policy verify exactly as before.
- It raises the variable count to about 1,024 for `rationalLinearSystem`, `kernelBasis`, `affineFeasibility` and `linearInconsistency`. Nonlinear rules keep 24.
- Node, wire and work limits stay as they are. The degree-5 obstruction is a `linearInconsistency` over S.
  - It has about 26,700 numbers, a fifth of the 131,072-node limit.
  - It needs roughly 100 KB of the 1 MiB wire limit. This is an estimate.
  - Spike D checks the work budget.
- The same change goes into the Rust, Node and Python verifiers and the SDK, with cross-implementation agreement tests and adverse controls.

**Step 2, in M5: proofs that include J.**
- J at degree 5 has 85,000 entries in dense form, close to the node limit before any witness.
- This step adds:
  - a sparse matrix wire type, so node counts scale with nonzeros;
  - a linear work budget sized for $O(n^3)$;
  - a larger wire limit;
  - a WASI memory check.

**Qualification.** Develop under the [preview workflow](../.github/workflows/production-preview.yml), which runs on pull requests into `main` on Linux, Windows and macOS. Qualify the new policy with the next alpha release, not as a separate round.

**Accept (step 1).**
- The degree-5 elliptic packet passes all three verifiers under the new policy.
- Oversized and mutated packets are rejected identically by all three.
- Version 1 test vectors are unchanged.

**Size.** L for step 1. XL for step 2.

### G3 · Past the 128-bit ceiling (P1, M3, engine)

**Today.**
- The core uses checked `Rational128`, which refuses generic full-rank matrices at about 400 columns.
- `SolutionModule` uses `u128` arithmetic. It allows at most 4,096 columns ([module_elimination.rs:45](../profiles/integer-lattice/src/module_elimination.rs)) and is about 100 times slower than FLINT. It checks soundness but reports no pivots.
- `Integer2048` exists, but only for determinants ([elimination.rs:382](../src/elimination.rs)).
- Dixon lifting exists only at order 24, in Python ([displacement.py:490](../companions/discovery/strategy/displacement.py)).

**Build** as a new module of [`arbitrary-precision`](../profiles/arbitrary-precision), which already allocates, has `num-bigint` and meters its work (§7, decision 2):
1. Sparse CSR storage and structured Gaussian elimination with Markowitz pivoting modulo a 62-bit prime: `u64` values with `u128` products and Barrett or Montgomery reduction. Fall back to dense blocked elimination after fill-in.
2. A rank certificate over $\mathbb Q$:
   - **Rank ≥ r:** the pivot rows and columns of an $r\times r$ minor whose determinant is nonzero mod $p$. A nonzero residue means a nonzero integer, so this is deterministic. A separately written checker recomputes the minor's determinant mod $p$.
   - **Rank ≤ r:** a kernel basis over $\mathbb Q$, from CRT with rational reconstruction or from Dixon lifting ported from `displacement.py`. It is checked exactly with `num-bigint`: $AZ=0$, with an identity block on the free columns.
   - A full-rank square matrix needs only the first part.
3. Exact solve and inconsistency witnesses by Dixon lifting with big rationals.
4. In `integer-lattice`, make `SolutionModule` report its pivot rows. This makes modular ranks checkable, so the brief's modular gap bound (§1, rule 2) becomes usable.

**Accept.**
- Certified rank of a random sparse 2,000 × 2,000 matrix with entries up to 8 in under 60 s on `ubuntu-latest`, including the checker.
- Identical ranks to the core on the pilot matrices. Mutated certificates are rejected.

**Size.** XL. Spike A comes first.

### G4 · A polylogarithm symbol builder (P0, M2, research repository)

**Where.** In the research repository, as a Python package with a command-line entry point next to `pilot.py`, `nonsplit.py` and `encoder2.py`. It encodes the programme's conventions, which are still changing; encoder 2 just added rational content (§7, decision 6).

**Build.** First pin the conventions in a short spec:
- KRS Definition 7.20 and relations (39)–(41).
- $\Theta[f]=(f\wedge(1-f))\otimes f$.
- Canonical keys, sign and unit conventions, and rational content.

Then build:
1. Enumeration closed under $f\mapsto 1/f$ and $f\mapsto 1-f$.
2. $\Theta$, J and $\delta$, written as `sparse-matrix-v1` files.
3. Inversion, three-term and 22-term instances that factor over the alphabet.
4. Divisor maps and projection to the symbols that touch a prime.
5. A one-line summary with counts and file digests.

How it is checked:
- Every factorization comes from the engine's G5 functions with its certificate, so each column can be rebuilt and checked.
- Each relation gets an exact $\Theta(\text{relation})=0$ check.
- The gap then comes from `encabulator-linear gap` on the written files, so no matrix passes through the agent's context.

**Engine side.** Nothing beyond G1, G2 and G5. Promote the builder to an engine operator through an extraction contract once its conventions settle.

**Accept.**
- Counts of `pilot.py` for all six Campaign 22 sets, and of `nonsplit.py` and `encoder2.py` for every arm.
- The `check_relations.py` equivalent passes.
- One command builds J and S. One more certifies the gap.

**Size.** L, in the research repository.

**Risk.** Agreement with the existing encoders. Compare outputs symbol by symbol against `nonsplit.py` and `encoder2.py`.

### G5 · Multivariate polynomial algebra over ℚ (P0, M2, engine)

**Today.**
- The factor domain is univariate Kronecker search: 512 terms and 2·10⁶ work ([factor.mjs](../companions/proof-runtime/domains/factor.mjs)).
- The multivariate profile has arithmetic, evaluation and residues, but no factorization ([sparse.rs](../profiles/multivariate/src/sparse.rs)).
- The ideal domain allows 8 variables, 16 generators and 256 terms ([ideal.mjs:5–10](../companions/proof-runtime/domains/ideal.mjs)).

**Build** as a proposer and checker:
- **Proposer:** python-flint 0.9.0 `fmpz_mpoly` factorization, installed with the `[full]` extra and pinned by hash (§7, decision 3). SymPy `factor_list` when flint is absent.
- **Checker:** an engine-side exact expansion with Python integers that checks $\text{content}\cdot\prod f_i^{e_i}$ equals the input and the sign normalization holds.
  - No checker imports flint.
  - A CI job runs every check with flint uninstalled.
- The same layer serves gcd, squarefree decomposition, resultant and discriminant. The reply labels each part as checked or proposed.
  - gcd: divisibility is checked. Cofactor coprimality is checked by a resultant.
- **Irreducibility:** cheap certificates where they exist, for example linear in one variable with coprime coefficients. Otherwise reported as `unchecked`.

MCP tools: `polynomial_factor`, `polynomial_gcd` and `polynomial_resultant`. The research repository calls the same functions from the installed engine, as `certify_nonsplit.py` already does with `exact_matrix`.

**Accept.**
- Every encoder-2 argument factored.
- $(y+5)^2-(y^3+17)=-(y-4)(y+1)(y+2)$, and the content 2 of $2(y+5)$ split off.

**Size.** M. Spike C first.

### G6 · S-unit and backward 22-term search (P1, M3, research repository)

**Build** on G4 and the engine's G5, as scripts with explicit bounds:
- `sunit_pairs(alphabet, bound)` exposes G4's enumeration with factorization certificates.
- `backward_22(alphabet, prime, bound, new_primes)`:
  1. Write the 22 arguments of `rel22` as rational functions of $(a,b,c)$.
  2. Prescribe one argument divisible by the prime.
  3. Enumerate $(a,b,c)$ from S-unit values.
  4. Keep instances whose other 21 arguments factor over the alphabet plus at most `new_primes` new primes.
- Each instance carries factorization identities and a $\Theta(\text{relation})=0$ check.
- An exhausted search returns a manifest: the search-space description, counts and a SHA-256 of the candidates. "None up to the bound" is then reproducible. It is not a proof beyond the bound.

**Accept.**
- The 15 instances on $x^2-y$ at degree 3 are recovered.
- On $x^2-(y^3+17)$ with the secant alphabet, the search returns instances or an exhausted manifest.

**Size.** L.

**Risk.** Combinatorial growth. Prune by valuations at the prescribed prime.

### G7 · Algebraic and elliptic curves (P1, M2, research repository)

**Where.** In the research repository. Its checks are short exact computations, and this programme is its only user.

**Build** an exact Python module:
- Weierstrass curves in the research convention $x^2=y^3+17$.
- Point search by naive height, the group law and torsion (Nagell–Lutz and reduction at good primes).
- Checks of supplied points: on the curve, and of infinite order.
- Miller's algorithm for functions with a prescribed divisor.
- Secant and tangent letters, whose $u(y)^2-f(y)$ is factored by the engine's G5.
- $\mathbb Q(E)$ as $\mathbb Q(y)[x]/(x^2-f(y))$.

**Out of scope:** proving that points generate the Mordell–Weil group (this needs descent), and completeness of integral points beyond the searched height.

**Accept.**
- Integral points up to a stated height. A quick scan here gives $y\in\{-2,-1,2,4,8,43,52,5234\}$ with $x=\pm3,\pm4,\pm5,\pm9,\pm23,\pm282,\pm375,\pm378661$ for $y\le10^6$.
- The secant letters $x\pm(y+5)$, $x\pm(2y+1)$ and $x\pm(3y-1)$ factor as expected.

**Size.** M.

### G8 · Parametric linear algebra (P1, M4, engine)

**Build** fraction-free (Bareiss) elimination over $\mathbb Q[\text{parameters}]$ on the G5 polynomial layer. It returns:
- The generic solution $N/d$.
- Every pivot polynomial. Their zero sets are the exceptional strata.
- The identity $AN=d\,b$, checked by exact expansion.

`verifyIdealMembership` is too small for these identities (8 variables, 256 terms), so the identity is checked directly. Re-solving on a chosen stratum is an option.

**Accept.** The quadratic family $f=(1-a)(1-b)t/((t-a)(t-b))$ solved with its strata. This needs a decomposition from the research side (G4 or G6) first.

**Size.** M–L.

### G9 · Minimum-support decompositions (P1, M3, engine)

**Today.**
- Campaign 22 finds the support $[54,56,78,86]$ by enumerating column subsets of up to 4 with SymPy rank tests (`campaign22/search.py`, `discover`).
- The LP domain stops at dimension 24 through `exact.mjs`. There is no lattice reduction.

**Build.**
1. **Minimum support with an exhaustion certificate.** Each tested smaller subset carries rank evidence of no gain from appending $z$. Skipped subsets carry the single-appearance rule. The found subset carries a rank-gain certificate. All of this runs as batched G1 or G3 calls.
2. **Exact LP at hundreds of columns.** SciPy HiGHS (already in `[full]`) proposes. Exact rational basis verification checks primal and dual feasibility and complementary slackness. Proofs use `linearProgramCertificate` under the raised linear limits. Small integer programs use branch and bound with LP duals at the leaves.
3. **LLL** with exact rationals, in the `arbitrary-precision` module from G3. The certificate is a unimodular $U$ with $B'=UB$ and $|\det U|=1$, plus exact size-reduction and Lovász conditions.

**Accept.**
- $[54,56,78,86]$ with an optimality certificate.
- An LP with at least 300 columns, with exact duality.
- LLL on a fixture.

**Size.** L–XL.

### G10 · Claim evidence (P1, M2, research repository)

**Today.**
- The research repository's `tests/audit_claims.py` already passes: `audit ok: 77 claims, acyclic`.
- In the engine, `compose_analysis` knows 8 analytic rules ([proof_graph.py:22](../companions/discovery/analysis/proof_graph.py)) and `verify-conditional` checks one sequent with at most 64 hypotheses ([conditional.rs:17](../companions/proof-verifier/src/conditional.rs)). Neither is a general claim graph.

**Build.** Keep the claim registry and its audit in the research repository. The engine supplies evidence that can be rechecked:
- Certificates from G1, G2 and G5 carry SHA-256 digests.
- Claims cite them as evidence.
- The audit reruns `encabulator-linear check` on each cited file.

Add an engine-side claim graph only if a second project needs one.

**Accept.** `audit_claims.py` output unchanged, and the audit fails when a cited certificate is mutated.

**Size.** S.

### G11 · Lean proofs at pilot size (P2, M5, engine)

The proof-v1 limits are above.

**Lean adapters for `kernelBasis` and rank certificates.**
- Today `kernelBasis` falls through to `UNSUPPORTED_LEAN_RULE` ([lean-adapter.mjs:1033](../companions/proof-runtime/lean-adapter.mjs)). Only `linearInconsistency` has a bridge (line 999).
- Add Mathlib bridge theorems in [proof-runtime/lean](../companions/proof-runtime/lean) and consumer generation.
- Check the generated proofs with `--trust=0` in the existing [Lean kernel workflow](../.github/workflows/lean-kernel.yml), which already fetches pinned Mathlib. `lean_export` returns the source.
- The risk is scale. A check with `--trust=0` cannot use `native_decide`, so a 165 × 160 rational witness must reduce in the kernel. Use integer-scaled sparse data and kernel-reducible checkers. Spike B decides.

**No Mathlib or user Lean source in the MCP install for now** (§7, decision 5).
- The Lean kernel workflow pins Mathlib `51e6992` on Lean 4.33.0-rc2, while the MCP install uses Lean 4.35.0.
- Compiling Lean source can run arbitrary programs. The server's compiler process has a timeout and a private working directory, but it is not sandboxed. Today it compiles only source the repository generates ([formal.py:82–93](../companions/mcp/src/encabulator_mcp/formal.py)).
- Revisit after Spike B, and then only for generated source. Accept user source only behind an operating-system sandbox.

**Accept.** The degree-3 elliptic targets proved to be single three-term relations, checked with `--trust=0` in the Lean kernel workflow.

**Size.** L.

### G12 · Smith normal form past 128 bits (P2, M3, engine)

**Build** in the `arbitrary-precision` module from G3. Hermite then Smith over $\mathbb Z$ with big integers. Bound entries by working modulo a multiple of a nonzero maximal minor (the determinant method).

The certificate is either:
- A `TransformStep` log as in [transform_log.rs](../profiles/integer-lattice/src/transform_log.rs), replayed with big integers.
- Unimodular $U$ and $V$ with their inverses and a checked $UAV=D$.

**Accept.**
- Campaign 22 parity (index $2\mathbb Z$) and the torsion of the 150 × 115 and 156 × 151 span matrices.
- `re2_ranks.py --smith 4` no longer refuses.

**Size.** L.

### G13–G15

- **G13, other fields (P3, later, engine).**
  - Prime fields mostly exist: `SolutionModule` takes any `u128` modulus, and G3 adds fast 62-bit primes.
  - Extension fields need arithmetic modulo an irreducible polynomial.
  - Factorization over $\mathbb F_p$ follows the G5 pattern.
  - Number fields and function fields of curves are a separate project. Revisit after G7.
- **G14, higher weight (P3, later, research repository).** Generalize G4's coproduct to weight $n$, with relations supplied as input.
- **G15, mining (P2, M5, research repository).** Propose recurring sub-combinations of certified decompositions as rewrite candidates. Certify each through `linear_gap`. Persist them with the admission and reload pattern of the [accumulation companion](../companions/accumulation/README.md).

## 5. Changes that cut across items

- **MCP inventory.** Every new tool needs four things:
  - An example.
  - A probe in [probes.json](../companions/mcp/src/encabulator_mcp/probes.json).
  - A recovery postcondition in [recovery.py](../companions/mcp/src/encabulator_mcp/recovery.py).
  - Reference docs.

  G1, G2 and G5 add eight tools, so 121 becomes 129. The count is hard-coded in [full_client.py:51](../companions/mcp/tests/full_client.py), [installed_client.py:36](../companions/mcp/tests/installed_client.py), [test_clients.py:175](../companions/mcp/tests/test_clients.py), [README.md](../README.md), [the MCP README](../companions/mcp/README.md), [CAPABILITIES.md](../CAPABILITIES.md) and [CHANGELOG.md](../CHANGELOG.md). Derive it from the catalogue in tests to avoid churn.
- **Packaging.**
  - New engine sources go in the `encabulator_mcp._engine` list in [pyproject.toml](../pyproject.toml).
  - The installer builds `encabulator-linear` ([full_setup.py](../companions/mcp/full_setup.py) `PROGRAMS`).
  - The Linux bundle's expected binary set in [install.py](../companions/mcp/install.py) changes, so the bundle format version changes.
  - python-flint 0.9.0 joins the hash-pinned `[full]` install. Add a [NOTICE](../NOTICE) line for its LGPL-3.0-or-later component.
- **Versions.** MCP 0.5.0. The opt-in proof policy v2. A minor version of `arbitrary-precision`. The package count stays at twelve.
- **CI.**
  - Extend [mcp.yml](../.github/workflows/mcp.yml) with the new tests and a job that runs every check with flint uninstalled.
  - Add the generated Lean proofs to [lean-kernel.yml](../.github/workflows/lean-kernel.yml).
  - Add a lane that runs the brief's §6 acceptance suite against a pinned research commit. The research repository has to export fixtures and switch from `re2` to `encabulator-linear`.
- **Security.**
  - Request and work limits on every new tool.
  - The server keeps compiling only generated Lean source.

## 6. Spikes to run in M0

| Spike | Question | Pass means |
|---|---|---|
| A | Time to rank a random 2,000 × 2,000 matrix modulo a 62-bit prime with `u64` arithmetic, and to recheck the minor | Both together under 30 s on 4 cores, leaving room for the G3 target |
| B | Can Lean check the degree-5 `linearInconsistency` witness (165 × 160) with `--trust=0`? | Checked in minutes on a hosted runner |
| C | FLINT factorization time on every encoder-2 argument, and on G4's enumeration at degree 5 | Seconds, not minutes, per alphabet |
| D | Does the degree-5 obstruction packet fit the current node, wire and work limits once only the dimension cap is lifted? | All three verifiers accept it with no other limit changed |

M0 also exports the pilot fixtures from the research repository: J and S for every arm and degree, and the encoder-2 arms, as `sparse-matrix-v1` with SHA-256 sums. It stores them in `qa/integration/beilinson-soule/` with the expected numbers from §1.

## 7. Decisions and recommendations

### 1. Should the server keep state between calls?

**Not yet.**
- Inline sparse input covers pilot sizes: the largest J and S pair is 65 KiB, against a 256 KiB request limit (§1).
- The command-line tool covers large inputs. Matrices and certificates stay in files, and only one-line summaries with digests reach the agent's context.
- Existing per-tool deadlines reach 420 s, so G3's 60 s target needs no job queue.
- Today every worker is a one-shot process that writes only to temporary directories. Keeping that removes the quota, eviction and concurrency work from M1.

**Revisit when** an MCP-only client must chain outputs larger than one request. The design is ready: write-once files named by SHA-256 and rehashed on every read.

### 2. A new package for big-number linear algebra, or an existing one?

**Extend `arbitrary-precision`.**
- It is the only published profile that allocates memory and has big integers.
- Its `num-bigint` 0.4.6 is the same version the proof verifier uses.
- Its metered arithmetic already refuses work past configured size limits, which is the fail-closed behaviour G3 and G12 need.
- `integer-lattice` and `multivariate` are `no_std` and allocate nothing, so sparse elimination with fill-in cannot go there.
- A 13th package would touch:
  - the [release manifest](../verification/release-packages-alpha6.json);
  - the package and publish workflows;
  - qualification;
  - 55 mentions of "twelve packages" or "six profiles" across 33 files.
- The command-line tool lives in an unpublished crate, so it changes no package.

**Revisit when** LLL and Smith make the module large enough to deserve its own package, in a planned release.

### 3. May python-flint propose answers?

**Yes, as an untrusted proposer in `[full]`.**
- Version 0.9.0 has wheels for every CI platform: Linux, macOS and Windows on x86-64 and ARM. The research repository already pins it.
- Its licence is MIT and LGPL-3.0-or-later.
  - The installer downloads `[full]` from PyPI with pinned hashes, and the Linux bundle carries only source and engine binaries. This repository would not redistribute FLINT, so its Apache-2.0 licence is unaffected.
  - Add a NOTICE line anyway.
- Condition: no checker imports flint. A CI job runs every check with flint uninstalled, and SymPy proposes when flint is absent.
- The alternative, multivariate factorization written in Rust, is a large project for code that only proposes.

### 4. Raise the proof format's limits?

**Yes, through a new opt-in policy, in two steps.**
- Without portable proofs, the gap is checked only by the Rust code that computed it. That loses the cross-check by three independent verifiers.
- The global cap cannot move ([bernstein.rs:14](../companions/proof-verifier/src/bernstein.rs)), so the limit is per rule.
- Step 1 lifts only the size limit for linear rules. The 165 × 160 obstruction appears to fit the current node and wire limits. Spike D confirms this and the work budget.
- Step 2 adds a sparse wire type and larger budgets when proofs include J.
- Version 1 documents keep verifying exactly as before. Develop under the preview checks, and qualify with the next alpha release rather than in a separate round.

### 5. Ship Mathlib as an optional install?

**Not now.** Run the Lean proofs in the existing Lean kernel workflow instead.
- **Version clash.** That workflow pins Mathlib `51e6992` on Lean 4.33.0-rc2, while the MCP install uses Lean 4.35.0. Shipping Mathlib means a second Lean toolchain, or a new Mathlib pin and a recheck of every Mathlib-backed proof.
- **Security.** Compiling Lean source can run arbitrary programs, and the server's compiler process is not sandboxed. A `lean_check` that takes user source would let any caller run programs on the host.
- The research repository has no Lean project of its own, so CI is where these checks run anyway.
- G11's acceptance test is met in CI with `--trust=0`.

**Revisit after** Spike B, for generated source only. Accept user source only behind an operating-system sandbox.

### 6. Engine features or research code?

**Split by generality.**
- **Engine:** G1–G3 and G12 (linear algebra), G5 (factorization), G8 (parametric elimination), G9 (LP and LLL), G11 (Lean proofs) and later G13. These are general-purpose, and the engine can check their results.
- **Research repository:** G4 (symbol builder), G6 (relation search), G7 (curves), G10 (claim evidence), G15 (mining) and later G14.
  - G4 and G6 encode conventions that are still changing.
  - Every engine operator needs source review and an extraction contract, which is wasted on conventions that may change again.
  - G7's checks are short, and this programme is its only user.
  - `audit_claims.py` already works.
- **Not a research kit either.** Kits here are fixed replay studies run through `replay_study`, not interactive tools.

**Revisit when** a convention set is stable and a second user appears. Promote it through an extraction contract.

## 8. Out of scope

The brief's §5 stands: no feature here proves Beilinson–Soulé. Also out of scope:
- Mordell–Weil generation proofs and completeness of integral points (G7).
- Nonexistence of relations beyond a searched bound (G6).
- Irreducibility in general (G5).
- For now (§7): a server-side store and job queue, Mathlib in the MCP install, and user-supplied Lean source.
