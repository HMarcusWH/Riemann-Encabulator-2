# Ordered sums with slot, state and dense weights

Six theorems in the `EncabulatorSlotSum` namespace cover algebraic identities shared by the ordered-word strategies. [Targets.lean](Targets.lean) specifies the operations and identities. [Proofs.txt](Proofs.txt) proves them using only Lean's `Init`. The [compilation log](verified/compile.log) records the axiom audit for each theorem.

## One vector per slot

`slotSumSound` equates slot composition with the sum of all ordered words. Each slot can have a different list of choices, including repeated actions. The proof requires commutative addition of vectors and zero-preserving additive actions. Operators may fail to commute with one another.

For an initial vector $x_0$ and a list $S_t$ of actions at each slot, the recurrence is

$$
x_t=\sum_{a\in S_t}a(x_{t-1}).
$$

The theorem gives the following identity, counting choices by position and applying the first letter first.

$$
x_m=\sum_{(a_1,\ldots,a_m)\in S_1\times\cdots\times S_m}
a_m(\cdots a_1(x_0)\cdots).
$$

With no slots there is one empty word, which leaves the input unchanged. An empty list of choices produces a zero sum. For rational matrices, a weighted choice acts by $v\mapsto c_{t,i}A_i v$. This is the model for `slotWeights`. Each word's coefficient is the product of its chosen slot factors.

## Finite-state weights

For `weightTrain`, each choice $i$ at slot $t$ carries a matrix $G_{t,i}$ indexed by source and destination state. The initial state has $v_{0,0}=x$ and all other coordinates zero. The [constructor](../weighted_words.py) applies the letter to each incoming vector before multiplying by transition weights. The [checker](../word_check.py) mixes the vectors before applying the letter. `mixFirstSound` identifies the two updates at each destination $b$.

$$
v_{t,b}
 =\sum_i\sum_a G_{t,i}[a,b]\,A_i v_{t-1,a}
 =\sum_i A_i\left(\sum_a G_{t,i}[a,b]\,v_{t-1,a}\right).
$$

`stateSumSound` and `stateCheckSound` prove the whole recurrence for the constructor and checker respectively. For a word $w=(i_1,\ldots,i_m)$, `rowProduct` starts at the row vector $e_0$ and multiplies the transition matrices from left to right. Both theorems equate every destination with the corresponding weighted sum.

$$
v_{m,b}=\sum_w (e_0G_{1,i_1}\cdots G_{m,i_m})_b
  A_{i_m}\cdots A_{i_1}x.
$$

Lean represents state vectors as functions on natural indices. Each entry supplies its finite incoming width. A rectangular transition table can be extended by zero outside its specified dimensions. The runtime starts and ends with width one, so the returned vector is at destination zero. This argument also applies to every prefix. The proof uses the scalar action laws in `Scalars` and the compatibility of each operator with scaling in `LinearLetter`. Ordinary rational vector spaces with linear operators satisfy these assumptions.

## Arbitrary dense weights

`splitEnumerationSound` proves that splitting a list of masks at any boundary gives exactly the original list of words when prefix choices come first and suffix choices vary fastest. This is equality of ordered lists, including multiplicities. `denseSplitSound` allows arbitrary prefix and suffix labels. Positions with identical operators can still carry different weights.

For a prefix $p$, suffix $s$ and table entry $w_{p,s}$, the two stages of the streamed calculation satisfy

$$
\sum_s A_s\left(\sum_p w_{p,s}A_p x\right)
=\sum_p\sum_s w_{p,s} A_s(A_p x).
$$

Here $A_p$ and $A_s$ denote the ordered actions of entire subwords. Linearity distributes the suffix action and commutativity of addition exchanges the summation indices. The operators remain in their original order. This identity requires no matrix factorization of the table.

## Concrete controls

[Controls.txt](Controls.txt) checks two noncommuting shears, $L(x,y)=(x+y,y)$ and $R(x,y)=(x,y+x)$, from $(0,1)$ using natural numbers. With repeated letters excluded, $LR$ contributes $(1,2)$ and $RL$ contributes $(1,1)$ in chronological order. The constructor, checker, explicit transition product, dense split and dense reference all yield $(2,3)$. Doubling only the $RL$ coefficient changes the sum to $(3,4)$. A transposed table or reversed operator order would give $(3,5)$. The kernel checks the arithmetic by reduction and separately proves noncommutation.

## Verification boundary

The statements cover finite lists of arbitrary length. The programs separately enforce dimensions, work and memory limits. The proofs concern mathematical inputs. They do not model JSON parsing, the [weight stream](../word_stream.py), hashing, integer representations, limits or the translation from Python or JavaScript code to the recurrence.

## Replay

The [dependency lock](dependencies.json) pins Lean 4.33.0-rc2 with only `Init`. Use the actual Lean executable with its sibling `leanchecker`. Run from this directory and choose a fresh receipt path.

~~~sh
python3 -B replay.py audit
python3 -B replay.py run PATH_TO_LEAN FRESH_RECEIPT_DIR
python3 -B replay.py audit FRESH_RECEIPT_DIR
~~~

The offline audit checks the [statement digest](Targets.sha256), source and driver hashes, recorded commands, outputs and [receipt](verified/runs.json). A fresh run elaborates the targets, compiles all six general proofs and three controls with warnings treated as errors and checks the resulting module in a separate process. The repository's discovery replay selects this group as `slot-sum`.
