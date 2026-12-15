# Generic Lean checker refinements

The [registry](registry.json) lists executable Boolean predicates on typed rational
inputs and their general acceptance theorems. Each theorem quantifies over every
input of its declared type. The [kernel controls](PortableCheckerControls.lean)
evaluate accepting and rejecting inputs by Lean kernel reduction.

| Portable outcome | Input accepted by the Lean predicate | Consequence proved |
| --- | --- | --- |
| Filter optimum, flat dual | All listed signs have box weights in the unit interval, zero nonconstant moments and a sufficient constant moment. The chosen sign and coefficient vector attain the stated cost and pass a boundary test. | The polynomial is nonnegative in real part at every angle. Every normalized real vector at any allowed sign has cost at least the claimed value. |
| Filter optimum, contacts | Signed boxes have nonnegative contact decompositions. | The chosen polynomial attains the stated minimum over normalized real competitors with nonnegative real part on the circle. |
| Filter optimum, Toeplitz | Each signed box yields a rational Gram factorization of the shifted matrix. | The same optimum implication holds without a rational contact assumption. |
| Filter interval | The submitted polynomial has a factorization and piecewise Bernstein proof. Each sign admits a contact lower bound. | The feasible upper endpoint and universal lower bound enclose the minimum. |
| Linear inconsistency | Exact left multiplier annihilates the original matrix and pairs nontrivially with the right-hand side. | The original system has no real solution. |
| LP infeasibility | The multiplier is dual nonnegative on every column and strictly negative on the right-hand side. | No nonnegative real point satisfies the constraints. |
| LP optimality | A nonnegative feasible primal point, a dual feasible multiplier and agreement of both objective values with the claimed value. | The supplied point attains the claimed value, which bounds the cost of every real feasible point. |
| LP unboundedness | A nonnegative feasible point and a nonnegative null ray of strictly decreasing cost. | A real feasible point exists below every real objective bound. |
| Stopping cover | A recursive stopping/splitting witness on a typed rational binary tree. Every selected node is eligible and at or below the threshold. | A complete cover exists and the real stopping value is at most the threshold. |
| Strict high path | A recursive choice of children ending at a leaf. Every eligible node visited has cost strictly above the threshold. | A high path exists and the real stopping value exceeds the threshold. |
| Affine quadratic minimum | Feasibility, objective, kernel span and coordinate identities, restricted stationarity, exact LDL, inverse identity and positive pivots. | The point attains the claimed objective and every other feasible real vector has strictly greater objective. |
| Spectral shift | Ambient and coordinate shapes, projection identities, shift and leakage budget, full-complement Frobenius residual and shifted projected PSD factorization. | The target Hermitian lower bound holds on every complex ambient direction. |
| Shifted factor | Symmetry, positive rational shift and a strictly bounded squared Frobenius residual for the supplied rectangular factor. | The exact real matrix is symmetric and its quadratic form is positive on every nonzero vector. |
| Positive LDL | Symmetry, a unit lower triangular factor, strictly positive rational pivots and exact entrywise reconstruction. | The real matrix is positive definite. The unit lower triangle supplies determinant one and hence injectivity. |
| Singular Schur | The full symmetric matrix, predecessor LDL, original-coordinate kernel and coupling, exact padded direction, and a strictly negative value at the submitted witness. | The predecessor is PSD and the full matrix has the claimed negative complex-form energy at that real witness. |
| Polynomial SOS | Coefficient-wise equality between the target and the sum of the submitted polynomial squares, computed by exact convolution and addition. | The target evaluates nonnegatively on every real input. |

## Flat filter certificates

The [filter checker](PortableFilterCheck.lean) accepts a normalized rational vector with either an absolute-sum bound or a rational subdivision of the Chebyshev interval. For each sign $s$, a box vector $w$ with $0\le w_i\le1$ gives $w_i y_i \le \max(0,y_i)$ for $y_i=s(A b)_i$. When all nonconstant components of $s A^\mathsf{T}w$ vanish, the sum on the left equals the constant moment for **every** real competitor $b$ with $b_0=1$. The theorem checks this lower bound for the full input sign list and proves attainment and boundary positivity for the proposed vector.

The [tied-row fixture](../../qa/integration/filter/multitie/proof.json) uses the coefficients $(1,1/2)$ and two tied weights $1,1/2$. Its value is $17/2$. The [controls](PortableFilterControls.lean) include damaged witnesses and a polynomial requiring subdivision. A valid certificate with a nonzero higher moment is outside this refinement. It still has the existing exact Toeplitz checker.

