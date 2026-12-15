# Why one vector per slot suffices

The theorem `EncabulatorSlotSum.slotSumSound` proves that composing the slot sums gives the sum of all ordered words. It covers arbitrarily many finite slots. Each slot can have a different list of choices, including repeated actions. The proof requires commutative addition of vectors and zero-preserving additive actions. The actions may fail to commute with one another.

For an initial vector $x_0$ and a list $S_t$ of actions at each slot, the recurrence is

$$
x_t=\sum_{a\in S_t}a(x_{t-1}).
$$

The theorem gives the following identity, counting choices by position and applying the first letter first.

$$
x_m=\sum_{(a_1,\ldots,a_m)\in S_1\times\cdots\times S_m}
a_m(\cdots a_1(x_0)\cdots).
$$

[Targets.lean](Targets.lean) defines both sides independently. `runSlots` carries a running vector. `words` enumerates the Cartesian product, and `runWord` applies a selected word to the original input. With no slots there is one empty word, which leaves the input unchanged. An empty list of choices produces a zero sum. [Proofs.txt](Proofs.txt) proves that each remaining sequence of slots preserves sums. Induction then expands the choices at the first slot and concatenates the ordered suffixes without swapping any actions.

## Connection to the strategy

For rational matrices a choice can act by $v\mapsto c_{t,i}A_i v$. The definition `weighted` composes a letter with any additive weight action. The case $c_{t,i}=1$ handles unweighted masks. Supplying `slotWeights` makes each word's coefficient the product of its chosen slot factors. An arbitrary table of weights indexed by entire words needs a separate factorization argument.

The [constructor](../commuting_words.py) applies the weighted matrix sum at each slot. The [checker](../word_check.py) separately sums the individual actions and checks each supplied prefix. The Lean theorem proves the algebra behind that recurrence. The implementation's limits of ten slots and 1,048,576 choices of word are resource policies. Decoding the input, exact matrix arithmetic, certificate validation and the correspondence of either program with Lean remain separate from this theorem.

## Replay

The [dependency lock](dependencies.json) pins Lean 4.33.0-rc2 with only `Init`. Use the actual Lean executable with its sibling `leanchecker`. Run from this directory and choose a fresh receipt path.

~~~sh
python3 -B replay.py audit
python3 -B replay.py run PATH_TO_LEAN FRESH_RECEIPT_DIR
python3 -B replay.py audit FRESH_RECEIPT_DIR
~~~

The offline audit checks the [statement digest](Targets.sha256), source and driver hashes, recorded commands, outputs and [receipt](verified/runs.json). A fresh run elaborates the target, compiles the complete proof with warnings treated as errors and checks the resulting module in a separate process. The repository's discovery replay selects this group as `slot-sum`.
