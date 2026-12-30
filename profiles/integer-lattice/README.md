# Integer lattices and exact linear systems

**Rust 2.0.0-alpha.13** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.13) and its [API reference](https://docs.rs/riemann-encabulator-2-integer-lattice/2.0.0-alpha.13/riemann_encabulator_integer_lattice/).

Use Smith form to test divisibility, solve integer or modular systems and recover kernel bases. Use row Hermite form to compare row lattices. For a composite modulus whose factorization is out of reach, use the [factor-free operations](#factor-free-modular-algebra), which eliminate, extract a unit-ideal generator and pin a pair to rank one without computing a normal form or naming a prime. The `no_std` library constructs and checks certificates with signed 128-bit arithmetic and caller-owned storage.

## Check whether an integer solution exists

For a sibling application, put `riemann-encabulator-2-integer-lattice = { path = "../Riemann-Encabulator-2/profiles/integer-lattice" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_integer_lattice`.

```toml
riemann-encabulator-2-integer-lattice = "=2.0.0-alpha.13"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_integer_lattice::{verify_smith, IntegerMatrix, SmithCertificate};

fn main() {
    let a = IntegerMatrix::new(1, 1, &[-6]).unwrap();
    let minus = IntegerMatrix::new(1, 1, &[-1]).unwrap();
    let plus = IntegerMatrix::new(1, 1, &[1]).unwrap();
    let certificate = SmithCertificate {
        left: minus,
        left_inverse: minus,
        right: plus,
        right_inverse: plus,
        diagonal: &[6],
    };
    let smith = verify_smith(a, certificate, &mut [0]).unwrap().unwrap();
    assert_eq!(smith.integral_rhs_compatible(&[18]), Ok(true));
    assert_eq!(smith.integral_rhs_compatible(&[2]), Ok(false));
}
```

Multiplying the row by −1 makes the Smith diagonal positive. The verified form certifies that `−6x = 18` has an integer solution and `−6x = 2` does not. In application code, distinguish a rejected certificate (`Ok(None)`) from an error before using the verified object.

## Choose a certificate

| Operation | Exact result |
|---|---|
| `construct_smith` | Rectangular diagonal \(D\) with positive invariant factors and integer transforms \(U,V,U^{-1},V^{-1}\) satisfying \(U A V=D\) |
| `verify_smith` | A verified Smith form against the original matrix |
| `construct_hermite` | Row Hermite form \(H=UA\) with \(U,U^{-1}\) |
| `verify_hermite` | Verified rank, left equivalence, and row Hermite normalization |
| `construct_smith_log`, `verify_smith_log` | Smith factors and a replayable chronological elementary row/column log |
| `construct_hermite_log`, `verify_hermite_log` | Row Hermite form and a replayable chronological row log |
| `VerifiedSmith::solve_integral_into` | A particular integral solution or an exact divisibility or zero-row obstruction |
| `VerifiedSmith::kernel_basis_into` | A complete saturated basis of the integer kernel |
| `verify_integral_obstruction` | Independent replay of an obstruction against the original matrix and right-hand side |
| `VerifiedSmith::solve_modular_into` | All congruence solutions in verified Smith coordinates, with an explicit original-coordinate lift |
| `verify_modular_obstruction` | Independent replay of a modular obstruction against the original system |

The Smith constructor applies Euclidean row and column transformations to the active submatrix. A nonzero remainder strictly decreases the positive pivot. Once the pivot row and column are clear, an entry that fails divisibility is added into the pivot row to start another Euclidean reduction. A finalized pivot divides every entry of the remaining submatrix. Later unimodular operations preserve that divisibility, giving the positive divisibility chain.

The Hermite constructor uses row operations and handles successive pivot columns. Pivot columns strictly increase, pivots are positive, and entries above each pivot lie in the range from zero inclusive to the pivot exclusive. Zero rows follow the nonzero rows. For a column-lattice form, transpose the input, compute its row Hermite form, and transpose the resulting form and transform.

Both constructors accumulate transforms on the same axis as the operation and undo that operation on the opposite axis for the inverse. The checkers independently verify the integer inverse identities and the full products against the input. They accept a supplied certificate without running either constructor.

After Smith verification, solve \(Dy=Ub\) by exact division in the nonzero diagonal coordinates and choose zero for the free coordinates. A nonzero residual in a zero row or a failed divisibility condition gives a row of \(U\) as an obstruction. The solution is \(x=Vy\). The free columns of \(V\) give the full integral kernel because \(V\) is unimodular. A basis of the rational nullspace with denominators cleared independently can generate a proper sublattice.

The verified Smith form also supplies the image index, compatibility of right-hand sides, and exact kernel cardinality over \(\mathbb Z/m\), including composite \(m\). A free coordinate contributes \(m\) choices and a nonzero diagonal entry \(d_i\) contributes \(\gcd(m,d_i)\). Use `modular_kernel_factors_into` when the product exceeds `u128`. `is_residue_unit` tests invertibility of a scalar, including signed minimum input and composite moduli.

For a modular right-hand side, each diagonal congruence \(d_i y_i=t_i\pmod m\) is compatible when \(g_i=\gcd(d_i,m)\) divides \(t_i\). Dividing by \(g_i\) gives a unit equation modulo \(m/g_i\), whose smallest solution determines the coset within \(\mathbb Z/m\). Residue arithmetic supports the full `u128` modulus range. The checked multiplication path handles small intermediate products directly. Double-and-add computes a remainder when the unbounded product would exceed the integer width. Lifting by the verified right transform maps the complete product of cosets to the original system.

## Integral homology

For two adjacent integer boundaries `A: Z^n → Z^m` and `B: Z^p → Z^n`,
`construct_homology` checks the full composition `A B = 0`, constructs both
original-coordinate Smith forms and verifies them before returning
`ker(A)/im(B)` as a free rank and finite cyclic invariant factors. A second
caller can replay the returned `HomologyCertificate` with `verify_homology`.

If `U A V = D` and `r = rank(A)`, columns `r..n` of the unimodular
`V` are an integer basis of the saturated cycle lattice. The first `r`
rows of `V⁻¹ B` vanish by the chain identity, so its remaining rows are
the incoming boundary in cycle coordinates. Unimodular row changes and
zero-row padding preserve the positive Smith factors of that map. The
positive factors greater than one are the torsion orders and the free rank
is `n - rank(A) - rank(B)`. Use `cycle_basis_into` for the saturated basis
in the original chain coordinates.

Supply the Smith output buffers for both original shapes, one scratch
slice of at least `max(m*n, n*p)` integers, and an elementary-transform
limit per boundary. The checker recomputes the original chain composition
with bounded signed dot products. A valid mathematical complex can exceed
this profile's checked intermediate capacity. Construction checks both
output shapes and the chain before any writes.

## Factor-free modular algebra

Smith and Hermite forms answer questions about a modulus by reducing the
matrix first. The operations in this section answer three questions about a
composite modulus `L` **without computing a normal form, factoring `L` or
testing any number for primality**. Every modulus they produce is read off a
greatest common divisor. That matters when `L` is large: its factorization may
be out of reach even though these questions are not.

| Operation | Exact result |
|---|---|
| `multiply_residues` | The product of two residues over the full `u128` modulus range, by double-and-add where the direct product would overflow |
| `module_elimination_workspace_size` | The scratch length `c² + c` a module of `c` columns needs, refused above `MAX_ELIMINATION_COLUMNS` |
| `SolutionModule::new` | An empty solution module over `Z/LZ`, its basis initialized to the identity |
| `SolutionModule::push_row` | Imposes one linear condition and returns the order by which it divided the index |
| `SolutionModule::check_row_soundness` | Whether a row vanishes on the stored module. **Soundness only**: it does not establish that the module is the full solution set |
| `SolutionModule::columns`, `column`, `cols`, `modulus` | The stored basis and its shape |
| `unitary_split` | Splits `m` into `retained · split` with the two parts coprime, where `split` collects the full prime powers of `m` at primes not dividing the entry |
| `SolutionModule::extract_primitive_into` | A combination of the stored columns whose projection generates the unit ideal, reporting `Ok(false)` when none exists |
| `check_primitive_certificate` | Whether supplied entries generate the unit ideal on the named coordinates, independently of how they were produced |
| `obstruction_divisor` | A divisor of `L` at or above two on which a nonvanishing pairing stays nonzero, for `verify_modular_obstruction` |
| `rank_one_pinning_cost` | An upper bound on the residue operations a complete pinning check performs, before any work is done |
| `RankOnePinning::check` | Whether a scalar pair is pinned to rank one, or which condition failed |
| `folded_lift_workspace_size` | The `rows + cols + (rows + cols - 1)` residues a structured lift needs, against the `rows · cols` of the matrix itself |
| `folded_lift_cost` | The exact multiplication count a complete `check_folded_lift` will perform, before any work is done; zero for a shape with no positions |
| `construct_folded_lift` | Factors the geometric evaluation matrix into two scalings and a Hankel band, reporting `Ok(false)` when `θ` is not a unit and the shape needs its inverse |
| `folded_lift_entry` | Recovers any entry of the folded matrix with two multiplications |
| `check_folded_lift` | Whether a supplied factorization reproduces every entry of `θ^(i·j)`, checked against direct exponentiation |
| `frobenius_floor` | The certified lower bound on `rank(V T Vᵀ)` from the three other ranks |
| `check_two_sided` | Whether a claimed two-sided rank lies between that bound and either one-sided rank; a refusal refutes the data |
| `rank_floor_cost` | An upper bound on the integer operations of a floor check, before any work is done |
| `check_rank_floor` | Which measurement is guaranteed to reach half the rank, or which condition failed |
| `least_unit_exponent` | The least exponent below a stated limit at which a residue becomes one, by successive powers |
| `ratio_search_cost` | An upper bound on the multiplications that computation will perform, before any work is done |
| `order_prime_divisors` | The distinct primes of an order, by trial division of the order and nothing else |
| `check_uniform_order` | Whether a residue has a claimed order in *every* residue field of the modulus, or which prime refutes it, or the divisor to split on |
| `coprime_assignment` | The least common multiple of two orders, split into coprime divisors of each |
| `combine_orders` | A residue whose order is that multiple wherever both inputs have theirs |
| `order_growth` | Whether replacing an order by the multiple is progress, and the doubling bound |
| `split_moduli` | The two moduli the rule of section 8.4 retains at a nonzero nonunit witness |
| `check_digit_shape` | Whether a digit shape is admissible: two positions or more, thirty-two per position, the split a power of two |
| `multiplicity_margin` | The `4d + 4` the windows allow, for a shape of `d` positions |
| `digit_shift_cost` | An upper bound on the integer operations a shift will perform, before any work is done |
| `digit_box` | The modulus `q^d - 1` the digits run against, for shapes narrow enough to state it |
| `centre_shift` | The movement vector section 2.3 adds, one high and one low digit per position |
| `check_approximate` | Whether a multiplicity pair approximates the digits, or the first position that refutes it |
| `check_central` | Whether every digit sits in the central window, or the first that does not |
| `add_end_around` | Addition modulo `q^d - 1` by digit ripple, carrying the top carry back into the units digit |
| `subtract_end_around` | Its inverse, by the digit-wise complement |
| `apply_centre_shift` | Performs the shift and confirms the result is central, or names the position that refuted the premise |
| `recover_digits` | The exact second pass: the digits read straight off exact multiplicities |
| `pack_digits` / `unpack_digits` | Conversion to and from a single integer, where the shape is narrow enough for one; each refuses a value the shape cannot hold |

### Eliminate over a composite modulus

`SolutionModule` maintains a basis of the solutions of the conditions pushed so
far. `push_row` returns the factor by which that row cut the index down, so the
product of the returned orders is the index of the final module. A row that is
already satisfied returns one and changes nothing.

Distinguish the two row operations. `push_row` *imposes* a condition.
`check_row_soundness` only reports whether a row vanishes on what is already
stored, which is a weaker statement than the module being the complete solution
set of the rows seen; the name says so deliberately, because the earlier
`check_row` did not.

Residue arithmetic runs at the full `u128` modulus range. Products that fit use
a checked multiplication; the rest use double-and-add, which cannot overflow.

### Extract a generator of the unit ideal

`unitary_split(m, b, L)` raises `b` to the bit length of `L` modulo `m` and
takes a gcd. The result splits `m` into a part sharing a prime with `b` at every
prime power and a coprime part on which `b` is a unit. No factor of `m` is ever
named.

`extract_primitive_into` walks the stored columns and accumulates a combination
whose projection onto the chosen coordinates generates the unit ideal of
`Z/LZ`. It reports `Ok(true)` with the generator written to the caller's slice,
or `Ok(false)` with that slice zeroed when the projection admits no generator.
That is a mathematical answer, not a failure. An empty projection is never
primitive.

A prime survives the chain only while every scanned entry is divisible by it,
and every element of the module is a combination of the columns, so the greedy
scan succeeds exactly when some element of the module is primitive. The
particular generator returned depends on the scan order and is not pinned by
any fixture; only the certificate is.

`check_primitive_certificate` decides the same property for any vector, so a
second party can check a supplied generator without rerunning the extraction.

### Localize a modular obstruction

`obstruction_divisor` supplies the divisor argument of
`verify_modular_obstruction`. It returns `Ok(None)` when the pairing vanishes,
otherwise the unitary part on which the pairing is a unit, or `L` itself.

Two cautions. First, this function **sharpens** an obstruction; it does not
enable one. `L` is always a legal divisor once the pairing is nonzero, so
nothing here is required to make `verify_modular_obstruction` usable. The gain
is that a proper divisor localizes the obstruction and admits witnesses that
are only left-kernel vectors modulo that divisor. Second, the divisor is **not
minimal**: with `L = p³` and pairing `p`, this returns `p³` although `p²`
would serve. A minimal divisor is always a prime power, so naming one means
naming a prime of `L`, which these operations refuse to do.

To drive `verify_modular_obstruction` from an elimination, run the elimination
on the **transpose**: its left kernel supplies the witness, and the obstruction
is the pairing of that witness with the right-hand side.

### Pin a pair to rank one

`RankOnePinning` checks the five data conditions that force every two-by-two
minor of a scalar pair to vanish modulo `L`: the scalars are even under the
index negation, the weighted self-product of the distinguished vector is `L`
times a unit, each array acts on each vector by its scalar, the mixed terms
against the distinguished vector vanish, and the mixed products are symmetric
on distinct, nonopposite positions.

The incidence array is dense and row-major within each index: the entry for
index `i`, row `t` and column `x` is at `(i · rows + t) · cols + x`. Weight,
distinguished vector and incidence are read modulo `L²`; scalars and vectors
modulo `L`.

`check` reports `Pinned`, `PremiseUnmet(p)` naming the condition that failed,
or `Inconsistent`. The last means the conditions held and a minor did not
vanish, which cannot happen unless the criterion or its transcription is
wrong; it is reported rather than hidden.

Three limits are worth stating plainly.

- **The conditions are checked, never derived.** Whether the arrays really are
  the incidence data of a circle system is the caller's premise. Supplying
  unrelated arrays that satisfy the conditions yields a sound answer about
  those arrays and nothing about any geometry.
- **The implication is not proved here.** It is a theorem about the conditions;
  this library verifies the conclusion independently after the conditions pass.
- **This path requires `L < 2⁶⁴`,** because the conditions live modulo `L²` and
  the square must be representable. That is a limit of the representation, not
  of the criterion. Elimination and extraction remain full width.

The exemption for opposite positions is load-bearing rather than a convenience.
Under a genuine involution, evenness forces both scalar assignments constant
across a negated pair, so the minors there vanish whether or not the mixed
products are symmetric. Dropping the exemption would refuse configurations the
criterion accepts.

The swap is decided over **unordered** pairs, on the indices and on the columns
alike. The mixed product at `(i, j, x, y)` and the one at `(j, i, y, x)` are the
same sum with the two factors of each term written the other way round, so they
agree for every input, and the equality the criterion asks for at `(i, j, x, y)`
is the equality it asks for at `(j, i, x, y)` and at `(i, j, y, x)`. At `x = y`
it is trivially true. Visiting every ordered tuple therefore checked each real
equality `4·cols/(cols−1)` times over, and the condition is the dominant cost of
the whole check.

The exemption is what makes that deduplication delicate. An index pair is
skipped only when **both** orientations are exempt. No law is imposed on the
negation map, so it need not be an involution, and under a map that is not one
`(i, j)` can be exempt while `(j, i)` is not; the ordered sweep asked for that
equality through the orientation that is not exempt, so the unordered sweep
still owes it. A deduplication that skips the pair as soon as one orientation
is exempt, or as soon as either is, drops equalities the criterion asks for.

Call `rank_one_pinning_cost` first. It charges `2·rows` for the norm,
`2·indices·rows·(cols+1)` for the two row actions, `2·indices·cols·rows` for the
orthogonality, `rows·indices·(indices−1)·cols·(cols−1)` for the swap and
`2·indices²` for the two-by-two minors of the conclusion. The swap term dominates, so
`MAX_PINNING_WORK` binds well before `MAX_PINNING_DIMENSION`.

The figure is an **upper bound**, not an exact count. Four terms are exact; the
swap charges every unordered index pair although the check skips the pairs whose
indices are equal or negated, and which those are depends on the negation map
rather than on the shape. An accepted shape therefore cannot perform more
multiplications than the figure reports, which is the property the ceiling
needs.

### Fold the geometric evaluation matrix

The matrix `V` with `V[i][j] = θ^(i·j)` over `Z/DZ` need not be stored. The
identity

```
i·j = C(i+j, 2) − C(i, 2) − C(j, 2)
```

between **integers** splits the exponent into one part depending on `i`, one on
`j`, and one on their sum alone, so `V` factors as a row scaling, a Hankel band
and a column scaling:

```
V[i][j] = θ^(−C(i,2)) · θ^(C(i+j,2)) · θ^(−C(j,2))
```

`construct_folded_lift` fills the three arrays; `folded_lift_entry` recovers
any entry from them with two multiplications; `check_folded_lift` confirms a
supplied factorization against `θ^(i·j)` reached by repeated multiplication, so
the check never applies the identity it is testing.

Storage falls from `rows · cols` residues to `rows + cols + (rows + cols − 1)`.
At 64 by 64 that is 255 residues against 4096, and the ratio keeps improving
with the shape.

Three things are worth stating plainly.

- **`θ` must be a unit modulo `D` once the shape needs its inverse,** because
  the two minus signs are realized as powers of that inverse. A `θ` sharing a
  factor with `D` then yields `Ok(false)`: the lift does not exist. That is an
  answer about the input, not a failure. `construct_folded_lift` reaches the
  inverse through the same extended cofactors the extraction uses, so it still
  never factors `D`. Within two rows and two columns no inverse is needed —
  `C(0,2)` and `C(1,2)` are both zero, so every scaling is the unit — and an
  empty shape writes nothing at all, so the lift is built for any base at either
  end of the range. Refusing those shapes contradicted `check_folded_lift`,
  which accepts them.
- **Nothing here squares the modulus,** so unlike the pinning check this path
  runs at the full `u128` width.
- **This is the factorization, not a fast multiplication.** The reason to want
  a Hankel middle factor is that applying `V` then becomes a convolution rather
  than a dense product. That multiplication is not implemented here, and no
  claim about the cost of applying `V` is made. What is claimed is the storage
  and the exact recovery of any entry.

The two costs differ and are charged separately. Construction performs one
modular exponentiation per stored residue, so `rows + cols + (rows + cols − 1)`
of them, bounded only by `MAX_LIFT_DIMENSION`. Checking visits every position
of the matrix the lift stands for, so `folded_lift_cost` charges it
`3·rows·cols` multiplications — two to rebuild each entry and one to advance the
reference power — plus the exact cost of the per-row stride exponentiation, and
`check_folded_lift` refuses any shape whose total exceeds `MAX_LIFT_WORK`. The
stride of row `r` is `θ^r`, so its exponent is the row index and the
exponentiation costs `r.count_ones() + r.ilog2()`, summed over the rows. A shape
with no rows or no columns is charged nothing and not walked at all: there is no
position to verify, so the checker agrees the shape and returns. At the
dimension ceiling that is 65,538 multiplications in total, not the 131,072 a
flat charge of 32 per row would report; the earlier flat charge refused shapes
whose work fits, the widest being five columns of a 4,096-row check.
Construction is therefore cheap where checking is not: a shape can be built and
its entries read back when verifying the whole of it would be refused.

Either dimension may be zero, in which case the lift is empty and all three
arrays have length zero.

### Bound a two-sided rank from one-sided measurements

Measuring a residual `T` with a block `V` and keeping `V T Vᵀ` lets one block
see the row and column spaces at once. Frobenius' inequality in that shape is
unconditional over a field:

```
rank(V T) + rank(V Tᵀ) ≤ rank(T) + rank(V T Vᵀ)
```

so the two-sided rank has a floor, which is what `frobenius_floor` reports:

```
rank(V T Vᵀ) ≥ max(0, rank(V T) + rank(V Tᵀ) − rank(T))
```

`check_two_sided` places a claimed two-sided rank in the closed window between
that floor and either one-sided rank. The ceiling is not in the cited theorem
and does not need to be: `V T Vᵀ = (V T) Vᵀ` and `V T Vᵀ = (V Tᵀ Vᵀ)ᵀ`, and the
rank of a product is at most the rank of either factor. The window is never
empty, because `left` and `right` are each at most `rank`. A `false` **refutes**
the four numbers — no matrices over a field have those ranks. It does not
confirm that any do.

`check_rank_floor` is the averaging step over a list of measurements. Given the
rank of `T`, its order `c`, a window `k` and the two one-sided ranks per
measurement, it decides five conditions and, when they all hold, names a
measurement whose floor reaches at least half the rank of `T`. Refusal names
the condition that failed; `Inconsistent` means the conditions held and no
measurement reached the floor, which cannot happen unless the criterion or its
transcription is wrong.

Four things are worth stating plainly.

- **This module never sees a matrix.** Both statements reach their matrices
  only through ranks, so it takes the ranks. It therefore cannot confirm that
  the numbers are the ranks they claim to be: that is the caller's premise, the
  same as the incidence arrays above. Ranks carrying their own certificates come
  from the core crate's `rank_with_certificate` and `check_rank_certificate`
  over `Rational128Matrix`; pairing the two is yours to do.
- **Two conditions are not in the criterion.** A one-sided rank cannot exceed
  `rank(T)`, and `rank(T)` cannot exceed the order — both hold by construction
  where the criterion is stated, and must be enforced where bare integers
  arrive. Without the first, one-sided ranks above `rank(T)` reach the floor
  trivially while the loss bounds still pass on truncated subtraction.
- **The conclusion checked is the floor, not the true rank.** The criterion
  concludes about the true two-sided ranks, which the supplied data does not
  determine. Its argument uses only Frobenius, so the same conclusion holds for
  the floor, and because the floor never exceeds the true rank, establishing it
  establishes the criterion's conclusion too.
- **Where the loss bounds come from is not checked.** In the source they come
  from a folded Wronskian with a `θ` of multiplicative order at least `12c`.
  None of that is required or represented here.

`rank_floor_cost` charges `5` operations per measurement plus `4`. Both
ceilings are generous enough that a checked product of two in-range values can
still overflow a `u64`; such a configuration is refused as a capacity failure,
which carries no verdict.

### Certify a multiplicative order without factoring the modulus

The structured lift above needs a `θ`, and the measurement it serves needs one
of known multiplicative order. Finding it is a scan: hold an element whose
order is *the same in every residue field* of the working modulus, test each
candidate against that order, and either adopt the candidate or replace the held
element by one of the least common multiple order. The modulus is never
factored at any point.

`check_uniform_order` is the invariant. For `g` with `g^e ≡ 1`:

```
g has order exactly e in every residue field of D
  ⟺  gcd(g^(e/p) − 1, D) = 1 for every prime p dividing e
```

Order `e` modulo `D` alone is **not** enough: `4` has order two modulo `15` and
order one modulo `3`. The test's outcomes are the scan's outcomes.

| Outcome | What it means | What the scan does |
| --- | --- | --- |
| `Uniform` | the order holds in every residue field | keep going |
| `NotAnExponent` | `g^e ≢ 1`, so `e` is not an exponent at all | the claim was wrong |
| `Smaller { prime }` | `g^(e/p) ≡ 1` modulo the whole modulus | the true order is a proper divisor |
| `Split { prime, divisor }` | `g^(e/p) − 1` is a nonzero nonunit | split the modulus and continue on each part |

The primes of `e` are scanned in increasing order and the first gcd that is not
one decides, so the verdict is a function of the input alone.

`split_moduli` applies the split, returning `gcd(D, z)` and the unitary
complement — a second part of `1` is the rule's discard case, reported rather
than hidden. Both parts are strictly smaller than the modulus and coprime, and
every prime of the modulus divides one of them, though their product may be a
proper divisor of it.

`least_unit_exponent` is the order computation itself, by successive powers —
no factoring of any kind. Its answer is the order *modulo the modulus*, which is
weaker than a uniform order; feed it to `check_uniform_order` for that.

`coprime_assignment` and `combine_orders` are the replacement step. Each prime
power of the multiple goes to whichever side carries it higher, the two inputs
are powered down to those coprime divisors, and the product has the multiple as
its order in every residue field in which both inputs had theirs — coprime
orders multiply in any abelian group, so no field is needed.

Three things are worth stating plainly.

- **The scan is not here.** The loop over candidates, its split tree and the
  guarantee that some candidate below `12c` works are the caller's. So is any
  claim that `12c` is the right bound. This module supplies the steps.
- **The order is factored; the modulus is not.** `order_prime_divisors` trial-
  divides the order, which is what the source licenses, and the cost is bounded
  by a constant: a `u32` with no prime factor below its square root is prime, so
  65,535 divisions always suffice, and a `u32` has at most nine distinct primes.
  Nothing here factors the working modulus.
- **`combine_orders` assumes its input orders.** It does not check them.
  Certifying the result is a separate `check_uniform_order` call, and the
  composition is yours to make.

`ratio_search_cost` is one fewer than the limit of the successive-power
computation, and the only cost here that grows with an argument. It is an
**upper bound**, not an exact count: the power tested at the limit is never
advanced, because the next exponent is outside the range being searched, and a
search that finds the exponent `e` performs `e − 1` multiplications and stops.
Only an exhausted search reaches the figure. The ceiling is compared against the
limit itself, so the shorter count does not admit a longer search.

### Shift an exponent into the central digit window

Section 2 recovers an exponent from two multiplicity estimates. The estimates
are not exact; what makes them usable is that adding a *movement* built from
them drives every digit of the exponent into a narrow window around the middle
of its range, where the second pass can read the digits off exactly. This module
is that shift, its inverse and the arithmetic underneath, and nothing else.

A shape is `d` positions of a split `s`, and it is admissible when

```
2 ≤ d        32·d ≤ s        s is a power of two
```

An exponent is carried as two digits per position — a high half and a low half,
each below `s` — against the modulus `q^d − 1` for `q = s²`. It is carried that
way because it does not fit otherwise: at two positions and split 64 the modulus
is already `2^24 − 1`, and at 256 positions and split 8192 it has over six
thousand bits. `pack_digits` and `unpack_digits` exist for the shapes narrow
enough to state as one integer, which the shift does not require.

The two are inverse on the canonical range `0..=digit_box(shape)` and are
defined nowhere else, so each refuses a value outside it as
`DimensionMismatch`: a digit at or above the split going in, an integer above
the box coming out. `unpack_digits` tests the range before it writes anything,
so a refusal leaves the caller's arrays as they were. The alternative — taking
the lowest `d` digits of a larger integer — returns the value modulo the box
dressed as an answer, which is how an earlier revision behaved: one above the
box unpacked to every digit zero, the same answer as zero itself, and reported
success. Where the box is the whole `u128` range, at eight positions and split
256, no value can be refused and the test costs one comparison.

Given multiplicities `ν` and `μ`, the shift adds the movement whose digits are

```
high[i] = (s/2 + s − ν[i] mod s) mod s        low[i] = (s/2 + μ[i] + 1) mod s
```

and the guarantee, with `e = 4d + 4`, is that every shifted digit lands in

```
s/2 − e  ≤  high[i]  ≤  s/2 + 1            s/2  ≤  low[i]  ≤  s/2 + e + 1
```

provided the multiplicities *approximate* the digits — meaning
`(ν[i] + s − high[i]) mod s ≤ e` and `(μ[i] + low[i] + 1) mod s ≤ e` at every
position. `apply_centre_shift` decides that premise, performs the shift and
confirms the window; `check_approximate` and `check_central` decide the two
predicates on their own.

The addition is modulo `q^d − 1`, not `q^d`, so the carry out of the top
position comes back into the units digit. `add_end_around` does that, and it
handles the case a plausible implementation gets wrong: a result can have every
digit at its maximum, which is the same residue as zero, and is normalized to
zero. That happens on both branches — the carry out can be zero, and the
end-around ripple itself lands there when both operands are the modulus — so
both normalize. `subtract_end_around` inverts the addition by adding the
digit-wise complement, reaching the all-maximal result when it subtracts zero
from the modulus, and normalizing it the same way. Both check every position of
both operands before writing any digit, so a refused call leaves the caller's
vectors untouched and can be retried.

Four things are worth stating plainly.

- **The interpolations are not here.** Producing `ν` and `μ` needs a field and a
  polynomial ring; this module takes them as a premise, exactly as the source's
  `Approximate` does. It cannot confirm that a supplied multiplicity is the
  multiplicity of anything. A caller handing it arbitrary vectors gets
  `NotApproximate`, which refutes the pair rather than reporting a failure.
- **Admissibility is enforced, not assumed.** Every entry point rechecks all
  three conditions, because the window argument needs the split wide enough to
  hold two windows either side of the centre and the carry argument needs the
  radix to be a power of two.
- **There is one centre, not two.** Both halves centre on `s/2` and both digits
  run over `[0, s)`. A design with independent centres and ranges per half is
  not what the source does and is not what this implements.
- **`Escaped` should never appear.** It is the verdict for the premise holding
  while a shifted digit leaves the window, which cannot happen unless the
  underlying theorem or this transcription is wrong. It is reported rather than
  asserted so that a caller sees it instead of a panic.

`digit_shift_cost` is an upper bound rather than an exact count, because the
end-around ripple stops as soon as no carry propagates. Everything here is
linear in the number of positions and nothing else.

## Resources

For \(r\) rows and \(c\) columns, the Smith constructor takes \(rc\) scratch entries, \(2r^2+2c^2\) transform entries, and \(\min(r,c)\) diagonal entries. The Hermite constructor takes \(rc\) form entries and \(2r^2\) transform entries. Each charged transformation updates the work matrix and both transform buffers. The supplied limit counts nontrivial transformations. The constructors can also scan columns, pivot rows, and remaining blocks between transformations. Growth in the transforms can exceed the growth in the invariant factors. Capacity or work limit failures carry no mathematical verdict, and callers must discard partial constructor outputs.

### Compact transformation certificates

The compact constructors use the same Euclidean reductions as the dense
constructors. Smith uses one matrix-sized work slice plus the diagonal.
Hermite uses one matrix-sized output slice. Both write one `TransformStep`
per nontrivial operation into a caller-owned buffer. Initialize it with
`TransformStep::PADDING` and submit exactly `&log[..summary.steps]`.

Independent replay copies the original matrix into matrix-sized scratch,
applies the ordered operations, compares every claimed entry and checks
normalization. A swap or sign change is self-inverse. A subtraction between
distinct lines has an integer inverse given by the opposite addition.
These identities establish the unimodularity of the entire logged change
of coordinates. Hermite replay permits row steps only. Padding, out-of-range
indices, and same-line shears are rejected even if they would leave a
particular zero matrix unchanged.

The transformation limit counts steps. A step touches at most the length
of its selected row or column. Constructor log storage is proportional
to the number of steps. A short log buffer yields
`Lattice(LatticeError::Capacity)`. Exceeding the transformation limit yields
`WorkLimit`. Arithmetic uses checked signed 128-bit products, sums and
negations. Discard partial outputs after a late failure. Successful
verification returns the rank of the claimed normal form. Consumers that
need explicit changes of basis for solving or kernel extraction can use
the dense certificate APIs.

For example, the matrix `[1, i128::MIN]` reduces to `[1, 0]` with one
logged column subtraction using coefficient `i128::MIN`. Its dense forward
transform would contain positive 2^127, outside this profile's scalar range.

The companion is heap-free and dependency-free. The modular solver uses
integer Smith reductions. An independently constructed Howell form has a
separate contract.

## Verification

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/OPTIONAL_PROFILE_PACKAGES.md).

```bash
cargo +1.100.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked --release
```

The factor-free operations are cross-checked against independent Python
references that answer each question a different way, and the published
fixtures carry the expected answers. Run all five from the repository root.

```bash
python3 verification/b01_reference.py --check
python3 verification/b02_reference.py --check
python3 verification/b03_reference.py --check
python3 verification/b04_reference.py --check
python3 verification/b05_reference.py --check
```

The third also sweeps the whole `L = 2` configuration space exhaustively and
confirms that the five conditions imply vanishing minors throughout. That
sweep, not the fixture replay, is what tests the implication: the replay only
establishes that the two implementations agree about which conditions hold.
The fourth checks the uniform-order criterion against the orders of the
residue fields, which it obtains by factoring the modulus the production code
never factors, and recomputes the rank-floor conditions measurement by
measurement. The fifth sweeps the window algebra and the end-around ripple
exhaustively at a narrow split against integer arithmetic, and confirms that
subtraction inverts every addition.

For host timings of these operations, including the cost above the 64-bit
boundary, see the [factor-free modular
benchmark](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#factor-free-modular-algebra).

```bash
cargo +1.100.1 run --offline --locked --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- --smoke
cargo +1.100.1 run --offline --locked --release --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- --measure
```

The regression suite compares Smith factors with independent determinantal minors, checks inverse transforms, and tests noncommuting right updates, saturated kernels, canonical Hermite forms, zero-dimensional inputs, and resource exhaustion. It also compares full modular solution families with brute-force enumeration, checks obstruction witnesses against the original input, and exercises full-width modular arithmetic and factored counts. The S11 profile remains subject to source review and production admission under v1.8 §13.6.
