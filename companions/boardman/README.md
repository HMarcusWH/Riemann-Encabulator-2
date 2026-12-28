# enc-boardman

This Rust library checks explicit infinite families of exact couples and towers. Rust stable 1.85 or later and the locked dependencies suffice. No RE2 checkout, Lean executable or Python process is required by the library. It is a standalone development package. The solver integration is in the parent RE2 repository.

```rust
use enc_boardman::{certify, check};
use serde_json::json;

let data = json!({
    "direction":"inverse", "ring":"Z",
    "family":{"kind":"periodic", "prefix":[], "cycle":[2]}
});
let result = certify("tower_lim1", &data).unwrap();
check("tower_lim1", &data, &result).unwrap();
assert_eq!(result["conclusion"]["lim1_zero"], false);
```

The predicate `lim1_zero` is false for multiplication by two on the integers. An unknown tail would leave the predicate undecided. A caller must keep the original method, subject and target independently of the returned certificate. The library takes parsed JSON values. If processing untrusted files, reject duplicate keys and nonintegral numbers before parsing.

The [integral compression modules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/implementation/solver-63/docs/INTEGRAL-COMPRESSION.md) prove transport through filtered contractions, including products, direct sums and filtration completions. The executable input and coefficient checker live in the solver companion.

See the [mathematical specification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/implementation/solver-63/docs/BOARDMAN.md), [tower guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/implementation/solver-63/docs/BOARDMAN-TOWERS.md) and [couple guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/implementation/solver-63/docs/BOARDMAN-COUPLES.md). The source package includes the mathematical rule registry, Lean sources and Rust tests. Independent computational replay lives in RE2's verification directory. A theorem result about the supplied indexed object cannot identify an external object by itself.
