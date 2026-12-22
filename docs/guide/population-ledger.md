# Finite populations, fingerprints, and survivors

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 16](16-construct-and-check.md)

### Verify a removal pair and preserve the missing fingerprint bins

Declare the covered region and its ordered half-open cells. Supply the
finite label universe, complete fingerprint reference vector, and the
actual target and spent-partner records. In the first cell the two
opposite signs cancel after verifying both IDs and their local membership.
They have different fingerprints, so they remain in their separate
original histogram bins. The corrected survivor center is negative.
At the second cell's lower endpoint, the label belongs to the late cell.

<!-- recipe: finite-population-ledger -->
```rust
use riemann_encabulator::{
    population::{
        verify_population_into, CellPopulation, FingerprintCount, FingerprintReference,
        IntegerRegion, PopulationCell, PopulationError as Error, PopulationInput,
        PopulationLabel, PopulationLabelSlot, PopulationOutput, PopulationWorkspace, RemovalRecord,
        ThresholdSide,
    },
    selector::Polarity::{Negative, Positive},
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let regions = [IntegerRegion { lo: -2, hi: 2 }];
    let cells = [IntegerRegion { lo: -2, hi: 0 }, IntegerRegion { lo: 0, hi: 2 }]
        .map(|region| PopulationCell { region, reference_mass: Q::ONE, weight: Q::ONE });
    let labels = [
        PopulationLabel { id: 8, coordinate: -2, cell: 0, fingerprint: 10, polarity: Positive },
        PopulationLabel { id: 5, coordinate: -1, cell: 0, fingerprint: 20, polarity: Negative },
        PopulationLabel { id: 9, coordinate: 0, cell: 1, fingerprint: 20, polarity: Negative },
    ];
    let density = Q::new(1, 4)?;
    let reference = [10, 20].map(|fingerprint| FingerprintReference { fingerprint, density });
    let removals = [RemovalRecord { target: 8, spent_partner: Some(5), credit_local_cancellation: true }];
    let mut label_slots = [PopulationLabelSlot::EMPTY_SLOT; 3];
    let mut transfers = [CellPopulation::EMPTY_SLOT.transfer; 2];
    let mut summary = [CellPopulation::EMPTY_SLOT; 2];
    let mut histogram = [FingerprintCount::EMPTY_SLOT; 3];
    let checked = verify_population_into(
        PopulationInput {
            regions: &regions, cells: &cells, labels: &labels, reference: &reference,
            reference_density: Q::new(1, 2)?, removals: &removals, removed_ids: &[5, 8],
            late_threshold: Some(0),
        },
        PopulationWorkspace { labels: &mut label_slots, transfers: &mut transfers },
        PopulationOutput { cells: &mut summary, occupied_bins: &mut histogram },
    )?;
    assert_eq!(checked.cells()[0].credited_pairs, 1);
    assert_eq!(checked.cells()[1].threshold_side, Some(ThresholdSide::Late));
    assert!(checked.bipolar.energy.within_budget);
    println!("corrected center = {}", checked.cells()[0].conservation.center);
    println!("late fingerprint 10 count = {}", checked.fingerprint_count(1, 10).unwrap());
    println!("sum of squared fingerprint L1 discrepancies = {}", checked.fingerprint_discrepancy);
    println!("bipolar energy = {}, bound = {}", checked.bipolar.energy.value, checked.bipolar.energy.budget);
    Ok(())
}
```

Expected output:

```text
corrected center = -1/2
late fingerprint 10 count = 0
sum of squared fingerprint L1 discrepancies = 2
bipolar energy = 1, bound = 2
```

### Supply the complete partition and removal union

The cells must cover the declared regions exactly. Use separate declared
regions when a gap lies outside the covered scope. Each supplied ID
must occur once and its coordinate must satisfy the claimed cell's
lower-inclusive, upper-exclusive bounds. At an optional old/late
threshold, split a cell that crosses it and assign coordinates equal
to the threshold to the late side.

Supply a complete increasing reference key vector with nonnegative
densities and its exact sum. Each supplied cell reference mass must
equal its integer width times that sum. The sparse histogram stores
only occupied bins and exposes zero counts for valid absent bins.
The L1 norm starts with every expected bin contribution, then replaces
the contributions for occupied bins by their exact absolute differences.
The reported discrepancy squares each cell's full L1 norm before
summing across cells.

A removal record identifies one target and its optional actually spent
partner. Every endpoint must belong to the supplied universe and appear
only once across the records. The explicit removed IDs must contain
exactly the same union. A used partner must have the opposite sign.
Local cancellation additionally requires both labels in the same cell.
For a split pair, record both individual removals with no local credit.
Fingerprint counts and local signed cancellation are separate
calculations because opposite signs can have different fingerprint keys.

The survivor center is `(reference_mass - removed_count)/2`.
Raw, removed, and survivor charges are computed from the actual
labels. Both polarity bounds use the same local conservation data
and count the shared discrepancy and removal allowances once.
The result concerns the supplied finite universe and supplied reference
vector.
[Paper XXIX, §§4–7 and Theorem 11.1](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXIX_Signed_Mobius_Survivor_Energies_Opposed_Parity_Stopping_Covers_v0_2_PROOFREAD.pdf)

The two in-place sorts use O(N log(N + 1)) comparisons for N labels.
The reference checks scan K reference keys and use O(log(K + 1))
lookup for each label and occupied bin. Removal verification uses
O(log(N + 1)) per endpoint and declared ID. Caller storage is one
scratch slot per label, one transfer slot and one result slot per cell,
and one histogram slot per occupied bin. A buffer with one bin slot
per label is sufficient. Exact scalar arithmetic can fail separately
from these combinatorial costs.

```sh
python3 -B verification/s09_reference.py
python3 -B -O verification/s09_reference.py
cargo +1.100.1 test --offline --locked --test s09_population
```
