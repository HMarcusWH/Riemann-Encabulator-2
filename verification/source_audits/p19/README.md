# P19 pinned source replay

The projection audit uses the exact archive module
`Zeta23.CCM.BoundaryFlatProjection`. It checks the three-mode correction,
the constant, linear and quadratic moment cancellations, landing in the
boundary-flat sector, and idempotence. The confluent audit uses the exact
archive module `Zeta23.OPICAFollowup.ConfluentProfiles`. It checks the
normalized monomial determinant, the Taylor coefficient identity, and
expansion of the grouped gap product. It also checks the separately typed
coordinate and actual profile determinants, which include basis factors.
[Projection source][projection] · [Confluent source][confluent]

The grouped real-rational implementation orders the distinct nodes by input
order and repeats each node by its multiplicity. For the Lean determinant
this specializes the base ring to the rationals, uses the normalized Hasse
functional, and collects equal factors from the prior unequal nodes. The
Lean matrix has polynomial rows and functional columns, so transposition
matches the Rust convention of one constraint per row and preserves the
determinant. The physical `t(a−t)^j` determinant has additional node factors
and a sign. The Rust exterior-only projection uses the same three corrected
coordinates and solves the original moment equations. This is source-level
Lean evidence for the pinned propositions. The Rust implementation and its
rational arithmetic have their own construction proofs and independent
replay. [P19 contract](../../../docs/adr/p19-contracts.md)

## Recorded compiler evidence

| Source family | Exact local sources | Transitive imports excluding the audited root | Receipt |
| --- | ---: | ---: | --- |
| Boundary-flat projection | 69 | 4,861 | [Declarations](projection-theorem-receipt.txt), [Closure](projection-closure.json) |
| Normalized confluent determinant | 97 | 5,477 | [Declarations](confluent-theorem-receipt.txt), [Closure](confluent-closure.json) |

Every audited declaration reports `propext`, `Classical.choice` and
`Quot.sound`. Compiler dependency discovery independently matched every
listed local edge and all 55 and 140 direct external module inputs,
respectively. The source closures used the original pinned files and the
official external cache.

## Replay

Use the x86_64 Linux Lean and pinned Mathlib setup from the
[P16b.2 audit](../p16b2/README.md). Set `P19_LEAN_SOURCES` to a Git checkout
containing the pinned Zeta23 archive, and `P19_MATHLIB_DIR` to the exact
Mathlib checkout with its inherited dependencies installed. Put the pinned
Lean `bin` first on `PATH`. From this directory, restore the union of the
recorded direct Mathlib inputs to the official cache and run the wrapper.

```bash
set -euo pipefail
bundle=$(pwd)
audit_dir=$(mktemp -d)
mapfile -t externals < <(python3 -B -c '
    import json
    from pathlib import Path
    manifests = (json.loads(Path(f"{kind}-inputs.json").read_bytes())
                 for kind in ("projection", "confluent"))
    print("\n".join(sorted({name for m in manifests for name in m["external"]})))
')
(cd "$P19_MATHLIB_DIR" && lake exe cache get "${externals[@]}")
python3 -B "$bundle/replay.py" \
  --sources "$P19_LEAN_SOURCES" --mathlib "$P19_MATHLIB_DIR" \
  --output "$audit_dir" --compare
```

The materializer validates the archive tree, all listed source blobs, the
compiler, Mathlib and the eight inherited package revisions. It compiles
the listed original project modules with the upstream options and
`--trust=0`. Both wrappers are run at default and zero trust and compared
byte for byte. The emitted exact declaration types and their axiom lists,
and the digests of all compiler-imported modules, are checked against the
receipts. The optional `--kind projection` and `--kind confluent` arguments
replay the two source families separately.

[projection]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/BoundaryFlatProjection.lean
[confluent]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICAFollowup/ConfluentProfiles.lean
