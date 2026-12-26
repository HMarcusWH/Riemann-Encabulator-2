# Odd nine-sum fixtures

The odd-sums case of [Beilinson–Soulé PR 9](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/9), pinned at [f503121](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/f503121d714ab0901ba7d1a9022ce05ceb423492) for B0 of [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419). Integer labels −5 through 5 and sums −4 through 4, odd sector: J is 165 × 87, the fixed-sum moves S are 87 × 58, and the gap is 1.

**Scope.** The gap is modulo the 58 supplied fixed-sum moves of [SUMS.md](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/SUMS.md). It says nothing about arbitrary five-cubes, the remaining odd primitive image or elliptic vanishing.

| File | Content |
| --- | --- |
| [J.json](J.json), [S.json](S.json), [gap.json](gap.json) | The research bytes, with their SHA-256 including the final LF in [source.json](source.json). |
| [source.json](source.json) | Commit, generator path and hash, registry statement and scope, the goal, raw and canonical digests, row and column order, transformations and the map from every slot to its sum, pairs, rotation and parity lift. |
| [blocks.json](blocks.json) | The partition of the 87 slots into 29 blocks of three, all weights 1. |
| [representative.json](representative.json) | The nine-sum witness in slot zero of each block: three times the stored representative. |
| [expected.json](expected.json) | Answers typed from the issue, not computed by the builder. |

## Commands

```bash
python3 -IB qa/integration/beilinson-soule/odd_sums.py check
python3 -IB verification/test_bs9.py -v
python3 -IBO verification/test_bs9.py -v
```

[odd_sums.py](../odd_sums.py) rebuilds the matrices from the declared labels and compares them with the stored bytes. [test_bs9.py](../../../../verification/test_bs9.py) builds them a second way, by reflecting rows, and expands the witness from the Vandermonde product form instead of the determinant. `build --research BS_ROOT` copies the three pinned files after checking their hashes.

## Upstream

The last call of [elliptic_sums.py](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/elliptic_sums.py#L229-L230) sits inside `assert`. Under `python -O` the call disappears together with `--generate`, and nothing is checked or written. The fix belongs in the research repository and is not made here. RE2 uses the pinned files, and its builder and tests make every check explicitly, so they run unchanged under `-O`.
