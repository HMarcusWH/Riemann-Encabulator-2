# Soundness of typed analytical composition

This module formalizes a finite proof graph with typed edges and explicitly tracked mathematical assumptions. It imports Lean's Init library. Its soundness proof uses induction on the declared node order. The statement types were elaborated with warnings treated as errors and hashed locally before writing the proof bodies. The hash identifies the exact statement file. It supplies no third-party timestamp or review. [Frozen statements](Targets.lean) · [Statement digest](Targets.sha256)

The design follows the typed premise bridges and topological induction in the pinned PermanssonLean pipeline theorem. Here the local checks remain premises, and external assumptions propagate through the dependency graph so that the terminal theorem can distinguish conditional and closed conclusions. [PipelineSoundness.lean at 5d151133](https://github.com/HMarcusWH/PermanssonLean/blob/5d15113348be61000e2bf764a3eaf1fd88c10099/PermanssonResearch/Composition/PipelineSoundness.lean)

## Theorems

| Declaration | Guarantee |
| --- | --- |
| noCycles | Every dependency edge leads to a strictly earlier node. A nonempty path cannot return to its start. |
| inheritsTransitiveAssumptions | Every unresolved assumption of an ancestor remains in the unresolved set of its descendants. |
| conditionalSound | For any selected node, valid receipts on its backward dependency cone plus truth of all its unresolved assumptions imply its declared conclusion. |
| closedSound | For a node with an empty unresolved set, valid receipts on the same cone suffice to imply the conclusion. |

A local rule takes a proof of receipt validity, proofs of its explicitly declared local assumptions, and proofs of the premises it requires from its parents. Each edge must prove a semantic implication from its parent's actual conclusion to its own required premise. Strictly earlier parent indices justify induction. The inclusion of local assumptions at the current node and unresolved assumptions at its parents provides exactly the hypotheses needed in the induction. Treating assumptions as predicates permits arbitrary semantic types and does not require decidable equality. An implementation can combine lists by set union and preserve soundness. A conservative superset of assumptions also meets the theorem.

## Relationship to the software

The mathematical model corresponds to an independently supplied ordered claim plan. A leaf denotes its original typed goal. A derived node denotes its rule's exact conclusion, and an earlier node can support it only through a sound checked transport. The graph's unresolved payload is interpreted as the mathematical premises on which success depends. For a cached receipt, the same receipt-validity premise applies. Reuse requires a receipt that still binds to the same original goal and admissible rule.

The theorems assume sound rule validators, sound transports, and faithful interpretation of the supplied assumption propositions and receipt claims. Running the graph checker alone cannot supply those independent facts about an analytical source. The declarations cover the composition principle. JSON decoding, digests, exact arithmetic, concrete analytical enclosures, local rule soundness, and a Lean refinement of the Python checker are separate obligations. In particular, a conditional finite Weil result may be propagated only with its source assumptions until a corresponding source rule has established them.

The separate matrix transfer module proves the bound from componentwise entry enclosures and the strict rational midpoint lower bound to the corresponding strict lower inequality for the original finite real form. [Matrix transfer proof](source-transfer/README.md)

## Reproduce

Use the actual Lean executable from toolchain 4.33.0-rc2 with compiler revision d8b18978322de05a8f3dba51ef03cf5461676c17, and its sibling leanchecker. No Lake dependencies are required. Run these commands from this directory. The output directory in the final two commands must be new.

~~~text
python -B replay.py audit
python -B replay.py run PATH_TO_LEAN FRESH_RECEIPT_DIR
python -B replay.py audit FRESH_RECEIPT_DIR
~~~

The driver checks the exact target and dependency digests, elaborates Targets.lean, compiles the target definitions and proof bodies together with warnings treated as errors, and runs stock leanchecker on the compiled module in a separate process. The compiler reported no axioms for all four declarations. Offline audit checks the retained source and receipt hashes and requires the recorded kernel replay marker. A fresh run repeats compilation and replay. Both processes use the same installed Lean toolchain. [Dependency lock](dependencies.json) · [Verification receipt](verified/runs.json) · [Lean validation reference](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)