To render a standalone application from a directory containing `goal.json` and `proof.json`, run these commands from the repository root in the pinned Lean and Mathlib environment. Use a fresh directory. The supplied goal must come from the caller.

~~~sh
mkdir flat-replay
node verification/formal/fixture_controls.mjs qa/integration/filter/multitie flat-replay --filter-only
cp verification/formal/PortableFilterCheck.lean flat-replay/
cd flat-replay
export LEAN_PATH="$PWD:$LEAN_PATH"
lean -j1 --trust=0 -DwarningAsError=true -o PortableFilterCheck.olean PortableFilterCheck.lean
lean -j1 --trust=0 -DwarningAsError=true PortableFixtureControls.lean
~~~

The generator admits the original bytes with the opt-in policy, checks flatness and emits typed Lean input, a reduction and an application of `check_sound`. Only successful kernel checking establishes the generated declarations. Large instances can exceed Lean's reduction budget. The general theorem is independent of the number of examples replayed.

## Contact, Toeplitz and interval filter certificates

The nonflat theorems impose an additional condition on each normalized real competitor $b$. Its polynomial must satisfy $\sum_j b_j\cos(j\theta)\ge 0$ at every angle. For the two-column [contact fixture](filters/contacts/proof.json), the normalized vector $(1,-2)$ has cost zero for the positive sign, but fails this condition. The genuine optimum is one.

| Standalone option | Inputs beside `goal.json` and `proof.json` | Kernel implication |
|---|---|---|
| `--filter-only` | Flat moments in the original optimum packet | Lower bound for every normalized real vector |
| `--contacts-only` | [contacts.json](filters/contacts/contacts.json) refining the same signed boxes | Attained optimum over circle-positive competitors |
| `--toeplitz-only` | Original optimum packet. The exporter constructs rational factors | Attained optimum over circle-positive competitors, including singular lower certificates |
| `--bounds-only` | A `positiveRealFilterBoundsV1` packet with contacts and a Bernstein certificate | A feasible upper endpoint and a lower bound for all allowed signs. Equal endpoints prove optimality |

The [contact predicate](PortableContactCheck.lean) checks that the signed moments equal $v e_0 + \sum_k t_k(T_j(x_k))_j$, with $v$ at least the claimed lower bound, $t_k>0$ and $x_k\in[-1,1]$. Pairing with a feasible vector gives at least $v$. The common bound equals the smallest sign-specific value. The auxiliary contact file uses canonical JSON and must match the admitted boxes in sign and order. The binding records its digest.

The [Toeplitz predicate](PortableToeplitzCheck.lean) checks the entire shifted moment matrix against $L D L^\mathsf{T}$ with $D$ diagonal and nonnegative. It accepts singular factors. Two reflections give an orthogonal shift on the finite Gram vectors. Diagonalizing the symmetric part of the shift supplies the real cosine representation needed for the lower bound. This proof includes matrices with no rational-node representation. The [five-column control](filters/toeplitz/proof.json) forces $T_4(x)=-1$ on the negative-sign residual support and hence $x=\pm1/\sqrt2$. The exporter records a digest of its generated factors. Lean independently checks their entries.

The [Bernstein predicate](PortableBernsteinCheck.lean) expands the original Chebyshev polynomial and checks the exact coefficient identity with $(1+x)^p(1-x)^q S(x)^2 R(x)$. A split certifies both halves. At a leaf $[l,r]$, the exporter absorbs the positive normalization into weights on $(x-l)^i(r-x)^{d-i}$. Lean checks all weights and the expanded polynomial identity against $R$. The degree and binomial change of basis used in JavaScript do not enter the proof as assumptions. The [controls](PortableBoundaryControls.lean) cover zero endpoints, an interior square, strict intervals, equality, invalid factors and faulty contact masses.

For example, replay the [arithmetic endpoint](../../qa/integration/filter/endpoint/goal.json) for ratio 6/5 at height 128. It uses a factor $1+x$ and has equal endpoints $1505746/12959$. Run from the repository root with the pinned compiler and absolute Mathlib search paths.

~~~sh
mkdir endpoint-replay
node verification/formal/fixture_controls.mjs qa/integration/filter/endpoint endpoint-replay --bounds-only
cp verification/formal/Portable{Filter,Contact,Bernstein}Check.lean endpoint-replay/
cd endpoint-replay
export LEAN_PATH="$PWD:$LEAN_PATH"
for module in PortableFilterCheck PortableContactCheck PortableBernsteinCheck PortableFixtureControls
do
  lean -j1 --trust=0 -DwarningAsError=true -o "$module.olean" "$module.lean" || exit 1
