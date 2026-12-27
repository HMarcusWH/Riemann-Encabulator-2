# Common scales and triangular substitution

These [five statements](Targets.lean) abstract two parts of the [sixth Zeta-23 route](../../../docs/sixth-route-investigation.md). The [proofs](Proofs.txt) use Lean's `Init` only. The arithmetic suppliers in Zeta-23 remain outside this group.

## When two bounds exclude excess

A scale has a natural height and its own type of witnesses. An eventual claim holds at every scale above some cutoff. A frequent claim has a witness above every cutoff. This distinction matters even when two scales have the same height.

At a fixed price, `Upper` gives a cap for each budget. Eventually, on any scale with excess, **every** allowed witness has gain at most that cap. `Lower` first fixes a budget. For every requested gain, **every sufficiently large** scale then has some allowed witness attaining at least that much.

- `commonTail` combines any finite list of eventual requirements into a single eventual requirement. The list may be empty or contain duplicates.
- `eventualNoExcess` chooses the lower budget, obtains the upper cap, then requests a gain outside the cap. On the common tail, applying the cap to that specific witness would contradict transitivity. The comparison needs only transitivity and a value outside each cap.
- `excludeFrequent` uses the price supplied by the upper theorem when the lower theorem works at every price. Frequent excess supplies a scale beyond the common cutoff, so the two suppliers together rule it out.

The [controls](Controls.txt) show that excess can still occur at small heights. They also exhibit two disjoint cofinal sets, bounds that use different prices, and a lower budget chosen after the requested gain. The latter two examples admit frequent excess.

## Why substitution works

Write the rows in dependency order, reversing them for an upper bidiagonal matrix. With previous value $a$ and right side $b$, a step computes the next value $x$ and a row reconstructs $b$. For $d x + e a = b$ over a field with $d \ne 0$, use $(b-ea)/d$ for the step.

`substitutionSolves` lifts the identity $\mathrm{row}(a,\mathrm{step}(a,b))=b$ to any list and boundary value. `substitutionUnique` uses the reverse identity to show that any list giving that right side equals the computed list. The signed control evaluates both directions for $d=-1$, $e=1$ over the integers. Applying the theorems to a different scalar system requires the corresponding row identities. The [strategy](../strategy/displacement.py) and [independent verifier](../strategy/displacement_verify.py) separately enforce representation and resource limits.

## Reproduce the checks

For a fresh check with the [MCP compiler](../../mcp/FORMAL.md#replay-the-repository-proofs), call `lean_replay` with `{"group":"gain"}`. Lean 4.37.1 should report ten declarations, all with empty axiom lists. The standalone procedure below adds a second replay with the pinned distribution’s `leanchecker`. Both procedures use the same targets, proof bodies and controls.

Use the [pinned Lean 4.33.0-rc2 distribution](dependencies.json) and its sibling `leanchecker`. From this directory, choose a fresh output directory and set `LEAN` to the actual compiler executable.

```sh
python3 -B replay.py audit
python3 -B replay.py run "$LEAN" "$FRESH_DIR"
python3 -B replay.py audit "$FRESH_DIR"
```

The [driver](replay.py) checks the [target digest](Targets.sha256), source and driver hashes, dependency lock, commands and exact log contents against the [receipt](verified/runs.json). A fresh run elaborates the targets, compiles the proofs and five controls with warnings treated as errors, checks the [axiom reports](verified/compile.log) and [replays the module](verified/recheck.log) in a second process. It verifies the mathematical statements under their explicit hypotheses. It makes no claim of program equivalence or of a new check of the Zeta-23 endpoint.
