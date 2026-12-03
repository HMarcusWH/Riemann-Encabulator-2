# P21c pinned Lean replay

The replay compiles the three listed project source files from archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, with Lean `v4.33.0-rc2` and Mathlib `51e6992efd06126df61a496bebf8f49482a4e129`. The four audited completed-square, classification and witness theorems report `propext`, `Classical.choice` and `Quot.sound`. Default and zero-trust wrapper outputs match byte for byte. [Pinned source][source] · [Wrapper](P21cAudit.lean) · [Compiler receipt](theorem-receipt.txt)

Set `P21C_LEAN_SOURCES` to a checkout containing the pinned archive commit and `P21C_MATHLIB_DIR` to the cached pinned Mathlib checkout from the [P16b.2 replay](../p16b2/README.md). Place the pinned Lean compiler on PATH and run from this directory.

```bash
set -euo pipefail
bundle=$(pwd)
audit_dir=$(mktemp -d)
trap 'rm -rf "$audit_dir"' EXIT
test "$(git -C "$P21C_MATHLIB_DIR" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
files=()
while read -r expected source_path; do
    files+=("$source_path")
    mkdir -p "$audit_dir/$(dirname "$source_path")"
    git -C "$P21C_LEAN_SOURCES" show "24895bed922d8a24ed8937c1cac56547260d4ddf:$source_path" > "$audit_dir/$source_path"
    test "$(git hash-object "$audit_dir/$source_path")" = "$expected"
done <<'SOURCES'
96b4d508d9866ce2b6c9017af6c7c04a84935a1c Zeta23/CCM/IsometricDetectorSchur.lean
47a922e36cca517f9854b5539fb793b75d3ecc7d Zeta23/OPICARound3/KernelSafeSchur.lean
7847c11479a999156fb6168574829b68b664a6bb Zeta23/OPICARound3/SchurNegativeWitness.lean
SOURCES
cp "$bundle/P21cAudit.lean" "$audit_dir/"
cd "$P21C_MATHLIB_DIR"
lake env bash -euc '
    cd "$1"
    export LEAN_PATH="$1:$LEAN_PATH"
    bundle="$2"
    shift 2
    opts=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000)
    for source_path in "$@"; do
        lean "${opts[@]}" --trust=0 -o "${source_path%.lean}.olean" "$source_path"
    done > source-compile.log
    lean "${opts[@]}" P21cAudit.lean > default.log
    lean "${opts[@]}" --trust=0 P21cAudit.lean > trust-zero.log
    cmp default.log trust-zero.log
    cmp "$bundle/theorem-receipt.txt" default.log
    sha256sum --check <<SHA
1c761e5f477774ed029bcfda76721852f8c53cab96c6fe92e2aca941aa860a8b  source-compile.log
9f004cb95c1144007f20367241bdb1fcb480cbe64bcd71ad5e931d1ae4f1b704  default.log
SHA
' bash "$audit_dir" "$bundle" "${files[@]}"
```

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/KernelSafeSchur.lean
