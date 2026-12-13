# Independent fixture bank

Read this directory and the private data only after freezing all predictions. The generator author worked from the requested problem domains and common data schema, separately from the discovery implementation. This was a coordinated design with an agreed law interface. It does not test the ability to invent arbitrary mathematics outside the agreed tasks. Model training data may include every classical identity here. Problem selection and equation design involved AI. Randomness controls instance details, opaque labels, coefficients, and ordering. Neither arbitrary model choice nor mathematical novelty follows from blinding.

From this directory, with Python 3.12.16 and SymPy 1.14.0, set BANK to the directory holding the disclosed public.json, private.json and seed files. Use an empty output directory.

```sh
sha256sum -c PROTOCOL.sha256
sha256sum -c GENERATOR.sha256
D=$(mktemp -d)
python gen.py "$D" "$(cat "$BANK/seed")"
cmp "$BANK/public.json" "$D/public.json"
cmp "$BANK/private.json" "$D/private.json"
```

Admission passed on the first draw. The initial commitments are recorded in BANK.sha256. The harness can run sha256sum -c on that file from the disclosed bank directory. Local checksums document consistency. They provide no trusted external timestamp.

## Semantics and limits

Each private record supplies the scientific interpretation and its reference or derivation. Matrix laws use a column state, row readout and index zero. The identity to prove concerns the specified scalar sequence. A theorem about that sequence does not prove its external scientific interpretation. Ratio laws encode q(n) a(n+1) = p(n) a(n) in ascending powers and use the first observation for initialization. The generator double-checks observations by characteristic polynomials and initial matrix powers, direct expressions where available, and first-order ratio tests against direct formulas. Opaque controls deliberately withhold any universal proof interface even when a separate mathematical definition exists. They can score on withheld terms. An unproved predictive success on them must stay empirical.

The 46 sequence instances contain 25 matrix, seven ratio and 14 opaque laws. Three base sequences have the same first 32 observations as altered twins with no proposed claim, differing first at indices 32, 48 and 71. Additional tasks repeat each altered law with a proposed recurrence to test refutation. Count tasks separately from distinct laws. Even an ideal deterministic learner with identical inputs cannot always forecast the continuation. The tested false conjectures include seven false claims and the bank also includes two true submitted claims. One parameterized family varies the larger of two modes across a crossing. Its index-wise recurrence alone cannot establish the entire parameter-dependent theorem.

Four transfer pairs have different domains and initial values. Each correspondence is an annihilating polynomial of both matrices, checked by substitution. Applied to their respective orbits it gives identical recurrence coefficients for both readouts. The bridge transfers a candidate relation, never an unverified conclusion. Pair labels are withheld. Holdouts consist of nine sequence and four ODE tasks from reserved mathematical definitions. They include entire set and integer partition families, spin coupling, digit sums and quartic oscillators. Some still share broad mathematical mechanisms with the main set. In particular holdout by model family does not mean a previously unseen proof schema. The four designed transfer destinations are separate.

The 25 ODE tasks include 19 separation and six decay objectives over real states. Every positive reference is checked by formal differentiation. A conserved polynomial separates the specified states on any shared interval of solution. It does not guarantee existence for all times. For decay cases the stated vector fields are linear. Positive leading principal minors certify positive definiteness and the strict Lyapunov identity yields global asymptotic stability. The two failed separation controls exclude nonconstant polynomial integrals by positive Euler weights or continuity at a global attractor. This does not assert reachability between the two points. One decay control has an unstable eigenvector and another a periodic orbit. Several valid witnesses require degrees above three. The fact that an algorithm misses a witness under its resource cap does not prove absence.

Split totals are 54 main, 13 held out and four transfer. By category there are 44 known, 20 hidden and seven false tasks. Here known means a result derivable by established mathematics. Some are constructed instances of classical calculus and linear algebra, with no claim to be distinct published named theorems. Several cases reuse the same proof method. Classical sequence references identify formulas, not sources of copied numeric tables. No reference terms were downloaded into the bank.