done
~~~

For a smaller strict interval, replace the fixture path with `verification/formal/filters/bounds`. For the contact and Toeplitz examples use the corresponding directories in [filters](filters), the option in the table and the modules `PortableFilterCheck` followed by `PortableContactCheck` or `PortableToeplitzCheck` respectively. Generate the larger arithmetic packets with `python3 -B verification/research/filter_panels.py --out-dir panel`. Emission only prepares a replay. Large instances can exceed kernel resources even when all exact portable verifiers succeed. The generator caps the expanded Bernstein leaf strings at 1 MiB and the complete generated source at 4 MiB.

Run `python3 -B verification/formal/test_filters.py` to check the bindings and rejection of changed targets, boxes, factors, covers and contact data. The hosted replay uses small witnesses for each registered theorem.

## Large contact replays

The optional [chunked exporter](contact_chunks.mjs) admits the original optimum packet and checks that every auxiliary contact refines the same box. It partitions the original rows in order into blocks of at most 16. The [Lean composition theorems](PortableFilterChunks.lean) check each block's attained cost and signed moments, add the results by a binary tree, then close the global lower bound with the contacts. The kernel reuses the absolute-sum proof for `l1` witnesses. For `chebyshev` it checks a freshly derived Bernstein cover. Both paths use the same coefficients as every block.

Run from the repository root in Bash with pinned Lean and absolute Mathlib search paths. Use fresh output directories. Omit the first command if the panel already exists.

~~~sh
set -e
python3 -B verification/research/filter_panels.py --out-dir panel
mkdir large-replay
cp verification/formal/Portable{FilterCheck,ContactCheck,BernsteinCheck,FilterChunks}.lean large-replay/
export LEAN_PATH="$PWD/large-replay:$LEAN_PATH"
flags=(-j1 -M1750 -DElab.async=false --trust=0 -DwarningAsError=true)
for module in PortableFilterCheck PortableContactCheck PortableBernsteinCheck PortableFilterChunks
do
  (cd large-replay && lean "${flags[@]}" -o "$module.olean" "$module.lean")
done
for id in 6-5-512 33-32-1024
do
  mkdir "large-replay/$id"
  node verification/formal/contact_chunks.mjs "panel/$id" "large-replay/$id"
  (cd "large-replay/$id" && lean "${flags[@]}" ContactChunks.lean)
done
~~~

| Panel case | Blocks | Attained minimum |
| --- | ---: | ---: |
| 6/5 at 512 | 32 | 16985119367/1233414 |
| 33/32 at 1024 | 64 | 24 |

Each `contact-chunks.json` binds the proof, goal, contacts and generated source bytes. Only a successful Lean run verifies `Encabulator.ContactChunks.conclusion`. Its objective is the sum of the displayed blocks. The link from the packet bytes to the in-order block partition remains an exporter responsibility. The exporter caps input at 4096 rows and generated source at 4 MiB. Other optima may need a different positivity certificate or exceed kernel resources.

## Binding to fixtures

The source and emitted receipts identify the imported finite theorems, the checked
Lean declarations, their axiom dependencies and the exact implementation bytes.
The existing [signed Gram refinement](../../docs/adr/proof-v1-lean-signed-gram-checker.md)
has its own predicate, generic theorem and concrete instance receipt.

The [fixture generator](fixture_controls.mjs) also passes each registered portable
proof and independently supplied goal through the native Node admission interface.
It renders the target objects and submitted evidence into the registered typed
Lean predicate. The kernel proves each Boolean acceptance by reduction, then
applies that rule's registered general theorem to the accepted data. The
receipt binds the proof bytes, goal bytes, generated Lean declaration and checker
name for each fixture.

The linear predicates use dimension-indexed matrices and vectors. The stopping
predicates use a recursive tree and recursive witness. The polynomial predicate
uses ascending coefficient lists with zero extension. These types specify the
mathematical objects after input validation. Equivalence between the Rust or
JavaScript wire decoders, budgets, loops and these Lean predicates remains a
separate implementation-refinement obligation.

The hosted Linux kernel job runs these checks after replaying the portable
instances. It reuses the already compiled pinned source modules, runs Lean with
`--trust=0` and warnings as errors, and archives the normalized kernel output
and `generic-refinement-receipt.json`. To reproduce in the prepared environment
with the pinned Lean compiler on PATH and absolute Mathlib entries in LEAN_PATH:

```sh
python3 -B -I verification/formal/replay.py /path/to/hosted/replay /path/to/new-output
```
