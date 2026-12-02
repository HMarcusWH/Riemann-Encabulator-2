# S06 exact rational proof replay

The local Lean statements check the spectral coefficient factorization and sign, the oriented gap rearrangement, the centered norm consequence and the squared radius ordering. They use the actual finite inequality premises documented for the Rust certificate checks. The corresponding source statements and scope are recorded with the [S06 contract](../../../docs/adr/s06-source-bounds.md).

Use Lean `v4.33.0-rc2` and a cached Mathlib checkout at `51e6992efd06126df61a496bebf8f49482a4e129`, such as the checkout from the [P16b.2 replay](../p16b2/README.md). Place the pinned Lean compiler on PATH, set `S06_MATHLIB_DIR`, and run from this directory.

```bash
set -euo pipefail
bundle=$(pwd)
audit_dir=$(mktemp -d)
trap 'rm -rf "$audit_dir"' EXIT
test "$(git -C "$S06_MATHLIB_DIR" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
cp "$bundle/S06Audit.lean" "$audit_dir/"
cd "$S06_MATHLIB_DIR"
lake env bash -euc '
    cd "$1"
    lean S06Audit.lean > default.log
    lean --trust=0 S06Audit.lean > trust-zero.log
    cmp default.log trust-zero.log
    cmp "$2/theorem-receipt.txt" default.log
    echo "8ecb1e838279684b67f950e47c54375ae7aafe6be08923028230138417a7a8a5  default.log" | sha256sum --check
' bash "$audit_dir" "$bundle"
```

Default-trust and zero-trust outputs match. Each of the five declarations reports `propext`, `Classical.choice` and `Quot.sound`. [Proof statements](S06Audit.lean) · [Compiler receipt](theorem-receipt.txt)
