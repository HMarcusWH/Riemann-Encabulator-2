# Independent generator and scoring references

This directory contains answers. Keep it outside the discovery solver's input directory. The only solver-facing files are the two JSON arrays in the adjacent blind directory. Both are shuffled. Each record contains exactly an opaque identifier, dimension n, one or more square matrices A, measurement rows C, and a column x written as an array. Every scalar in A, C and x is a decimal string.

## Regeneration

Python 3.12.16 and SymPy 1.14.0 were used. The generator itself is offline. Run these commands from this directory with a new pair of destination paths.

```sh
python3 -B generate.py --public /tmp/replay-blind --private /tmp/replay-lab --seed-dir .
cmp ../blind/control.json /tmp/replay-blind/control.json
cmp ../blind/science.json /tmp/replay-blind/science.json
cmp commitments.json /tmp/replay-lab/commitments.json
python3 -B audit.py ../blind .
```

Omitting the seed directory requests a new draw. The two original 256-bit seeds came independently from the operating system. Separate HMAC-SHA-256 domains provide random streams, opaque 128-bit identifiers and shuffle order. The science models are fixed by the formulas in SOURCES.md. Their seed affects IDs and presentation order. Commitments cover the public records, answer sets, seeds, generator, audit, protocol and documentation. The hashes establish reproducibility and integrity with a trusted starting digest. There is no independent time authority or secure separation between processes on this host. Structure and sometimes a familiar model remain inferable from the numerical input.

## Interpretation

For a word w, the reference value is C A[w₀] … A[wₗ₋₁] x, with A[wₗ₋₁] applied first to x. The y8 word is eight zeros. The y16 word is the first sixteen cyclic operator indices, starting with zero. Both outcomes use the unscaled integer input exactly. For an underlying stochastic interpretation the appropriate operator denominator must be applied separately. Every model uses exact rational linear algebra. The rank is a property of the complete observation problem over all input states and all finite words, independent of x and these two validation words.

The integer oracle starts with the supplied measurement rows, retains actual independent word rows using fraction-free elimination and enqueues only their images. Each rejected row lies in the span of accepted rows. SymPy independently checks the rank of the retained products. When the span is proper, its exact nullspace annihilates both the measurement rows and all one-step images of the retained basis. This gives the matching upper bound. A full-dimensional set already gives both bounds. The answer file retains actual word origins, one pair [measurement row, operator sequence] per independent row. The audit recomputes these products and verifies span closure using a separate rank test. For outputs, the generator checks both right-to-left column action and left-to-right row action.

For polynomial systems a field term is [component, integer coefficient, variable indices]. Indices start at zero and repeat for powers. A Jacobian monomial is an ordered list of variable indices with the same multiplicity convention. The empty list denotes one. Matrix order follows degree then lexicographic order. Summing each matrix weighted by its monomial gives the exact polynomial Jacobian. Symbolic differentiation independently checks every coefficient. A common invariant measurement space gives exact linear lumping of the polynomial field in characteristic zero. The two finite words are tests of coefficient actions only. They do not simulate the nonlinear trajectory.

## Control design

Four base cases in each of twelve categories are supplemented by four matched pairs differing in one entry. There are 56 records. Exact integer basis changes use products of elementary unit shears, transforming A to P A P⁻¹, C to C P⁻¹ and x to P x. The inverse is checked by multiplication. Related cases are intentionally correlated.

- Hidden subspaces and exchange symmetries include signed, conjugated operators. Coupled oscillator examples mix local measurements with aggregate position and velocity outputs.
- Markov numerators disperse a fixed number of transitions across groups. Kronecker products use unequal factor sizes and factors with fixed column sums.
- Graph ladders, bounded lattice walks and periodic finite-difference grids supply distinct sparse operators. The polynomial controls use quadratic ring fluxes and optional additional linear coupling.
- Hierarchical service gates use AND and OR on bit masks subject to independent loss. Operators are integer numerators for independent component survival probabilities of one half or two thirds.
- The overlapping marginal series shares one conjugated state. Successive records extend the operator prefix or the row prefix. The full-observation stress cases include distinct diagonal entries, a shift and generic dense signed matrices.
- The extra paired examples have two four-state cycles at common weight 2^b for b in 0, 20, 80, 384. A single added unit couples the cycles. Large input widths deliberately test exact arithmetic growth. A bounded arithmetic failure is an unresolved computation.
- The held-out bank is an independently specified set of 16 canonical finite models. The two examples per domain do not estimate population-level effects. No solver-based screening or tuning was applied.
