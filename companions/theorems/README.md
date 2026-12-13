# Exact recurrence conjectures and proofs

The `riemann-encabulator-2-theorems` package extracts the recurrence search from the theorem and accumulation studies. It uses Rust 1.85, the standard library and checked signed 128-bit arithmetic. There are no package dependencies.

## Prove a recurrence for a given orbit

For the initial state $(0,1)$, the transition $(x,y)\mapsto(y,x+y)$ gives the Fibonacci sequence in the first coordinate. Use a short prefix to propose a law, then check it on the specified model.

```rust
use riemann_encabulator_theorems::{conjecture, verify_minimal, Error};

fn main() -> Result<(), Error> {
    let taps = conjecture(&[0, 1, 1, 2, 3, 5], 3)?.unwrap();
    assert_eq!(taps, [-1, -1, 1]);

    let transition = [vec![0, 1], vec![1, 1]];
    assert!(verify_minimal(&transition, &[1, 0], &[0, 1], &taps)?);
    Ok(())
}
```

The ascending taps $[c_0,\ldots,c_r]$ encode $\sum_{i=0}^r c_i y_{k+i}=0$ with $c_r=1$. The search tries each degree up to the smaller of the requested ceiling and half the prefix length. At degree $r$ it solves the leading Hankel system by fraction-free elimination and checks every window. The constant polynomial `[1]` describes an all-zero sequence. A fit alone can fail on the very next observation.

To reuse a method, pass the nonzero powers of a previous law to `conjecture_on_support`. For example, `conjecture_on_support(&[1, 0, 3, 0, 9], &[0, 2])` returns `Ok(Some(vec![-3, 0, 1]))`. This refits the permitted coefficients using the new data. The highest power is monic. Both searches return `Ok(None)` when no uniquely determined integer fit meets their conditions.

## What the proof checks

For transition $A$, initial column $x$ and output row $c$, the model specifies $y_k=cA^kx$. The call to `verify` evaluates $v=p(A)x$ by Horner's rule and checks $cA^kv=0$ for the first $n$ shifts, where $n$ is the state dimension. Cayley–Hamilton then propagates these equalities to all later shifts. Changing the output or initial state requires a fresh proof.

`verify_minimal` additionally checks that the leading $r\times r$ Hankel matrix has full rank. Any lower-order law would give a kernel vector. Conversely a kernel vector gives $r$ initial zero residuals and the verified recurrence propagates them. This proves minimality over the rationals for this particular orbit. If integer rank elimination overflows, the checker attempts to prove the determinant nonzero modulo $2^{31}-1$. A nonzero residue proves the integer determinant is nonzero. A zero residue leaves the overflow unresolved.

The library accepts at most 4,096 observations, 64 state coordinates and order 64. Malformed input, size limits and arithmetic overflow produce errors. A refusal leaves the claim open. The research programs also study arbitrary-precision inputs, differential equations and cellular automata. Those tasks lie outside this integer recurrence API.

## Replay

From this package directory run `cargo +1.85.1 test --locked --offline` and repeat with `--release`. Tests include the frozen alternating-language case `4439d495135cd7110e23d0fb` from the accumulation study, a finite-prefix counterexample and all 6,561 two-state models with entries in $\{-1,0,1\}$.
