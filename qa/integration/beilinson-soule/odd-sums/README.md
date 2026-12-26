# Odd nine-sum fixtures

The odd-sums case of [Beilinson–Soulé PR 9](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/9), pinned at [f503121](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/f503121d714ab0901ba7d1a9022ce05ceb423492) for B0 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). Integer labels −5 through 5 and sums −4 through 4, odd sector: J is 165 × 87, the fixed-sum moves S are 87 × 58, and the gap is 1.

**Scope.** The gap is modulo the 58 supplied fixed-sum moves of [SUMS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/SUMS.md). It says nothing about arbitrary five-cubes, the remaining odd primitive image or elliptic vanishing. [Beilinson–Soulé PR 11](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/11) later fills the corrected cycle with a larger dictionary of moves. That does not change this result: the gap stays 1 for these moves, and the two conclusions answer different questions.

| File | Content |
| --- | --- |
| [J.json](J.json), [S.json](S.json), [gap.json](gap.json) | The research bytes, with their SHA-256 including the final LF in [source.json](source.json). |
| [source.json](source.json) | Commit, generator path and hash, registry statement and scope, the goal, raw and canonical digests, row and column order, transformations and the map from every slot to its sum, pairs, rotation and parity lift. |
| [blocks.json](blocks.json) | The partition of the 87 slots into 29 blocks of three, all weights 1. |
| [representative.json](representative.json) | The nine-sum witness in slot zero of each block: three times the stored representative. |
| [block-quotient-odd.json](block-quotient-odd.json), [block-quotient-full.json](block-quotient-full.json) | B1 certificates from `encabulator-linear block-quotient` for the odd sector (87 slots) and the full sector (144 slots), each with the Laurent representative. |
| [expected.json](expected.json) | Answers typed from the issue, not computed by the builder. |

## Commands

```bash
python3 -IB qa/integration/beilinson-soule/odd_sums.py check
python3 -IB verification/test_bs9.py -v
python3 -IBO verification/test_bs9.py -v
python3 -IB qa/integration/beilinson-soule/odd_sums.py operands --sector full --out DIR
encabulator-linear block-quotient DIR/J.json DIR/S.json DIR/blocks.json \
    --representative DIR/representative.json --out block-quotient-full.json
```

[odd_sums.py](../odd_sums.py) rebuilds the matrices from the declared labels and compares them with the stored bytes. [test_bs9.py](../../../../verification/test_bs9.py) builds them a second way, by reflecting rows, and expands the witness from the Vandermonde product form instead of the determinant. `build --research BS_ROOT` copies the three pinned files after checking their hashes.

## Block quotients (B1)

The moves keep the total of each block of three slots and span every difference inside a block, so the classes of cycles modulo the moves are the kernel of the compressed boundary W. `operands` writes J, S, the partition and the representative of either sector. `test_bs9.py` replays both stored certificates with [check_linear.py](../../../../verification/check_linear.py) against operands rebuilt from labels. With `ENCABULATOR_LINEAR` set it also recertifies natively and requires identical certificate bytes.

| Sector | Slots | W | rank W | Gap | Minimum support, the Laurent class and every nonzero class |
| --- | ---: | --- | ---: | ---: | ---: |
| Full | 144 | 165 × 48 | 47 | 1 | 35 |
| Odd | 87 | 165 × 29 | 28 | 1 | 20 |

Each count is a number of slots, one coordinate each, modulo the supplied moves. Neither counts geometric five-cubes. Native certification takes 0.013 s for each sector, and the independent Python replay takes 0.11 s (odd) and 0.14 s (full).

## Upstream

At the pinned commit, the last call of [elliptic_sums.py](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/elliptic_sums.py#L229-L230) sits inside `assert`. Under `python -O` the call disappears together with `--generate`, and nothing is checked or written. [Beilinson–Soulé PR 10](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/10) fixed this upstream. RE2 keeps the older pin and its regression test. Its builder and tests make every check explicitly, so they run unchanged under `-O`.
