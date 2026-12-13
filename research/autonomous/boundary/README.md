# Partial symmetry, range and sharp approximation error

The primary concealed pairs use two four-cycles with edges of weight 2^b and one link of weight zero or one from output row 3 to input 4. Rescale the entire matrix by 2^−b. Its rational row rank for every horizon is unchanged. The link now has size δ = 0 or 2^−b. The measurement is the first coordinate. Below is an analytic continuation of that example, evaluated after the blinded scores. It is not another discovery count.

Allow L four-cycles in a chain. In row propagation the phase advances by one at every application. At phase three return to phase zero of the same block with weight 1, or also proceed to phase zero of the next block with weight δ. The last block cannot proceed. At t = 4q+s, 0 ≤ s < 4,

```math
C T^t = \sum_{j=0}^{L-1} {q\choose j}\delta^j e_{4j+s}^{\mathsf T}.
```

Each path advancing j blocks selects j of the q opportunities. The remaining transitions are forced. For nonzero δ, the first 4L histories are triangular with a nonzero diagonal. Subsequent rows have the same support. Therefore the exact rank for horizons 0 through H is min(H+1,4L), including the empty word. A zero link truncates the count to the number of reachable blocks. In a 64-dimensional ambient space L = 1, 2, 3, 4, 8 and 16 accessible blocks give ranks 4, 8, 12, 16, 32 and 64.

A scalar shift by I does not change any horizon span. The binomial theorem gives triangular forward and reverse transformations on the histories. An invertible basis change only multiplies the row span by an invertible matrix. The density experiment uses S = I + u vᵀ with uᵢ = i+1 and vᵢ = i+2 for even i or −i for odd i, starting at zero. Adjacent terms cancel in vᵀu. Therefore U = I − u vᵀ is its inverse. The measured pair is (U first row, S(T+I)U). Each dense matrix contains 4,096 nonzero entries. The corresponding sparse matrix has 64 to 79. All six rank values persist. This is a test of sparsity and coordinate dependence, not a counterexample to the effect of changing an operator without transforming the observable.

## A replayable approximation

For the normalized unshifted chain truncate after K blocks. On the unit infinity-norm ball of initial states, the sharp absolute output error is

```math
E_{L,K}(t)=\sum_{j=K}^{L-1} {\lfloor t/4\rfloor\choose j}|\delta|^j .
```

Triangle inequality gives the upper bound. For positive links an all-ones input attains it. These errors grow monotonically, so E(H) controls every time through H. With L = 2, K = 1 and δ = 2^−80, the error is 2^−62 by t = 2^20 and 1/4 at t = 2^80. An error certificate for the rescaled operator must be multiplied by 2^(bt) for the original unnormalized action. The dense similarity changes norms and does not inherit these numerical tolerances directly.

The file sharp.json includes 616 exact rational claims. The checker propagates whole rows through step 64, checks the triangular lower witness, and uses a separate successive-term formula for huge horizons. It rejects 616 altered errors, verifies the precise supplied paired-block inputs, and regenerates the six density calculations. The protocol referred to a closing link and a scalar shift. The density test uses the cycle's existing phase-three return edge and adds the scalar shift. No extra wraparound edge from the last block to the first is introduced.
