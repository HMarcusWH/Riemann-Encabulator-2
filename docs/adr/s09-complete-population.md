# Proposed S09 complete population, fingerprints and removals

## Supplied universe and matched transfer

The scope is the complete supplied finite universe. Each declared region is
nonempty and half-open. The ordered cells must advance the edge of every
region from its lower endpoint to its upper endpoint, without overlap,
interior gaps, or extra cells. For the optional threshold, a cell whose
upper endpoint is at the threshold is old. A cell starting at the threshold
is late. A cell crossing the threshold is invalid.

Every supplied label must lie in its claimed cell and use a known key.
Sorting copied labels by ID checks uniqueness and lets every removal be
checked against the original universe. The actual union contains each
unique target and spent partner. A spent partner has opposite sign. A
local cancellation additionally requires an actual same-cell partner.
Membership, cardinality, and nonreuse of the declared union establish its
equality to the verified removal set.

For each cell, count all original labels and separate the removed labels
from the two surviving polarities. The signed raw charge is the sum of all
label signs. The signed removal charge is the sum over the actual removal
set. Counting each supplied label once establishes `R = r+d` and the
unsigned partition. The exact reference mass `m` comes from cell width times
the common reference density. Calculate the corrected center `(m−t)/2`,
including negative centers, and the height `max(|R|,|r|)`. The inherited
[bipolar certificate](x20-s05-finite-budgets.md#shared-two-polarity-transfer)
uses that common field and charges both shared allowances once.

## Complete sparse fingerprint discrepancy

Strictly increasing reference keys carry nonnegative densities summarizing
to the common reference density. With width `L`, key density `rho_k`, and
actual original count `n_k`, every missing key has count zero and contributes
`L rho_k` to the cell's L1 discrepancy. Start with `L sum rho_k`, then for
each occupied bin replace its baseline contribution by `|n_k−L rho_k|`.
The resulting exact cell total equals `sum_k |n_k−L rho_k|` over all keys.
Square each cell total before adding it to the whole ledger. The returned
sparse query gives zero for every valid missed bin and distinguishes an
unknown cell or key.

The constructor needs one scratch label slot per supplied label, one scratch
transfer and one output record per cell, and at least one output slot for
each occupied original bin. It validates label and cell buffer lengths before
writes. Late failures can invalidate output or scratch, including an exhausted
histogram prefix. The implementation uses two in-place sorts plus binary
searches in the label and reference tables. The dense oracle independently
enumerates the finite regions, complete key vectors, and removal union.

The finite specialization uses the partition, removal and fingerprint terms
from Paper XXIX, together with the shared two-polarity bound. The
[exact reference](../../verification/s09_reference.py) and
[public Rust replay](../../tests/s09_population.rs) check its actual finite
inputs and returned quantities.
