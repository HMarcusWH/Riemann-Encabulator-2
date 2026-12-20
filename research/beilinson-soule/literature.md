# Literature reconstruction (primary sources actually read)

Text was extracted with `pdftotext` from PDFs fetched in this session. Quotations were checked
against the extracted text. Claims about sources that were *not* read are marked UNVERIFIED in
`claims.json`.

## B. Kahn, *Algebraic K-Theory, Algebraic Cycles and Arithmetic Geometry*, Handbook of K-Theory II.4 (Springer 2005)

Source: https://webusers.imj-prg.fr/~bruno.kahn/preprints/kcag.pdf

- **Conj. 5 (§4.3.4, p. 363):** "For X regular, H^i(X,Z(n)) = 0 for n ≥ 0 and i < 0 (even for i = 0
  when n > 0)."
- **Lemma 6:** BS ⇔ BS for all fields ⇔ BS for all finitely generated fields ⇔ BS for regular schemes
  of finite type over Spec Z. The proof uses the Gysin sequence (4.14) and continuity under filtered
  limits.
- **Lemma 7:** With rational coefficients, the conjecture is equivalent to BS for smooth projective
  varieties over Q (via Hironaka) or over F_p (via de Jong), or for semistable models over Z.
- **p. 365:** "true for n = 0 because Z(0) = Z and for n = 1 because Z(1) ≃ G_m[−1]". It is also
  true for X finitely generated over Z of Krull dimension ≤ 1 (Lemma 41).
- **Conj. 8 (Merkurjev–Suslin rigidity):** H^1(X_0,Z(n)) ≅ H^1(X,Z(n)) for n ≥ 2. This is a
  companion conjecture.
- **Conj. 17 (Beilinson–Lichtenbaum), Thm 19** (Conj 16 ⇔ Conj 17; Suslin–Voevodsky in
  characteristic 0, Geisser–Levine in general), **Thm 21** (Voevodsky, ℓ = 2).
- **Lemma 24:** "Under Conjecture 17, Conjecture 5 is equivalent to Conjecture 5 tensored by Q." The
  reasoning is H^i(X,Z/m(n)) = 0 for i < 0. Conj. 17 is now known, so this is unconditional; see X1.
- **Conj. 36 (Bass):** K_i(X) is finitely generated for X of finite type over Z. **Conj. 37
  (motivic Bass)**, and **Prop. 38**: Conj. 37 holds for n ≤ 1, and Quillen proves Conj. 36 for
  dim ≤ 1.
- **Thm 39 ([87], Kahn 1996 preprint):** "Conjecture 36 ⇒ Conjecture 5". The sketch proves
  Conj. 37 ⇒ Conj. 5 over Z[1/2]. It uses finite generation over Z_(2) and 2-divisibility for i < 0
  (from Thms 19 and 21), then Nakayama. For i = 0 it needs "a dyadic argument using that K contains
  only finitely many roots of unity". **The full preprint [87] was not read.**
- **Lemma 41:** BS holds for dim X ≤ 1. Kahn gives three proofs: Borel + Soulé, Borel–Yang, and
  Thm 39.
- **§4.9.1:** Kahn says he "now doubt[s]" that the motivic Bass conjecture holds.

## F. Déglise, *Generic motives and motivic cohomology of fields*, arXiv:2408.06233 (v3, 2025; Indag. Math.)

- **Intro §1.2:** BS for smooth X over k; "Using the coniveau spectral sequence, this conjecture can
  be reduced to the case of arbitrary function fields."
- "rational motivic cohomology of fields is known for finite fields and global fields": δ(K) ≤ 1.
- **(1.2.vanish), Thm 5.1.1:** For a number field K, H_B^{n,i}(K) = 0 unless n = i = 0 or n = 1.
  This is due to Borel, with weights by Beilinson. Rapoport compared the regulators; Burgos [BG02]
  corrected a factor of 2.
- **Conj. 5.2.6 / Conjecture D:** H^{n,i}(K) = 0 unless n = i = 0 or n ∈ [1, δ(K)]. It "holds for
  fields K and K(t) such that δ(K) ≤ 1". This is the source of the Q(t) positive control.
- **§5.2.7:** Strong and weak forms. **§5.2.10:** BS ⇔ a motivic t-structure on rational Tate motives
  with weight filtration (Levine 1993, Th 4.2). This is why Route G is circular.
- **Theorem B:** For n ∈ [2, δ(K)] and i ≥ n, the groups have infinite rank, of cardinality card(K).
  So motivic cohomology of fields is *large* in degrees ≥ 2, and no finiteness can be expected there.

## M. Levine, *Motivic cohomology* (EMS Press survey chapter)

Source: https://ems.press/content/book-chapter-files/33189

- **p. 2051:** "The stronger vanishing posited by axiom (iii) above (with Q-coefficients) is the
  Beilinson–Soulé vanishing conjecture, and even the weak version is only known for weight n = 1
  (for which the strong version holds)." This establishes that weight 2 is open in general.

## Other names in the mission (not read; used only through the sources above)

| Name | What was used, and from where |
|---|---|
| Beilinson, Soulé | The conjecture's origin (Kahn footnote 1: formulated via the γ-filtration) |
| Quillen, Borel | Finite and number fields (via Kahn and Déglise) |
| Bloch, Levine | Higher Chow comparison; Tate-motive t-structure (via Déglise) |
| Suslin, Voevodsky, Geisser | Thms 19 and 21 (via Kahn) |
| Goncharov | Polylogarithmic complexes. **Not read**; no claim depends on them |

A search for weight-2 results ("H^0(F,Z(2)) = 0 for all fields") found no source asserting this. It
is consistent with Levine's statement. Search results used:
[Déglise arXiv](https://arxiv.org/abs/2408.06233), [Levine EMS](https://ems.press/content/book-chapter-files/33189),
[Semilocal Milnor K-theory (IMRN 2023)](https://academic.oup.com/imrn/article/2023/24/22069/6936625).
The last of these was not read beyond the search snippet.
