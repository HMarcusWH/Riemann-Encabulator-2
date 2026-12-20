# Countermodels (abstract); each refutes a proposed *deduction*, not the conjecture

| Id | Refutes the deduction | Where |
|---|---|---|
| CM-1 `BS.fakeModel` | "weights 0/1 + number fields + localization + curve decomposition ⇒ BS" | `lean/BSCountermodel.lean` (kernel-checked) |
| CM-2 square-zero λ-ring | "Adams/λ-identities exclude forbidden classes" | proofs/P3 X2; engine call E3 |
| CM-3 uniquely divisible summand | "finite-coefficient / étale data exclude counterexamples in p < 0" | proofs/P3 X1-CM |
| CM-4 weight-3 iteration | "the Q(t) argument iterates to K(t₁,t₂) in all weights" | lean `weight3_step_requirement`; `experiments/devissage-unconditional.json` (PT2, q = 3 open) |
| CM-5 Q-vector-space Bass weakenings | "a weaker finiteness than Bass suffices for fields" (it is equivalent to BS) | proofs/P3 X3 |

No counterexample to Beilinson–Soulé itself was constructed or suspected.
