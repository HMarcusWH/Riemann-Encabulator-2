# Finite graph periods and character projections

B4 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). **Status: Evidence.** These are finite checks of the linear algebra around [PARITY §7–8](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/PARITY.md#7-the-graph-source-remains-infinite-dimensional) at the pinned commit f503121. They do not check the geometry of a Bruhat–Tits quotient.

```bash
python3 -IB verification/check_graph_periods.py NAME.goal.json NAME.claims.json
python3 -IB verification/check_graph_periods.py --labels 32
python3 -IB companions/discovery/graph_periods.py example doubled-faithful-all-pairs
python3 -IB qa/integration/beilinson-soule/graph-periods/make.py --out DIR
python3 -IB -m unittest discover -s verification -p test_graph_periods.py -v
```

## What the checker does

[`check_graph_periods.py`](../../../../verification/check_graph_periods.py) uses ordinary graph incidence and exact rational linear algebra.

- **Graph.**
  - Parallel edges stay distinct.
  - A walk is a signed list of edge IDs and must close edge by edge.
  - A self-loop has zero incidence but keeps its coordinate.
  - The cycle basis must satisfy D Z = 0, be independent and have |E| − rank D elements.
- **Actions.**
  - Vertices, edges and orientation signs are transported and checked.
  - The relators, here ι² = σ³ = 1 and commutation, must act trivially on the graph and the target.
  - The cycle action is recomputed in the basis Z.
- **Sectors.**
  - "odd" uses (I − ι)/2.
  - "faithful" uses e = (I − ι)/2 · (I − (I + σ + σ²)/3).
  - Each projector is checked for idempotence on cycles and on the target.
- **Periods.**
  - The period map must be equivariant.
  - Target relations and any further quotient, which gets its own ID, must be invariant.
  - The checker reports the sector, image, kernel and the span of the projected zero loops.
  - Kernel coverage is claimed only when that span equals the kernel.
- **Zero kinds.** Each declared zero is one of these:
  - a verified closed walk or chain with zero period;
  - a class killed by a supplied relation;
  - a stabilizer matrix, which is recorded as no loop.
- **Polynomial periods.**
  - The rule needs the six vectors and the extended automorphism over one polynomial subring.
  - It lists the unipotent, polynomial, hyperplane-extension and group-to-graph comparisons as dependencies.
  - Pfaffian, Gram or seven-column data alone is refused.
- **AF5 descent.** On the period target modulo its relation columns A, the checker tests T x ∈ im A ⇒ R x = 0 first. Then it reports each of these separately:
  - the domain;
  - the tested intersection P a − T x = A y and the rank of its primitive values;
  - coverage;
  - whether the induced map is zero;
  - whether it is surjective onto the primitive sector;
  - the target zero.

  A missing T or R is reported as missing.
- **Levels.** A difference of two graphs needs the same `level_id` or a supplied identification.

## Results

| Fixture | Sector | Sector dim | Image | Kernel | Zero-loop span | Note |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `single-all` / `-odd` / `-faithful` | all / odd / faithful | 6 / 3 / 2 | 6 / 3 / 2 | 0 | 0 | the B4 rank control |
| `doubled-faithful-all-pairs` | faithful | 4 | 2 | 2 | 2 | (u, −u) for all six components: kernel covered |
| `doubled-faithful-two-pairs` | faithful | 4 | 2 | 2 | 2 | two independent generators suffice |
| `doubled-faithful-one-pair` | faithful | 4 | 2 | 2 | 1 | one omitted: coverage fails |
| `doubled-zero-period-map` | faithful | 4 | 0 | 4 | 2 | zero period map |
| `relation-kills-loop` | all | 6 | 3 | 3 | 1 | killed by a supplied relation, plus a stabilizer matrix |
| `polynomial-period` | faithful | 4 | 2 | 2 | 1 | four dependencies listed |

| Fixture | Descent | Domain | Tested ∩ | Primitive rank | Induced zero | Surjective | Target zero |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `transgression-identity` | yes | 2 | 2 | 2 | no | yes | no |
| `transgression-failed-descent` | **no** | 0 | — | — | — | — | — |
| `transgression-loop-outside-image` | yes | 3 | 3 | 3 | no | no | no |
| `transgression-zero-primitive` | yes | 2 | 2 | 0 | yes | no | no |
| `af5-small-control` | yes | 1 | 1 | 1 | no | yes | no |
| `af5-zero-primitive` | yes | 1 | 1 | 0 | yes | no | no |
| `af5-descent-mutation` | **no** | 1 | — | — | — | — | — |

In `transgression-loop-outside-image` the periods leave im T + im A, and the result says so.

The three `af5-*` cases are the small exact control of AF5 PR 8: T = diag(1, 1, 0), involution diag(1, −1, 1), R = [0, 1, 0]. The mutation uses R = [0, 1, 1] with sign −1 on the third coordinates.

## The PARITY §7 labels

`labels.json` holds the output of `--labels 32`:
- P = [[0, −1], [1, 1]] and Q = [[0, −1], [1, −1]], with P³ = −I and Q³ = I;
- the six factors Q^j P^(−j);
- 1,152 labelled tuples for n = 1..32;
- each target tuple (N(10n + 2), N(10n + 2), N(−10n − 2)) occurs exactly once;
- the identity coefficient of e is 1/3.

Swapping the matrix order, repeating an index or flipping the third sign is detected.

The output status is `finite_label_separation`, for this test alone. Labels do not show that a walk closes or that a period vanishes.

## Not done

These remain **Open**:
- the infinite kernel of [PARITY §8](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/PARITY.md#8-an-infinite-dimensional-kernel-on-the-faithful-part), which concerns the stated example and levels;
- the quotient by that kernel;
- the full primitive image.

No fixture here is a quotient graph Γ_A(f)\T. A finite table cannot supply the unipotent, polynomial, hyperplane-extension or group-to-graph comparisons, so they stay listed as dependencies.
