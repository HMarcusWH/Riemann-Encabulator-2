# X01 real two-translate Lean replay

The replay compiles the five listed project files at archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, with Lean `v4.33.0-rc2` and Mathlib `51e6992efd06126df61a496bebf8f49482a4e129`. It checks the source characteristic determinant and spectral root statements and kernel-checks three local real rational statements for the PSD and witness formulas. The five audited declarations report `propext`, `Classical.choice` and `Quot.sound`. Default and zero-trust wrapper outputs match byte for byte. [Pinned source][source] · [Wrapper](X01Audit.lean) · [Compiler receipt](theorem-receipt.txt)

Set `X01_LEAN_SOURCES` to a checkout containing the archive commit and `X01_MATHLIB_DIR` to the cached pinned Mathlib checkout from the [P16b.2 replay](../p16b2/README.md). Place the pinned Lean compiler on PATH and run from this directory.

```bash
set -euo pipefail
bundle=$(pwd)
audit_dir=$(mktemp -d)
trap 'rm -rf "$audit_dir"' EXIT
test "$(git -C "$X01_MATHLIB_DIR" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
files=()
while read -r expected source_path; do
    files+=("$source_path")
    mkdir -p "$audit_dir/$(dirname "$source_path")"
    git -C "$X01_LEAN_SOURCES" show "24895bed922d8a24ed8937c1cac56547260d4ddf:$source_path" > "$audit_dir/$source_path"
    test "$(git hash-object "$audit_dir/$source_path")" = "$expected"
done <<'SOURCES'
8024700cbfefb54d763b487afa84c03fef58a550 Zeta23/Defs.lean
38722cd78fba206f52392800b9708f0f59d24464 Zeta23/Poisson/PaperFT.lean
e3ab4d9c5d0b7685536a8f0daaae19ff337a7692 Zeta23/ExceptionalZero/PoleKiller.lean
c93226a48c78c4c1f028c23c3edd2d1a3b293935 Zeta23/ExceptionalZero/TwoTranslateWeil.lean
9d5dee0917661ee1b9a88683e692656819f89c1f Zeta23/ExceptionalZero/TwoTranslateSpectrum.lean
SOURCES
cp "$bundle/X01Audit.lean" "$audit_dir/"
cd "$X01_MATHLIB_DIR"
lake env bash -euc '
    cd "$1"
    export LEAN_PATH="$1:$LEAN_PATH"
    bundle="$2"
    shift 2
    opts=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000)
    for source_path in "$@"; do
        lean "${opts[@]}" --trust=0 -o "${source_path%.lean}.olean" "$source_path"
    done > source-compile.log
    lean "${opts[@]}" X01Audit.lean > default.log
    lean "${opts[@]}" --trust=0 X01Audit.lean > trust-zero.log
    cmp default.log trust-zero.log
    cmp "$bundle/theorem-receipt.txt" default.log
    sha256sum --check <<SHA
f9962a40226d653f4d752435df6cad84e6be8a4af15c925ffd2e5febe54a3f65  source-compile.log
502b415b46ce7142c32d2368ce53ac87da69d14c24c02a00bce43a4e715d4b5a  default.log
SHA
' bash "$audit_dir" "$bundle" "${files[@]}"
```

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/ExceptionalZero/TwoTranslateSpectrum.lean
