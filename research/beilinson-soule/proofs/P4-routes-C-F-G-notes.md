# P4 — Routes C, F and G: findings and barriers

## Route C — higher Chow complexes

- **Reindexing:** CH^q(F,n)_Q ≅ H^{2q−n}(F,Q(q)). The forbidden region n ≥ 2q is exactly p ≤ 0.
- **Weight-1 positive control:** z^1(F,•) has homology only in degree n = 1 (F^×). This is the
  weight-1 fact I-W1; the explicit cycle-level statement is cited from memory and not verified here.
- **Universal contraction.** Mission Route C asks for h with dh + hd = id in degrees n ≥ 2q. Three
  barriers stand in the way:
  1. Bloch's complexes are not functorial for arbitrary morphisms, because pullback needs moving
     lemmas. So a contraction "natural in F" has no evident domain of definition.
  2. A contraction defined over Z and natural for field extensions would, by X1, give *integral*
     vanishing. That is consistent, but stronger than the target, so no simplification is gained.
  3. By Theorem H, any contraction must in particular kill the classes coming from Hom(M₁(C),Q(q)[p])
     for curves C. Those classes have no Tate-type description, so the contraction cannot come from
     the combinatorics of □^n alone. That combinatorics only sees Tate motives, where the conjecture
     holds as the number-field case.
- **Status:** no candidate contraction was found, and no finite cycle computation was run. This is
  recorded as OB-6. This route is the least developed one in the workspace.

## Route F — spectral sequences

- **Coniveau.** `adapters/coniveau.py` enumerates the E₁ terms
  ⊕_{x∈X^(a)} H^{b−a}(κ(x),Q(q−a)) for X smooth of dimension ≤ 4, weights ≤ 5 and −3 ≤ p ≤ 0. Given BS
  in lower transcendence degree, every term with a ≥ 1 that touches total degrees p or p+1 vanishes,
  in all 80 cases. So H^p(X) ≅ H^p(k(X)) holds on the E₁ page, with no extension problems. This is
  the bookkeeping behind Kahn's Lemma 6 and Theorem H.
- **Motivic → K-theory spectral sequence.** Rationally it degenerates, because of the Adams
  decomposition. The forbidden region n ≥ 2q is not acted on by differentials rationally, so no
  "impossible differential" exclusion is available rationally. Integrally the differentials are
  torsion, and by X1 torsion cannot detect the obstruction.
- **Conclusion:** spectral-sequence exclusion reduces BS to the generic-point term. It produces no
  contradiction for a nonzero generic class.

## Route G — motivic and polylogarithmic structures

- Tate motives over K have a t-structure if and only if BS holds over K (Levine 1993, Th 4.2, via
  Déglise §5.2.10). Using MTM(K), or the Bloch–Kriz Lie coalgebra as a description of motivic
  cohomology, is therefore **circular**.
- Goncharov's polylogarithmic complexes. The comparison theorems were not read, so no claim depends
  on them. They concern weights where the conjectured complexes are concentrated in degrees ≥ 1. If
  they were known quasi-isomorphic to Q(q), BS in that weight would follow at once. The obstruction
  is exactly that comparison, which is open in general.
- By Theorem H, the relevant objects in the first open case are *not* Tate: they are h¹ of curves.
  So constructions confined to mixed Tate motives cannot reach OB-1, even before circularity is
  considered.
