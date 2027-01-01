# Based complexes, K-theory calculations and filtered targets

The [19 examples](../companions/solver/examples/homological) are complete `goal` objects. Each file name identifies the method. Select an objective in the corresponding scope and inspect the resulting conclusion. A successful replay can certify a negative answer. For example, a separating functional certifies that a proposed pair of maps has no cochain homotopy.

[Composition](SOLVER_COMPOSITION.md) now connects filtered lifts to their target, an exact sequence to a presentation row, and a bounded action to its page product. See the [five checked pilots](COMPOSITION-PILOTS.md) for exact input restrictions. The [graded Lean example](COMPOSITION-LEAN.md) establishes its own filtered-to-indexed identification and uses output rows for its differential. The finite complex inputs below still use columns.

For [integral compression](INTEGRAL-COMPRESSION.md#supply-your-own-complex), supply target rows, source columns and integer entries encoded as decimal strings. When transferring a column-based example, transpose the storage layout once, preserve the basis order and check both neighboring products. A rational basis change can discard integral torsion, so the integer solver checks its own changes of basis.

## Run and verify

From the repository root, with Cargo dependencies and Lean 4.37.1 installed, run

```sh
cargo test --locked --test graded_core
cargo test --locked --manifest-path companions/solver/Cargo.toml --test homological
cargo build --locked --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-solver
python3 -IB companions/solver/tests/test_homological.py \
  "${CARGO_TARGET_DIR:-companions/mcp/native/target}/debug/encabulator-solver"
python3 -IB companions/solver/tests/test_lean.py lean
```

The [Rust producer](../companions/solver/src/homological.rs) uses incremental column reduction. Native replay reconstructs the canonical answer. The [Python verifier](../verification/check_solver_homological.py) uses independent rational arithmetic and row reduction. It checks submitted witnesses, reconstructs the maps and compares the conclusion and scope. The [CLI tests](../companions/solver/tests/test_homological.py) include a corrupted proof and a corrupted conclusion for each accepted goal.

A result depending on a Lean declaration includes the qualified name, version and digest of the complete module containing the statement and proof. Rust embeds those bytes. Python pins their digests separately. Offline qualification runs the pinned kernel with warnings as errors, checks the complete declaration list and only allows `propext`, `Classical.choice` and `Quot.sound` as axioms. The solver does not run Lean on each request. The transfer results are conditional on their stated premises. The numeric checks in Rust and Python supply finite instances. The elimination implementations and translation from JSON are outside the Lean proofs.

## Input conventions

Each goal uses `format = "encabulator/solver-goal-v1"`, `kind`, `method` and `ring`. The fields below are additional and exact. A complex has `grading` (`chain` or `cochain`), `degrees` and `d`. The basis key is its zero-based index. Every listed group is complete and all omitted degrees are zero. Chains convert to cochains by $C^i=C_{-i}$. All output degrees are cohomological.

Matrices are **lists of columns**. Matrix $A$ sends basis element $j$ to column $j$. Rational entries are reduced strings such as `"0"` or `"-3/7"`. Integer entries have denominator one and omit the denominator. The four Smith transform matrices in the proof use the row-major convention of `linear::SmithCertificate`. Empty groups and zero-dimensional maps are allowed when their shapes agree. For example,

```json
{"grading":"cochain","degrees":[0,1],"d":[["0","2"],["0","0"]]}
```

has zero rational cohomology and integral cohomology $\mathbb Z/2$ in degree one.

Unless a method specifies a different bound, complexes have at most 24 generators with degrees from −1024 to 1024. Set `limits.max_bits` for the request. The input bound is the smaller of this value and 96 bits, applied separately to numerator and denominator. Reduction pivots and Smith witnesses have a 4,096-bit ceiling, also reduced by the request. For page calculations the prime itself must fit. Native replay and the Python dispatcher enforce the requested width. A coefficient of $2^{64}$ or $1/2^{64}$ requires 65 bits even in an acyclic complex. The [CLI regressions](../companions/solver/tests/test_homological_limits.py) replay the same evidence above and below each limit. The [root checks](../src/chain_map.rs) use checked 128-bit rational operations and can refuse an intermediate overflow sooner. Budget exhaustion, malformed input and a failed witness search leave the requested mathematical conclusion unproved.

A `based_homology` request with more than 24 generators or a presentation over the size limits below makes `encabulator-solver solve` exit with code 2. It writes one JSON error to stderr and creates no case directory. For `based_homology`, inspect `max_generators`. Presentation errors also report `max_relations` and `max_total_generators`. A valid request that exhausts its work budget still produces an `open` receipt and, with `--out`, a resumable checkpoint.

## Chains and exactness

All these methods use `finite_complex`. Except where stated, the coefficient ring is `Q`. Every differential has degree one and square zero. Cochain maps must have degree zero and commute with the differentials.

| Kind and method | Fields and checked calculation |
|---|---|
| `chain.homology / based_homology` | `complex`. Over `Q`, cycle representatives modulo the boundary span. Over `Z`, a Smith decomposition $UAV=D$ for each outgoing differential gives the kernel basis in the last columns of $V$. A second Smith decomposition applies to the incoming boundaries in kernel coordinates. |
| `chain.exact / minor_pair` | `shape=[a,n,m]`, `incoming`, `outgoing` for a pair of maps $a\to n\to m$ with dimensions up to 64. Verify the zero composite and complementary rank minors. |
| `chain.exact / gap_witness` | Same pair. Verify the gap, representatives and dual functionals which pair to the identity and annihilate boundaries. |
| `chain.exact / minor_pair` | Alternatively supply `left`, `middle`, `right` complexes with `inclusion` and `projection`. Verify a short exact sequence, induce the first two maps, lift each right-hand cycle $x$ to $y$ and solve $i(z)=dy$. Changing $y$ by $i(w)$ changes $z$ by $dw$. Verify all three composites and ranks in the long exact sequence. |
| `chain.exact / parity_sequence` | `cutoff` from 4 to 32. Check the existing even and odd moment bases, their parity sequence and exactness of the reduced shift in free coordinates. The center evaluates the first coordinate and the other coordinates have multipliers $5,\ldots,K$. |
| `chain.homotopy / homotopy_equations` | `source`, `target`, `f`, `g`. Solve the shared system $f-g=dh+hd$ with $h$ of degree −1, or certify inconsistency by a dual row. Source dimension times target dimension is at most 144. |
| `chain.cone / cone_comparison` | `source`, `target`, `f`. Compute the cohomology of $B^n\oplus A^{n+1}$ with differential $(b,a)\mapsto(d_Bb+fa,-d_Aa)$. Acyclicity detects a quasi-isomorphism. |
| `chain.tensor / koszul_tensor` | `source`, `target`. Totalize with the right index varying fastest and at most 48 product generators. Return the signed braiding and $d(x\otimes y)=dx\otimes y+(-1)^{\lvert x\rvert}x\otimes dy$. |

## K-theory calculations

| Kind and method | Ring and scope | Evidence |
|---|---|---|
| `k.presentation / grothendieck_smith` | `Z`, `finite_presentation` | Up to 32 active generators and 48 integer relation columns. All generator names must be distinct. The Smith transforms and inverses recover representatives and relations for this abelian group. |
| `k.field / field_classes` | `Q`, `field_coordinates` | Degree zero checks a split exact triple. Degree one checks a determinant and reduction by elementary additions. |
| `k.milnor / symbol_derivation` | `Q`, `symbol_calculation` | Derivation of zero or a nonidentity tame symbol in degree two. |
| `k.comparison / higher_interface` | `Q`, `finite_diagram` | A finite split flag, its quotient diagram and matching degree indices. |

For explicit `relations`, a generator is active if it has a nonzero coefficient in any relation. Inputs with 33 to 128 generators may have up to 32 active rows. The proof records their zero-based indices in `active_rows` and the Smith witness on those rows in `smith`. The checker reconstructs that list from the original columns. Every all-zero row contributes one free summand to the answer. For example, 51 generators with relations $2g_1$ and $6g_{50}$ give free rank 49 and torsion factors 2 and 6.

For a presentation built from rational vector spaces, replace `relations` by `dimensions`, `exact` and `isomorphisms`. This form accepts at most 32 generators and 48 exact triples and isomorphisms combined. The dimensions follow the generator order. Each exact triple names `left`, `middle` and `right` and supplies `inclusion` and `projection`. Each isomorphism names `from` and `to` and supplies `matrix`. The solver verifies splittings and inverses before generating $[B]-[A]-[C]$ and $[A]-[B]$. Both input forms describe the supplied presentation only. The solver has no completeness theorem for a whole exact category.

For `degree=0`, supply `shape=[a,n,c]`, `inclusion` and `projection`. The proof includes a section of the projection and a basis decomposing the middle space into lines. [KCoordinates](../companions/solver/lean/KCoordinates.lean) checks additivity and the inverse maps between the group completion of dimensions and $\mathbb Z$. For `degree=1` supply a nonsingular `matrix` of order at most 20. The proof includes the inverse and row additions `[i,j,x]` that add $x$ times row $j$ to row $i$. They reduce the matrix to $\operatorname{diag}(\det A,1,\ldots,1)$. The empty matrix has determinant one. The Lean normal-form rule compares two reductions given preservation of the coordinate by elementary steps and stabilization. It does not formalize determinant theory for arbitrary rings or a general K-theory comparison theorem.

For Milnor symbols give `prime` from 2 to 65521, `symbols` of the form `[m,x,y]` and `steps` from the following list. Each list has at most 4096 entries. Multiplicities are nonzero integers of absolute value at most 1024. Both symbol entries must be nonzero.

- `["steinberg",m,x]` removes $m\{x,1-x\}$.
- `["left",m,x,y,z]` replaces $m\{xy,z\}$ by $m\{x,z\}+m\{y,z\}$.
- `["right",m,x,y,z]` performs the corresponding expansion in the second coordinate.

Writing $x=p^ru$ and $y=p^sv$ gives the tame symbol $(-1)^{rs}u^s/v^r$ modulo $p$. A trivial residue with a nonempty residual expression is inconclusive.

### Decision on higher groups

The [worked nerve](../companions/solver/examples/homological/higher_interface.json) has `dimensions=[1,2,3]` and two `arrows` embedding initial coordinates. More generally, 2 to 10 dimensions at most 16 are supported. A split injection gives the restricted Quillen span with identity left leg. Composing adjacent arrows computes each face map. Identity arrows provide degeneracies. Coherent bases extend each preceding basis through its arrow, so every composite becomes a coordinate inclusion. Adding an initial zero gives a bounded $S_\bullet$ diagram. With cuts $0,1,2,3$, object $(i,j)$ is the coordinate interval $[d_i,d_j)$ and splitting it at an intermediate cut verifies the exact square. Vertex deletion and repetition obey the simplicial identities on the indexing ordinals.

The check $2\,\text{weight}-\text{motivic_degree}=\text{k_degree}$ relates the requested indices only. For weight two and motivic degree zero it returns `comparison_proved=false`. No edge in this diagram supplies an Adams action, rational comparison, delooping, stabilization theorem or computation of higher homotopy groups. General spans and general exact categories remain unsupported. A request asserting $K_4^{(2)}$ vanishing on this evidence cannot be discharged.

## Bounded Barratt–Eccles action

`operad.action / bounded_barratt_eccles` uses `bounded_action`. Supply a `complex` of dimension 1 through 4, its list of `filtration` levels, `arity`, `degree` and `operations`. Choose arity 2 through 4 and a degree from 0 through `5 - arity`. Use `Q`, or `F2` with binary tables and an integral differential whose square already vanishes over the integers. Characteristic two reduces the signed identities modulo two. No step divides by two.

| Maximum arity | Supported degrees | Tables at maximum degree | Cells including the identity |
|---|---|---:|---:|
| 2 | 0–3 | 4 | 9 |
| 3 | 0–2 | 34 | 193 |
| 4 | 0–1 | 32 | 617 |

The counts include all smaller arities and degrees within the same bounds. At arity $a$ and degree $d$, there are $(a!-1)^d$ representatives once the first permutation is fixed.

A normalized degree-$d$ operation is a tuple of $d+1$ permutations with no consecutive equal entries. The target degree is $-d$. A permutation lists the inputs in product order. Relabeling every permutation by the inverse of the first gives a representative starting with the identity. Supply one table for **every** such representative, ordered by increasing arity, increasing degree and then lexicographic tuple order. Each table lists output columns in lexicographic tensor input order. An explicit `[]` means the zero table. An omitted table fails verification.

The unary identity is fixed. At arity 3 and degree 2 the input supplies 34 tables. Including the identity and all translates, 193 cells are checked. The verifier restores the Koszul signs, checks alternating omission against the endomorphism differential and checks every binary insertion landing in range using signed shuffle paths and block substitution. The degree-one transposition tuple witnesses the difference between the two products. The interval test uses $\smile_1(e,e)=e$ over the rationals. A further test uses the augmentation over `F2`.

The truncation excludes arity zero, all larger arities, degrees above the cap and every composite outside either bound. The scope includes an operadic identity and no nullary algebra unit. It cannot certify unrestricted $E_\infty$ coherence. The optional `page` field over `Q` requests the induced binary operation on that page under the page bounds below. Filtration must be additive for every supplied operation. The result gives the page basis and binary table and checks the signed Leibniz rule in these coordinates.

## Spectral pages and comparisons

For `spectral.page / filtered_lifts` use scope `finite_complex` and give a `complex`, `filtration` and `page` from 0 to 64. Choose `"ring":"Q"` for up to 12 generators or `"ring":"F_p"` with a separate integer `"prime":2` (or any prime through 65521) for up to 36. For a prime field, use canonical signed integer strings for all differential and map entries. The solver reduces them before checking degrees, filtration, the square of the differential and map identities. All representatives, differentials and transition matrices use residues from 0 through $p-1$. The original question binds the prime and the supplied strings. See the [mod-2 comparison](COMPOSITION-PILOTS.md#contracts-and-boundaries).

Use filtration levels from −16 through 16. The decreasing filtration contains generator $i$ in $F^p$ exactly when its level is at least $p$. An increasing filtration can instead be given as `{"increasing":[0,-2]}`. The levels are negated on conversion. The total degree after conversion from chains is still $p+q$ in the output.

Set $Z_r^p=F^p C\cap d^{-1}(F^{p+r}C)$. The page has this numerator and denominator $F^{p+1}C$ for $r=0$, or $Z_{r-1}^{p+1}+dZ_{r-1}^{p-r+1}$ for $r>0$. The proof gives bidegrees, lifted representatives, denominators in ascending level order and the matrix of $d_r[x]=[dx]$. The verifier checks the bidegree $(r,1-r)$, square zero and both directions of $E_{r+1}\cong H(E_r,d_r)$. Optional `map` and `target` fields specify a filtered cochain map to a second object with `complex` and `filtration`. Its page maps must commute with $d_r$ and agree on the next page modulo page boundaries.

For `derived_couple` over `Q` supply `D` and `E` as lists of up to 16 bidegrees each, `page` from 1 through 64 and three maps $i:D\to D$, $j:D\to E$, $k:E\to D$ of bidegrees $(-1,1)$, $(r-1,1-r)$ and $(1,0)$. Check all three image-kernel equalities, compute $d=jk$, and derive the next couple on $\operatorname{im} i$ and $H(E,d)$. The new $j$ uses lifts through $i$. Check exactness again and reconstruct the next differential.

In the [delayed example](../companions/solver/examples/homological/filtered_lifts.json), $dx=y$ raises the filtration from zero to two. The first two differentials vanish, $d_2$ is an isomorphism and $E_3=0$. The [independent couple](../companions/solver/examples/homological/derived_couple.json) gives the same two page differentials. These inputs are complete finite presentations. An incomplete rectangle, a missing neighbour or a request for automatic compilation of an arbitrary filtered complex to an exact couple is unsupported.

## Convergence and theorem boundaries

`convergence.strong / bounded_filtration` accepts `complex` and `filtration` over `Q` or `F_p` with the same bounds as `filtered_lifts`. If the extreme levels are $l,h$, page $h-l+1$ excludes all later differentials. The proof compares these stable lifts with an independent cohomology basis and verifies the dimensions of each induced filtration via images of closed vectors in $F^p C$. Full rank of the comparison and containment in the prescribed filtration identify the associated graded. Exhaustiveness at $l$ and triviality above $h$ give separatedness and completeness. The [Lean transfer](../companions/solver/lean/FilteredTowers.lean) checks compatibility and existence and uniqueness of a lift to the inverse limit of quotients. The conclusion `strong=true` applies to the finite target over the specified field. No reconstruction of integral extensions is inferred.

The rational `boardman_half` and `boardman_whole` methods have scope `tower_diagnostic`. They take the same nonempty block and an integer `step` at most 4096 and strictly greater than the total degree spread plus one. The family is a direct sum of copies indexed by $\mathbb N$ or $\mathbb Z$, respectively. Both total degree and filtration of copy $i$ increase by $i\cdot\text{step}$. The half-plane block requires minimum filtration at least zero. These data describe the infinite family exactly.

The transfer `translatedStrong` proves uniqueness of a contributing block in each degree and applies `shiftedStrong` to its graded comparison and quotient maps. The direct result `translated_strong=true` uses these local filtrations. No finite sampling argument is used. The output also distinguishes two towers.

- For the cohomology tower, $A^s=H(F^s C)$, the transition to $A^{s-1}$ comes from inclusion. This is the unrolled decreasing convention with column $s=p$ and degree $p+q$. In each contributing degree the tower is constant at $H(C)$ at the lower end and zero at the upper end after the prescribed translation. Thus the colimit target has zero inverse and derived inverse limits on this tower. This is the colimit direction of conditional convergence.
- For the cycle tower at a fixed level $p$, project $Z_r^p$ to $E_1$. Its tail is exactly the image of closed vectors from $r=h-p+1$ onwards. The proof records each tail basis in $E_1$ and the identity tail transitions induced by inclusion. All other columns have zero $E_1$. An eventually split countable tower has surjective product difference by `eventualDifference`, giving $RE_\infty=0$ for this specific cycle tower.

### The whole-plane obstruction for translated blocks

The [whole-plane example](../companions/solver/examples/homological/boardman_whole.json) leaves $W$ open by default. Add `"compute_W": true` to that goal to check the separate tower in [Boardman, equation (8.7)](https://www.sas.rochester.edu/mth/sites/doug-ravenel/otherpapers/boardman-SS.pdf). In local block coordinates, put $t=s+r$ and

$$
T_{s,r} = \ker(A^s \to H(C)) \cap \operatorname{im}(A^t \to A^s),
\qquad W = \operatorname{colim}_s \lim\nolimits^1_r T_{s,r}.
$$

Rust subtracts the rank of the map $A^t\to H(C)$ from the rank of $A^t\to A^s$. Python independently computes the dimension of $(dC\cap F^t C)/(dF^s C\cap F^t C)$ by projecting boundaries onto rows below $t$. The two calculations agree because boundaries are cycles. The certificate records dimensions summed over one block, at every integer level $l<s\le h$, starting at $r=0$. At most 32 rows contain at most 528 dimensions in total. In the example the rows at $s=1,2$ begin with `[1, 1]` and `[1]`, respectively. All subsequent entries vanish.

For $s\le l$ the kernel is zero. For $s+r>h$ the source vanishes. Translation shifts both endpoints by the same amount, and in each total degree there is at most one block. The transition maps are inclusions with an eventually zero tail. Applying `eventualDifference` with zero sections on this tail gives zero derived limit for each $s$ in each degree. Their colimit vanishes, recorded as `W_zero=true`. The [CLI tests](../companions/solver/tests/test_homological.py) include a linear combination of boundaries, a filtration gap and a substitution of the cycle tower for the required tower.

`boardman_applied=false` records that neither general criterion has been applied. The Lean result concerns product differences. The finite computations and the translation argument above supply its hypotheses for these blocks. The [indexed engine](BOARDMAN.md) supplies separate implementations of 7.1 and 8.2 for its own presentations. Using them here would require identifying the translated family with an indexed model. General whole-plane obstruction calculations and Mittag–Leffler witnesses for arbitrary infinite systems remain unsupported. The Lean controls also exhibit a constant filtration failing separatedness, compatible prefixes without a common finitely supported lift, completeness of the product, and a nonzero product-difference obstruction for multiplication by two on the integers.

## Two cross-route tests

The CLI suite turns the parity shift and center into a short exact sequence, checks its connecting map and the identity cone, then compares the delayed differential and the stable target with the independently supplied couple. Omitting a filtration entry rejects replay.

The second journey uses the same split triple to check the dimension relation and generate $[\mathbb Q[\epsilon]/(\epsilon^2)]=2[\mathbb Q]$ in a named presentation. Its section and inclusion give the basis $1,\epsilon$. A bounded action on this algebra induces the expected page-one product for levels 0 and 1. Replay rejects an invalid filtration, a missing operation and an added unrestricted group claim.

## Finite flag and page ranks

Use `engine_status` with guide `solver:flag_joint` or `solver:filtered_page_ranks` to obtain complete example requests. Keep the requested objective independent of the receipt. Both methods accept reduced rational strings and ordered basis columns. Both support empty inputs.

| Goal | Method | Scope | Checked data |
|---|---|---|---|
| `flag.joint` | `flag_joint` | `finite_flags` | Two full bases in a common space of dimension at most 16. The joint multiset includes multiplicity. Relative position is the sorted list of right grades minus left grades. |
| `spectral.page_ranks` | `filtered_page_ranks` | `finite_page_ranks` | A filtered differential on at most 12 generators. Grades range from −16 through 16. Rows of the conclusion contain page, dimension and differential rank. |

Both use decreasing grades internally. The page proof gives normalized cochain degrees, filtration, image quadrants by source degree, every initial cell on each page and finite block dimensions. Cell fields are page, filtration, complementary degree, dimension and outgoing rank. For each match from level i to j the differential appears on page j−i. The following page loses one dimension at each endpoint. The zero differential is stable from page zero.

In the worked example the original columns have no displacement three. Subtracting the second source from the first cancels the low row and leaves a differential of rank one on page three. The ranks are 1, 0, 0, 1, 0. Request `filtered_lifts` for representatives and `bounded_filtration` for a filtered target. No convergence or comparison map is inferred from the rank schedule.

The Rust producer eliminates in grade order. Native replay and the Python reviewer rebuild intersections and ranks independently. The [research suite](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/kits/shtuka/KIT.md) checks cell dimensions against explicit quotient pages. Lean proves the finite pivot count, mixed differences, endpoint recurrence and first stable index. The abstract image theorem requires the two local dimension charts and checked projection ranks. Neither the JSON parser nor the Rust implementation is formalized by that theorem.
