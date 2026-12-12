# Bounded proposals for a rational sum of squares

Use the existing `sum-of-squares` family with one of two explicit inputs. Supply `witness: { squares }` to replay an identity, or set `proposal: "bounded"` to try constructing one. The planner rejects inputs containing both fields and inputs containing neither. The original verifier and proof format apply in both cases.

From `companions/proof-runtime`, run this example in Bash.

```sh
work=$(mktemp -d)
printf '%s' '{"coefficients":["1","0","-1","0","1"],"proposal":"bounded"}' > "$work/input.json"
printf '%s' '{"type":"polynomialNonnegative","coefficients":["1","0","-1","0","1"]}' > "$work/goal.json"
node cli.mjs plan sum-of-squares "$work/input.json" > "$work/proof.json"
node cli.mjs verify "$work/proof.json" "$work/goal.json"
```

The proposed squares are `[["-1","0","1"],["0","1"]]`, in ascending coefficient order. They give

$$
1-x^2+x^4=(x^2-1)^2+x^2.
$$

## How the proposal works

For a target $p$ of degree $2m$ with leading coefficient $a>0$, find a monic polynomial $q$ of degree $m$ by matching coefficients of $p/a$ and $q^2$ from the highest power down to degree $m$. At power $m+i$ the unknown term is $2q_i$. For $m>1$ changing the constant of $q$ still leaves a remainder of degree at most $2m-2$. The [constructor](internal/propose-squares.mjs) tries the two signs of the rational square root of $p(0)/a$ when available, the matched constant and zero. Quartics additionally try signed fractions with numerator and denominator at most three in absolute value. Each branch recurses on $p-aq^2$ until a nonnegative constant or zero remains.

Convert each positive rational weight $n/d$ to a sum of rational squares. Start with $N=nd$, take $r=\lfloor\sqrt N\rfloor$, append the factor $(r/d)q$, subtract $r^2$ from $N$ and repeat. The [existing checker](certificates.mjs) expands every square and compares every coefficient of the original target. Only that exact identity establishes global nonnegativity.

## Bounds and interpretation

Proposal degree is at most eight. Each recursive step lowers degree by at least two. There are at most four candidate constants per step above degree four, eighteen for a quartic and one for a quadratic. A proof may contain up to 24 squares. The original 256-decimal-digit wire and 16,384-bit arithmetic component limits still apply. The selected weighted decomposition can run out of space during conversion even if another representation is shorter. Exhaustion raises `RESOURCE_LIMIT`. The higher degree range of explicit witness replay remains available.

`NO_CERTIFICATE` means the search found no supported identity. For example, the proposal misses $25+18x+2x^2-6x^3+x^4$, but supplying the factors $x^2-3x-4$ and $x-3$ succeeds. A negative value at zero also prevents a proposal. Neither outcome produces a negative proof.

Run `node --test test/square-proposal.test.mjs` to replay the [controls](../test/square-proposal.test.mjs). Of 2,646 generated quartic fixtures, 2,586 were reconstructed from their expanded coefficients and 60 remained unresolved. Explicit witnesses passed for all 60. The grid contains repeated polynomials and was designed around small integer factors. These counts describe the fixtures only.
