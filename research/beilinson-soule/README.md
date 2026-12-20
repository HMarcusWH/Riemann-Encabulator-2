# Beilinson–Soulé vanishing: research workspace

**Target:** rational Beilinson–Soulé vanishing for fields: H^p(F,Q(q)) = 0 for p ≤ 0, q > 0.

**Outcome:** the conjecture is **not** proved. Start with [`final-report.md`](final-report.md).

## Headline results

- **Theorem A.** Weight-2 vanishing passes to every purely transcendental extension, and descends to
  finite subfields. Example: all geometrically unirational function fields over number fields satisfy
  weight-2 BS. See `proofs/P1-theorem-A-weight-two.md`.
- **Theorem H.** In characteristic 0, BS ⇔ Hom(M₁(C),Q(q)[p]) = 0 for all curves C over all finitely
  generated fields (q ≥ 2, p ≤ 0). The first open case is weight 2 for curves of genus ≥ 1 over number
  fields, e.g. K_4(E)_Q^{(2)} for E/Q. See `proofs/P2-theorem-H-curve-reduction.md`.
- **Exclusion principles X1–X5.** Finite coefficients, the formal Adams/λ-structure, divisibility
  weakenings of Bass, and the structural dévissage inputs each provably cannot close the gap. See
  `proofs/P3-exclusion-principles.md`.
- **Stacked engine campaign** (`stack/`, `proofs/P5`): Lemma R (regulator annihilation) and X6. The stack reaches a fixed point: α is never forced except under circular links.
- **Correction.** Q(t) *does* satisfy BS. The earlier assessment in this session was wrong. See
  `proofs/P0-Qt-positive-control.md`.

The novelty of A and H is **unverified**. Several standard inputs are cited without verified theorem
numbers; `tests/audit_claims.py` lists them for each claim.

## Layout

| Path | Contents |
|---|---|
| `target.md`, `literature.md`, `known-results.md`, `dependency-graph.md` | Normalization, sources with quotations, known cases, dependency graph |
| `claims.json` | 41 claims, each with status, hypotheses, dependencies, artifact, scope and limitations |
| `obstruction-registry.json` | OB-1 … OB-7 |
| `rounds/` | Six research rounds |
| `research-log.md` | Chronological log, including errors found and fixed |
| `proofs/` | P0–P4 |
| `lean/` | `BSSkeleton.lean` (Theorems A and H, abstract), `BSCountermodel.lean` (consistency model and countermodel) |
| `adapters/` | `devissage.py` (rule fixpoint and frontier), `coniveau.py` (E₁ support calculus) |
| `experiments/` | Adapter outputs; `engine-calls.json` (every encabulator call with inputs and outputs) |
| `certificates/` | Lean axiom report |
| `counterexamples/` | Countermodels to proposed deductions |
| `manuscript/` | Draft write-up of the standalone theorems |
| `tests/` | Regression tests and claim audit |

## Reproduce

Run these from the repository root after `python3 -I companions/mcp/install.py --full`, which provides
the Lean 4.35.0 binary under `.mcp-local/`:

```bash
research/beilinson-soule/run_all.sh
```

```bash
python3 -I research/beilinson-soule/tests/audit_claims.py
```

Set the `LEAN` environment variable to use another `lean` 4.35.0 binary. The `exact_matrix` calls
E1–E4 can be replayed with any encabulator MCP client, using the inputs stored in
`experiments/engine-calls.json`.

## Representation taxonomy (README section 5 of the mission)

| Type | Artifacts here |
|---|---|
| 1. Exact representation | none: motivic cohomology itself is not computed |
| 2. Faithful finite subcomplex | none |
| 3. Finite truncation | E1, E2, E4 dimension models; the dévissage engine's degree and weight window |
| 4. Abstract model | Lean `CurveSetting` / `LineSetting`; dévissage rules; coniveau support calculus; the square-zero λ-ring |
| 5. Heuristic | none used as evidence |

Every computation is about types 3 and 4. Each conclusion about real motivic groups passes through a
written bridge proof in `proofs/`.
