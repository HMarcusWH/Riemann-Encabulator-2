# Final report — Beilinson–Soulé research mission

**Bottom line.** The conjecture is **not** proved. Success levels S1 and S2 were not reached in an
established way. The strongest defensible results are:

- an unconditional weight-2 result for a class of fields beyond those the sources read here state
  (S2-candidate, pending novelty review);
- an equivalence reducing the conjecture to h¹ of curves over finitely generated fields
  (S3-candidate);
- a set of proved exclusion principles (S4);
- a reusable dévissage engine with Lean skeletons (S6).

The precise blocking problem is OB-1.

## 1. Previously established mathematics (cited, not re-proved)

- Weights 0 and 1 for all regular schemes (Kahn p. 365; Levine p. 2051).
- Number fields, finite fields and global fields (Borel–Beilinson, Quillen, Harder; Déglise).
- K(t) with δ(K) ≤ 1 (Déglise §5.2.6).
- Reduction to finitely generated fields and to regular schemes of finite type over Z (Kahn Lemma 6),
  and to smooth projective varieties (Kahn Lemma 7).
- Bass ⇒ BS (Kahn Thm 39; only the sketch was read).
- BS ⇔ a t-structure on Tate motives (Levine 1993, via Déglise).
- Status: even the weak form is known in general only in weight 1 (Levine).

## 2. Independently reproduced results

- **P0:** BS(K(t),q) for all q, K algebraic over Q. This includes the **correction for Q(t)**: my
  first answer wrongly called it unresolved.
- **X1:** integral ⇔ rational for fields (Kahn Lemma 24, now unconditional).
- Kahn's Lemma 6 bookkeeping, through the coniveau support enumeration.

## 3. New computational evidence (encabulator and workspace adapters)

| Id | Tool | Result | Meaning |
|---|---|---|---|
| E1 | `exact_matrix` observe | forced, λ = (1,−1,1,1) | Theorem H step: the only obstruction is h¹ |
| E2 | `exact_matrix` observe | ambiguous, direction (0,1,0,1,1) | the escape route is exactly the h¹ coordinate |
| E3 | `exact_matrix` observe | ambiguous, direction (0,1,0,0) | Adams constraints cannot exclude forbidden weights |
| E4 | `exact_matrix` observe | forced, λ = (1,1,1) | Q(t) positive control |
| E5 | Lean 4.35.0 (full install) | 7 declarations; axioms only `propext`, `Quot.sound` | abstract skeletons of A and H, plus a consistency model and a countermodel |
| E6 | `devissage.py`, `coniveau.py` | frontier map; 80/80 coniveau cases pass | see below |

All of these concern finite truncations or abstract models. The bridges to the real groups are the
proofs in `proofs/`. None of them is a proof about the real groups by itself.

The unconditional frontier from E6:

| Field class | Proved for weights |
|---|---|
| NF, PT1, FS1 | all |
| PT_m, FS_m (any m) | ≤ 2 |
| FG with δ ≥ 2 | ≤ 1; open from weight 2 |

## 4. Candidate original lemmas (novelty unverified)

- L1 in the form with a degree bound N (the weak/strong bookkeeping).
- H4: BS(K(t₁,t₂),3) needs only the *weak* weight-2 h¹ statement.

## 5. Proven results that may be original (subject to novelty review)

- **Theorem A / A3 / A4.** BS in weight 2 for every purely transcendental extension of a field
  satisfying BS in weight 2. Hence weight 2 holds for function fields of geometrically unirational
  varieties over number fields, in every dimension.
- **Theorem H.** In characteristic 0, BS ⇔ Hom(M₁(C),Q(q)[p]) = 0 (q ≥ 2, p ≤ 0) for all curves over
  all finitely generated fields. It refines level by level (H-d) and weight by weight (H-2), and it
  classifies minimal counterexamples (H5).
- **Exclusion principles X1–X5**, including the kernel-checked countermodel X4.

These are proved modulo standard inputs whose exact references were **not verified**: the Gysin
sequence, homotopy invariance, decomposition of curve motives, cancellation, and transfers. They are
listed per claim by `tests/audit_claims.py`.

## 6. Conditional reductions

- **H3:** if ★ holds for curves over number fields, then BS holds for every finitely generated field
  of δ ≤ 2, in all weights.
- **H4:** if weak weight-2 ★ holds for curves over number fields, then BS(K(t₁,t₂),3).

## 7. Remaining open obligations

| Id | Obligation |
|---|---|
| OB-1 | Hom(M₁(C),Q(2)[p]) = 0 for p ≤ 0, C of genus ≥ 1 over a number field. The smallest instance is K_4(E)_Q^{(2)} = 0 for E/Q elliptic. This is the first genuine obstruction |
| OB-2 | The same at every level δ(E) = d |
| OB-4 | The integral degree-0 piece of the Bass route |
| OB-5 | The characteristic-p version of Theorem H |
| OB-6 | Route C (cycle-level contractions), which is undeveloped |
| — | Verification of the exact references for I-GY, I-HI, I-DEC, I-CAN and I-TR |
| — | Expert novelty review of Theorems A and H |

## 7b. Stacked engine campaign (Round 7, `proofs/P5`, `stack/`)

| Run | Engine verdict | Meaning |
|---|---|---|
| S0 | ambiguous, escape e_α | Known realizations and specializations leave α free |
| S1a | forced 0 | Borel injectivity plus regulator multiplicativity force every Borel pairing to 0. This is **Lemma R**: for smooth projective X over a number field, π_*(α∪γ) = 0 for every BS-range α and every γ. Consequence **X6**: no pairing to the base detects such classes |
| S1b | ambiguous, escape e_α | α is still free |
| S2a, S2b | forced | Only under injectivity links into groups known to vanish. By Proposition L these links are equivalent to the conclusion, so the verdicts are circular |

**Fixed point (OB-8).** The remaining known injective maps (generic point, finite base change)
only rename α. The stack cannot advance without a genuinely new injectivity or vanishing theorem.

## 8. Strongest defensible conclusion

Rational Beilinson–Soulé remains open. The work here gives three things:

1. Weight-2 vanishing for a class of fields of unbounded transcendence degree, beyond δ ≤ 1 and
   K(t): purely transcendental extensions of algebraic fields and their finite subfields.
2. An exact reformulation: the conjecture is equivalent to motivic-cohomology vanishing for h¹ of
   curves over finitely generated fields. The first open case is weight 2 for curves of positive
   genus over number fields.
3. Proofs that finite-coefficient methods, formal Adams/λ-arguments and divisibility weakenings of
   Bass cannot by themselves close that gap. Neither can the structural dévissage inputs, as shown by
   the Lean countermodel.

The decisive missing mathematics is a vanishing theorem for
Hom_{DM(K,Q)}(h¹(C), Q(2)[p]), p ≤ 0, for curves over number fields. It would need genuinely
arithmetic input, of the kind Borel's theorem supplies for Tate motives over number fields.
