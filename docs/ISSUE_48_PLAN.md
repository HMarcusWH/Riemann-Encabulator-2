# Plan for issue #48: full-size exact linear algebra and algebraic domains

22 December 2026 · Plan for [issue #48](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/48) · Engine at `4cdfa5e` (main after #47) · Brief at [beilinson-soule-encabulator@dbffa03](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/dbffa0333376fbe249b0eed0bae8faf53ffda1e7/roadmap/ENCABULATOR-GAPS.md)

**Status: proposal.** Nothing here is built yet. Six decisions in [§7](#7-decisions-needed-before-building) change the shape of the work.

## Summary

- **Start with what already works.** The core certifies every pilot matrix today. The first milestone (M1) only exposes those routines without the 24×24 cap, adds the one-call gap computation and raises the proof-v1 limit for linear rules. That clears both P0 linear-algebra requests (G1, G2).
- **Then build the algebra the matrices come from.** Multivariate factorization (G5) comes before the symbol domain (G4), because every matrix entry in G4 rests on a factorization certificate.
- **Scale, search and geometry come after** (G3, G6–G9, G12). Each produces certificates that the same checkers replay.
- **Every new operation keeps this repository's rule:** an untrusted solver proposes, and an independent checker replays the certificate against the caller's original input.
- **Three spikes come first** (§6): modular elimination at 2,000 columns, a Lean kernel check at 165×160, and factorization time on the encoder-2 arguments. Each one can change a design below.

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

Two notes on the brief:
- The control arm at degree 5 is identical to degree 4 (150 symbols). Its alphabet saturates, so "control gap 0 at degree 5" adds no new case.
- `roadmap/re2` gitignores its `Cargo.lock`, so its builds are not reproducible: `--locked` cannot work there. A plain `--release` build, as in the brief, succeeds today. Moving the research scripts to `encabulator-linear` (G1) removes this dependency.

## 2. Rules carried over from this repository

- **Propose, then check.** A solver returns a candidate. A separate checker replays it against an independent copy of the problem ([ARCHITECTURE.md](ARCHITECTURE.md)).
- **The core stays `no_std`, allocation-free and fixed-width** ([src/lib.rs](../src/lib.rs)). Big integers and sparse storage go into an optional crate.
- **Existing tool contracts stay frozen.** New capability arrives as new tools with their own examples, probes and recovery entries, following the [MCP guide](../companions/mcp/README.md#exact-alternatives-after-a-tool-error). Raised limits apply to new tools only.
- **Caps fail closed with typed errors** (`RESOURCE_LIMIT`, `ARITHMETIC_CAPACITY_EXCEEDED`) and recovery advice.
- **Research operations go through an extraction contract** before becoming public operators ([outer research cycle](ARCHITECTURE.md#two-research-cycles), [extraction map](RESEARCH_EXTRACTION_MAP.md)). This applies to G4, G6 and G10.
- **Every new check gets adverse controls:** a mutated witness, goal or input must be rejected.

## 3. Milestones

| Milestone | Requests | Outcome | Depends on | Size |
|---|---|---|---|---|
| **M0 Groundwork** | — | Pilot fixtures in this repository, three spikes, decisions | — | S |
| **M1 Pilot-size linear algebra** | G1, G2, proof-v1 linear limits from G11 | Uncapped rank, kernel, solve and gap with certificates through a CLI and MCP. Gap proofs above dimension 24 | M0 | L–XL |
| **M2 Algebra builders and claims** | G5 → G4, G10 | Matrices built from an alphabet in one call. Claim audit | M1 for handles | L–XL |
| **M3 Scale and search** | G3 → G12, G6, G9 | Exact linear algebra past 128 bits. Smith form at pilot size. Backward relation search. Minimum supports | M1, M2 | XL |
| **M4 Geometry and parameters** | G7, G8 | Elliptic-curve points and letters. Parametric elimination with strata | M2 | M–L |
| **M5 Formal and mining** | rest of G11, G15 | Lean checks at pilot size. Rewrite-rule proposals | M1, M3 | L |
| **Later** | G13, G14 | Other fields, higher weight | M2–M4 | XL |

Sizes: **S** is one small PR. **M** is one PR with tests and docs. **L** is a new module or several PRs. **XL** is a new crate or a change across the three proof verifiers.

```mermaid
flowchart LR
  M0[M0 fixtures and spikes] --> G1
  G1[G1 uncapped routines, store, jobs] --> G2[G2 relative kernel]
  L[proof-v1 linear limits] --> G2P[G2 portable gap proofs]
  G2 --> G2P
  G5[G5 factorization] --> G4[G4 symbol domain]
  G1 --> G4
  G4 --> G6[G6 S-unit and backward search]
  G4 --> G8[G8 parametric elimination]
  G5 --> G7[G7 elliptic curves]
  G1 --> G3[G3 past 128 bits]
  G3 --> G12[G12 Smith past 128 bits]
  G3 --> G9[G9 minimum supports, LP, LLL]
  L --> G11[G11 Lean at pilot size]
  G2 --> G15[G15 mining]
  G10[G10 claim graph]
```

## 4. Work items

### G1 · Reach the Rust routines without writing Rust (P0, M1)

**Today.**
- `core_linear` and `core_rank_check` read at most `DIM = 24` ([native core_ops.rs:48](../companions/mcp/native/src/core_ops.rs)). The lattice tools read at most `ORDER = 12` ([native profiles.rs:132](../companions/mcp/native/src/profiles.rs)).
- Requests are capped at 256 KiB and results at 512 KiB ([worker.py:17](../companions/mcp/src/encabulator_mcp/worker.py), [native main.rs:11](../companions/mcp/native/src/main.rs), [bridge.py](../companions/mcp/src/encabulator_mcp/bridge.py)). The default deadline is 25 s, and a native call gets 18 s.
- Two workers run. A third call fails with `BUSY` ([service.py:178](../companions/mcp/src/encabulator_mcp/service.py)). Every worker is one-shot, and nothing is shared between calls.

**Build, in this order.**
1. **Sparse matrix format** `encabulator/sparse-matrix-v1`: rows, columns and sorted, unique nonzero triples with integer or reduced-rational strings. Canonical bytes give a SHA-256 handle. Rust and Python parsers must agree on the canonical form.
2. **`encabulator-linear` command-line tool**, sharing code with the native MCP binary. Subcommands: `rank` (with optional `--modulus`), `kernel`, `solve`, `gap` (G2) and `check`.
   - It reads a matrix file, writes the full certificate to a file and prints a one-line JSON summary.
   - At pilot size it copies into dense `Rational128` and calls the existing core routines. The largest pilot matrix, 515 × 165, has 85,000 entries.
   - This is the cheapest way to unblock the research. The research repository can retire `re2`.
3. **MCP tools over the same code**: `matrix_put`, `linear_rank`, `linear_kernel`, `linear_solve`, `linear_check` and `artifact_read`.
   - Each takes a handle or an inline sparse matrix.
   - Replies are summary-first and under 2 KiB: verdict, shape, ranks, and the certificate's handle and SHA-256.
   - `artifact_read` pages a full certificate.
4. **Content-addressed store** under the installation, `<dest>/store` or `ENCABULATOR_STORE`.
   - Files are write-once, named by SHA-256 and re-hashed on every read, with a size quota.
   - Callers pass hashes only, never paths. This keeps the existing rule tested by `test_no_external_file_or_program_arguments`.
5. **Job queue**: `job_submit`, `job_status`, `job_result` and `job_cancel`.
   - FIFO with a configurable number of workers.
   - Deadlines of up to 3,600 s for linear jobs.
   - Calls queue instead of failing with `BUSY`.
   - Results persist in the store, so a reconnecting client can collect them.
   - Existing synchronous tools are unchanged.
6. **Work budgets instead of the fixed cap, for the new tools only.** Refuse early with `RESOURCE_LIMIT` and recovery advice when the entry count or estimated elimination work exceeds a configured bound.

**Certificates.** The existing ones, replayed by `linear_check`:
- `check_rank_certificate`: an invertible minor plus dependency coefficients ([elimination.rs:529](../src/elimination.rs)).
- `check_kernel_basis`, `check_solution` and `check_inconsistency_witness` ([solve.rs](../src/solve.rs)).

Modular ranks become checkable in G3.

**Accept.**
- One `linear_rank` call per matrix, with the modulus in the same call, reproduces every engine number in the §1 table. Each reply is under 2 KiB.
- Engine-side fixture tests on the M0 matrices pass.
- Adverse controls pass: a mutated certificate is rejected, an unknown handle is rejected and a corrupted store file is detected.

**Size.** M for the CLI. L for MCP with the store and jobs.

**Risk.** A stateful server is a design change ([decision 1](#7-decisions-needed-before-building)).

### G2 · One relative-kernel call with certificates (P0, M1)

**Today.** `re2-gap` tests kernel vectors one at a time. A gap of 1 shows as 6 vectors outside the span (§1). The inherited and new parts come from `nonsplit.py` with FLINT.

**Build** `relative_kernel(J, S, old_columns?)`, plus `encabulator-linear gap`. Every step uses existing core routines.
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

The reply gives kernel, rank of S, gap, inherited and new, plus handles to the representatives, functionals and certificate.

**Portable proof.** Prefer composing existing proof-v1 rules:
- `kernelBasis` for J, and a rank fact for S.
- A product-zero check for $JS=0$.
- `linearInconsistency` for each representative.
- One new step that checks joint independence ($\det P\neq0$) and states the gap.

Decide between this composition and a single `relativeKernelGap` rule after reading [RULES.md](../companions/proof-verifier/RULES.md) closely in the implementation PR. Either needs the raised limits below.

**Accept.**
- Elliptic gap 1, inherited 1 and new 0, at degrees 4 and 5. Control gap 0. Encoder-2 control gap 2.
- The degree-5 elliptic obstruction (S is 165 × 160) is packaged as proof-v1 and accepted by all three verifiers.
- The Lean export of that obstruction is tracked under G11. Spike B tests whether it is feasible.

**Size.** M for the computation. XL for portable proofs.

### Proof-v1 limits for linear rules (from G11, scheduled in M1)

**Today.**
- `MAX_DIMENSION = 24` in three independent verifiers:
  - Rust: [wire.rs:11](../companions/proof-verifier/src/wire.rs).
  - Node: [exact.mjs:1](../companions/proof-runtime/exact.mjs) and [finite-certificate-rules.mjs:11](../companions/proof-runtime/finite-certificate-rules.mjs).
  - Python: [check_proof_v1.py:16](../verification/check_proof_v1.py).
- Other limits: 1 MiB of wire, 131,072 nodes and 10⁶ work units ([wire.rs:9–16](../companions/proof-verifier/src/wire.rs), [the SDK's _wire.py](../companions/python-sdk/src/encabulator_proof/_wire.py)).
- [bernstein.rs:14](../companions/proof-verifier/src/bernstein.rs) asserts that the global cap is at most 24, so the global cap cannot simply be raised.

**Build.**
- Per-rule limits. Nonlinear rules keep 24.
- A new `maxLinearDimension` of about 1,024 for `rationalLinearSystem`, `kernelBasis`, `affineFeasibility`, `linearInconsistency` and the gap step.
- A linear work budget sized for $O(n^3)$, which is about $2^{31}$ units at 1,024.
- A sparse matrix wire type, so node counts scale with nonzeros, and about 16 MiB of wire.
- A new policy format, `rust-proof-policy-v2`. Version 1 documents verify exactly as before.
- The same limits in the Rust, Node and Python verifiers and the SDK. Cross-implementation agreement tests with adverse controls. A WASI memory check.

**Accept.** The degree-5 elliptic packet passes all three verifiers. Oversized and mutated packets are rejected identically by all three.

**Size.** XL. Needs a new qualification epoch ([decision 4](#7-decisions-needed-before-building)).

### G3 · Past the 128-bit ceiling (P1, M3)

**Today.**
- The core uses checked `Rational128`, which refuses generic full-rank matrices at about 400 columns.
- `SolutionModule` uses `u128` arithmetic. It allows at most 4,096 columns ([module_elimination.rs:45](../profiles/integer-lattice/src/module_elimination.rs)) and is about 100 times slower than FLINT. It checks soundness but reports no pivots.
- `Integer2048` exists, but only for determinants ([elimination.rs:382](../src/elimination.rs)).
- Dixon lifting exists only at order 24, in Python ([displacement.py:490](../companions/discovery/strategy/displacement.py)).

**Build** in a new crate with allocation ([decision 2](#7-decisions-needed-before-building)):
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

### G4 · A polylogarithm symbol domain (P0, M2)

**Build** after an extraction contract that pins:
- KRS Definition 7.20, relations (39)–(41).
- $\Theta[f]=(f\wedge(1-f))\otimes f$.
- Canonical keys, sign and unit conventions, and rational content (encoder 2).

The domain is a Python companion packaged into the MCP engine. Operations follow the brief:
1. Enumeration closed under $f\mapsto 1/f$ and $f\mapsto 1-f$.
2. $\Theta$, J and $\delta$ as sparse matrices.
3. Inversion, three-term and 22-term instances that factor over the alphabet.
4. Divisor maps and projection to the symbols that touch a prime.
5. Handles plus counts.

Every column is rebuilt from stored factorization certificates (G5), so a checker can recompute it. Each relation gets an exact $\Theta(\text{relation})=0$ check. The generic check over $\mathbb Q(a,b,c)$ reproduces `check_relations.py`.

MCP: `symbols_build` runs as a job and returns handles for J, S and $\delta$ with counts. `symbols_project(prime)` projects to one prime.

**Accept.**
- Counts of `pilot.py` for all six Campaign 22 sets, and of `nonsplit.py` and `encoder2.py` for every arm.
- `check_relations.py` equivalent passes.
- Golden fixtures with hashes, exported in M0, so CI needs no FLINT to compare.

**Size.** L–XL.

**Risk.** Exact agreement with the research encoders' conventions. A fixture diff tool should show the first differing symbol.

### G5 · Multivariate polynomial algebra over ℚ (P0, M2)

**Today.**
- The factor domain is univariate Kronecker search: 512 terms and 2·10⁶ work ([factor.mjs](../companions/proof-runtime/domains/factor.mjs)).
- The multivariate profile has arithmetic, evaluation and residues, but no factorization ([sparse.rs](../profiles/multivariate/src/sparse.rs)).
- The ideal domain allows 8 variables, 16 generators and 256 terms ([ideal.mjs:5–10](../companions/proof-runtime/domains/ideal.mjs)).

**Build** as a proposer and checker:
- **Proposer:** python-flint `fmpz_mpoly` factorization ([decision 3](#7-decisions-needed-before-building)), with SymPy `factor_list` as fallback.
- **Checker:** an engine-side exact expansion with Python integers, independent of FLINT, that checks $\text{content}\cdot\prod f_i^{e_i}$ equals the input and the sign normalization holds.
- The same layer serves gcd, squarefree decomposition, resultant and discriminant. The reply labels each part as checked or proposed.
  - gcd: divisibility is checked. Cofactor coprimality is checked by a resultant.
- **Irreducibility:** cheap certificates where they exist, for example linear in one variable with coprime coefficients. Otherwise reported as `unchecked`.

MCP: `polynomial_factor`, `polynomial_gcd` and `polynomial_resultant`.

**Accept.**
- Every encoder-2 argument factored.
- $(y+5)^2-(y^3+17)=-(y-4)(y+1)(y+2)$, and the content 2 of $2(y+5)$ split off.

**Size.** M. Spike C first.

### G6 · S-unit and backward 22-term search (P1, M3)

**Build** on G4 and G5, as budgeted jobs:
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

### G7 · Algebraic and elliptic curves (P1, M4)

**Build** an exact Python module:
- Weierstrass curves in the research convention $x^2=y^3+17$.
- Point search by naive height, the group law and torsion (Nagell–Lutz and reduction at good primes).
- Checks of supplied points: on the curve, and of infinite order.
- Miller's algorithm for functions with a prescribed divisor.
- Secant and tangent letters, whose $u(y)^2-f(y)$ is factored by G5.
- $\mathbb Q(E)$ as $\mathbb Q(y)[x]/(x^2-f(y))$.

**Out of scope:** proving that points generate the Mordell–Weil group (this needs descent), and completeness of integral points beyond the searched height.

**Accept.**
- Integral points up to a stated height. A quick scan here gives $y\in\{-2,-1,2,4,8,43,52,5234\}$ with $x=\pm3,\pm4,\pm5,\pm9,\pm23,\pm282,\pm375,\pm378661$ for $y\le10^6$.
- The secant letters $x\pm(y+5)$, $x\pm(2y+1)$ and $x\pm(3y-1)$ factor as expected.

**Size.** M.

### G8 · Parametric linear algebra (P1, M4)

**Build** fraction-free (Bareiss) elimination over $\mathbb Q[\text{parameters}]$ on the G5 polynomial layer. It returns:
- The generic solution $N/d$.
- Every pivot polynomial. Their zero sets are the exceptional strata.
- The identity $AN=d\,b$, checked by exact expansion.

`verifyIdealMembership` is too small for these identities (8 variables, 256 terms), so the identity is checked directly. Re-solving on a chosen stratum is an option.

**Accept.** The quadratic family $f=(1-a)(1-b)t/((t-a)(t-b))$ solved with its strata. This needs a decomposition from G4 or G6 first.

**Size.** M–L.

### G9 · Minimum-support decompositions (P1, M3)

**Today.**
- Campaign 22 finds the support $[54,56,78,86]$ by enumerating column subsets of up to 4 with SymPy rank tests (`campaign22/search.py`, `discover`).
- The LP domain stops at dimension 24 through `exact.mjs`. There is no lattice reduction.

**Build.**
1. **Minimum support with an exhaustion certificate.** Each tested smaller subset carries rank evidence of no gain from appending $z$. Skipped subsets carry the single-appearance rule. The found subset carries a rank-gain certificate. All of this runs as batched G1 or G3 calls.
2. **Exact LP at hundreds of columns.** SciPy HiGHS (already in `[full]`) proposes. Exact rational basis verification checks primal and dual feasibility and complementary slackness. Proofs use `linearProgramCertificate` under the raised linear limits. Small integer programs use branch and bound with LP duals at the leaves.
3. **LLL** with exact rationals. The certificate is a unimodular $U$ with $B'=UB$ and $|\det U|=1$, plus exact size-reduction and Lovász conditions.

**Accept.**
- $[54,56,78,86]$ with an optimality certificate.
- An LP with at least 300 columns, with exact duality.
- LLL on a fixture.

**Size.** L–XL.

### G10 · A claim graph (P1, M2; can start any time)

**Today.**
- `compose_analysis` knows 8 analytic rules ([proof_graph.py:22](../companions/discovery/analysis/proof_graph.py)).
- `verify-conditional` checks one sequent with at most 64 hypotheses ([conditional.rs:17](../companions/proof-verifier/src/conditional.rs)).

**Build** a claim-registry module compatible with `claim-registry-v1` from the research `claims.json`. A claim has an id, `status`, `status_v2`, a statement, dependencies, an artifact and evidence hashes.

The audit reports:
- Missing dependencies and cycles.
- Strong claims that rest on open, conjectured, conditional or refuted claims.
- Unverified citations.
- Violations of the `status_v2` rules.
- Evidence links that do not resolve to store handles or proof receipts.

MCP: `claims_audit` and `claims_explain(id)`.

**Accept.** Output identical to `tests/audit_claims.py` on the research `claims.json`. It should give `audit ok: 77 claims, acyclic` and lines such as `E-LAB rests on unverified citations: I-CUBE, I-LOC`.

**Size.** S–M.

### G11 · Lean and portable proofs at pilot size (P2, M5)

The proof-v1 limits move to M1 (above). Two parts remain.

**Lean adapters for `kernelBasis` and rank certificates.**
- Today `kernelBasis` falls through to `UNSUPPORTED_LEAN_RULE` ([lean-adapter.mjs:1033](../companions/proof-runtime/lean-adapter.mjs)). Only `linearInconsistency` has a bridge (line 999).
- Add Mathlib bridge theorems in [proof-runtime/lean](../companions/proof-runtime/lean) and consumer generation.
- The risk is scale. A check with `--trust=0` cannot use `native_decide`, so a 165 × 160 rational witness must reduce in the kernel. Use integer-scaled sparse data and kernel-reducible checkers. Spike B decides.

**`lean_check(source)`.**
- Today the MCP install has Lean 4.35.0 without Mathlib. `lean_export` performs no Mathlib replay ([formal.py:218–222](../companions/mcp/src/encabulator_mcp/formal.py)), and `lean_replay` compiles 7 named groups.
- This needs pinned Mathlib behind an opt-in installer flag (several GB), the axiom audit of `lean_replay` and a sandbox for untrusted source ([decision 5](#7-decisions-needed-before-building)).

**Accept.** The degree-3 elliptic targets proved to be single three-term relations, checked with `--trust=0`.

**Size.** L for each part.

### G12 · Smith normal form past 128 bits (P2, scheduled in M3)

**Build** in the G3 crate. Hermite then Smith over $\mathbb Z$ with big integers. Bound entries by working modulo a multiple of a nonzero maximal minor (the determinant method).

The certificate is either:
- A `TransformStep` log as in [transform_log.rs](../profiles/integer-lattice/src/transform_log.rs), replayed with big integers.
- Unimodular $U$ and $V$ with their inverses and a checked $UAV=D$.

**Accept.**
- Campaign 22 parity (index $2\mathbb Z$) and the torsion of the 150 × 115 and 156 × 151 span matrices.
- `re2_ranks.py --smith 4` no longer refuses.

**Size.** L.

### G13–G15

- **G13, other fields (P3).**
  - Prime fields mostly exist: `SolutionModule` takes any `u128` modulus, and G3 adds fast 62-bit primes.
  - Extension fields need arithmetic modulo an irreducible polynomial.
  - Factorization over $\mathbb F_p$ follows the G5 pattern.
  - Number fields and function fields of curves are a separate project. Revisit after G7.
- **G14, higher weight (P3).** Generalize G4's coproduct to weight $n$, with relations supplied as input.
- **G15, mining (P2).** Propose recurring sub-combinations of certified decompositions as rewrite candidates. Certify each through G2. Persist them with the admission and reload pattern of the [accumulation companion](../companions/accumulation/README.md).

## 5. Changes that cut across items

- **MCP inventory.** Every new tool needs four things:
  - An example.
  - A probe in [probes.json](../companions/mcp/src/encabulator_mcp/probes.json).
  - A recovery postcondition in [recovery.py](../companions/mcp/src/encabulator_mcp/recovery.py).
  - Reference docs.

  The count 121 is hard-coded in [full_client.py:51](../companions/mcp/tests/full_client.py), [installed_client.py:36](../companions/mcp/tests/installed_client.py), [test_clients.py:175](../companions/mcp/tests/test_clients.py), [README.md](../README.md), [the MCP README](../companions/mcp/README.md), [CAPABILITIES.md](../CAPABILITIES.md) and [CHANGELOG.md](../CHANGELOG.md). Derive it from the catalogue in tests to avoid churn.
- **Packaging.**
  - New engine sources go in the `encabulator_mcp._engine` list in [pyproject.toml](../pyproject.toml).
  - The installer builds the new binary ([full_setup.py](../companions/mcp/full_setup.py) `PROGRAMS`).
  - The Linux bundle's expected binary set in [install.py](../companions/mcp/install.py) changes, so the bundle format version changes.
- **Versions.** MCP 0.5.0. Proof policy v2. Crates per [decision 2](#7-decisions-needed-before-building).
- **CI.**
  - Extend [mcp.yml](../.github/workflows/mcp.yml) with the new tests.
  - Add a lane that runs the brief's §6 acceptance suite against a pinned research commit. The research repository has to export fixtures and switch from `re2` to `encabulator-linear`.
- **Security.**
  - Store quota and hash-only references.
  - Bounded job queue length, with the existing per-worker resource limits.
  - A sandbox for user Lean source.

## 6. Spikes to run in M0

| Spike | Question | Pass means |
|---|---|---|
| A | Time to rank a random 2,000 × 2,000 matrix modulo a 62-bit prime with `u64` arithmetic, and to recheck the minor | Both together under 30 s on 4 cores, leaving room for the G3 target |
| B | Can Lean check the degree-5 `linearInconsistency` witness (165 × 160) with `--trust=0`? | Checked within the 180 s Lean deadline |
| C | FLINT factorization time on every encoder-2 argument, and on G4's enumeration at degree 5 | Seconds, not minutes, per alphabet |

M0 also exports the pilot fixtures from the research repository: J and S for every arm and degree, and the encoder-2 arms, as `sparse-matrix-v1` with SHA-256 sums. It stores them in `qa/integration/beilinson-soule/` with the expected numbers from §1.

## 7. Decisions needed before building

1. **Server state.** Approve a content-addressed store and a job queue, so the server is no longer one-shot? The alternative is the CLI plus stateless MCP tools with inline sparse input up to 256 KiB.
2. **New crate.** Put sparse and big-integer linear algebra (G3, G9 LLL, G12) in a new 13th published package, or inside `arbitrary-precision`, which already pins `num-bigint`? A new package changes the twelve-package release manifest.
3. **python-flint.** Allow python-flint 0.9.0 as an untrusted proposer in the `[full]` extra? The wrapper is MIT-licensed and bundles FLINT, which is LGPL-3.0. Without it, proposals fall back to SymPy, which is slower.
4. **Proof policy v2.** Raise the linear limits and add a gap step, which needs a new qualification epoch? Or keep pilot-size proofs outside proof-v1 as CLI certificates only?
5. **Mathlib and user Lean source** inside the MCP install as an opt-in? Or leave G11's `lean_check` to the research repository's own Lean setup?
6. **Where research operations live.** Make the symbol domain (G4), relation search (G6) and claim audit (G10) engine operators through an extraction contract, or ship them as a research kit under `research/kits`?

## 8. Out of scope

The brief's §5 stands: no feature here proves Beilinson–Soulé. Also out of scope:
- Mordell–Weil generation proofs and completeness of integral points (G7).
- Nonexistence of relations beyond a searched bound (G6).
- Irreducibility in general (G5).
