# P23a pinned Lean replay

The replay compiles `StoppingAlgebra.lean` from archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf` with Lean `v4.33.0-rc2` and Mathlib `51e6992efd06126df61a496bebf8f49482a4e129`. The source blob is `8cdd39daf327bf7b7e1f04df09d9c5e0c59710d2`. The four audited theorems each report `propext`, `Classical.choice` and `Quot.sound`. The default-trust and zero-trust wrapper outputs match byte for byte. [Pinned source][source] · [Audit wrapper](P23aAudit.lean) · [Compiler receipt](theorem-receipt.txt)

From this directory, set `P23A_LEAN_SOURCES` to a checkout containing the pinned archive commit and `P23A_MATHLIB_DIR` to the cached pinned Mathlib checkout from the [P16b.2 replay](../p16b2/README.md). Place the pinned Lean compiler on `PATH`.

```bash
set -euo pipefail
bundle=$(pwd)
audit_dir=$(mktemp -d)
trap 'rm -rf "$audit_dir"' EXIT
source_path=Zeta23/OPICARound6/PrimeFactorPaths/StoppingAlgebra.lean
test "$(git -C "$P23A_MATHLIB_DIR" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
mkdir -p "$audit_dir/$(dirname "$source_path")"
git -C "$P23A_LEAN_SOURCES" show "24895bed922d8a24ed8937c1cac56547260d4ddf:$source_path" > "$audit_dir/$source_path"
test "$(git hash-object "$audit_dir/$source_path")" = 8cdd39daf327bf7b7e1f04df09d9c5e0c59710d2
cp "$bundle/P23aAudit.lean" "$audit_dir/"
cd "$P23A_MATHLIB_DIR"
lake env bash -euc '
    cd "$1"
    export LEAN_PATH="$1:$LEAN_PATH"
    lean --trust=0 -o "${3%.lean}.olean" "$3"
    lean P23aAudit.lean > default.log
    lean --trust=0 P23aAudit.lean > trust-zero.log
    cmp default.log trust-zero.log
    cmp "$2/theorem-receipt.txt" default.log
    echo "d15cac75a084d326e2e1df2ac1e41f73f965bcae67bb4f149ff2aa851c7d6f9b  default.log" | sha256sum --check
' bash "$audit_dir" "$bundle" "$source_path"
```

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/StoppingAlgebra.lean
