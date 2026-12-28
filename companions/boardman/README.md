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

The [integral compression modules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) prove transport through filtered contractions, including products, direct sums and filtration completions. The executable input and coefficient checker live in the solver companion.

For [causal compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md) the [Lean sources](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-LEAN.md#causal-contractions-and-targets) separate three results. The contraction preserves the exact couple. A single delayed matrix with a kernel projection supplies a strongly convergent product target. The corresponding direct-sum target has a separate completeness test. A generated contraction receipt covers the first result.

For a periodic inverse system on one cyclic group, compare the [composition example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-TOWERS.md#a-cyclic-tower-through-the-composition-planner) with the standalone API above. The two input formats have different field names and checks.

See the [mathematical specification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN.md), [tower guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-TOWERS.md) and [couple guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/BOARDMAN-COUPLES.md). The source package includes the mathematical rule registry, Lean sources and Rust tests. Independent computational replay lives in RE2's verification directory. A theorem result about the supplied indexed object cannot identify an external object by itself.
