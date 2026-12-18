# When do all stacks have signed count one?

At circumference seven, checking each pair of allowed edge patterns suffices. **At circumference eleven, even testing every pair at every height can miss a failure.** The three patterns 5, 199 and 341 pass all pair tests, yet the four successive patterns 199, 5, 341, 199 give signed count 23.

This kit extends the heptagon experiment to circumferences 5 and 11. It includes a direct proof at 7, a computer-assisted classification at all three widths and an upper bound at every odd width coprime to 3. Mathematical priority remains open.

## Define the problem

Each layer is a cycle on the residues modulo $n$. The ends of the stack are open. At every gap, choose a **seam** $S$ from a fixed alphabet of allowed subsets of $\mathbb Z/n$. Connect each vertex $i$ to $i+s$ in the next layer for every $s\in S$. The seam's decimal mask is $\sum_{s\in S}2^s$. For example, 11 encodes shifts 0, 1 and 3. The empty seam gives no edges. The full seam joins all pairs across the gap.

Write $Z$ for the number of even independent sets minus the number of odd independent sets, including the empty set. This is the independence polynomial at $-1$. Call an alphabet **valid** if $Z=1$ for every finite stack built from it, allowing repetition in any order. A word of $k$ seams makes $k+1$ layers. A cutoff is the smallest layer count through which testing every word suffices for every alphabet at that width.

## Replay and try a fresh alphabet

Use Python 3.12 and the standard library from the repository root. The default run is offline and read-only.

```sh
python3 -IB research/kits/graphs/replay.py
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 341
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 199 341
python3 -IB research/kits/graphs/replay.py --alphabet 11 77 365
```

The first query returns a verified positive answer with rank 6. The next gives $Z=23$. The last exhibits the ten-layer failure below. The first integer after the flag is the width and all subsequent integers are raw masks between 0 and $2^n-1$. The search returns a failing word in the supplied masks or a positive answer after rational closure and verification. An unsupported width, malformed mask or arithmetic failure terminates the run without an answer.

## Classification

For each width, an alphabet is valid exactly when its matrix classes belong together to one maximal family in [results.json](results.json). Each class is named by the smallest seam mask giving exactly the same transfer matrix. The count of minimal failures below is over classes. An obstruction is minimal if removing any class restores validity.

| Width | Independent subsets per layer | Rotation orbits | Matrix classes | Maximal families | Largest family in raw masks | Minimal failures of sizes 1, 2, 3 | Sharp cutoff in layers |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 11 | 3 | 8 | 1 | 17 | 3, 0, 0 | 2 |
| 7 | 29 | 5 | 18 | 3 | 44 | 7, 13, 0 | 4 |
| 11 | 199 | 19 | 179 | 29 | 211 | 110, 1669, 51 | 10 |

No minimal obstruction at these widths needs four or more distinct classes. The 51 triples at width 11 explain why pairwise tests fail. The following alphabets prove the cutoffs cannot decrease. Every shorter word in the indicated alphabet gives 1.

| Width | Allowed masks | Failing word | $Z$ |
|---:|---|---|---:|
| 5 | 3 | 3 | 6 |
| 7 | 1, 11 | 1, 11, 1 | 8 |
| 11 | 77, 365 | 365, 77, 77, 77, 77, 77, 77, 77, 365 | 12 |

For width 11 the checker evaluates all 511 shorter words in the two-mask alphabet without orbit compression. The upper bound follows from explicit words for **all** minimal obstructions and a proof that every remaining alphabet is valid.

## Transfer proof

Group a layer's independent subsets into rotation orbits. For orbit $A$ choose a representative $a$. Set $f_A=|A|(-1)^{|a|}$. The row $x$ of signed counts grouped by the final layer's orbit starts at $f$. Appending a seam acts on the right by

$$
M_S(A,B)=\sum_{b\in B}(-1)^{|b|}\mathbf 1_{(a+S)\cap b=\varnothing}.
$$

Here $a+S$ is the set of pairwise sums modulo $n$. Rotating $a$ or translating $S$ permutes the candidate $b$ within each orbit. Hence the matrix is well-defined, and $Z$ is the coordinate sum of $x$. Equal matrices can be interchanged in any word. At width 11 reflection can exchange distinct rotation orbits, so the search only merges seams after checking equality of matrices or using translation invariance.

### Direct certificate for width seven

In orbit order $0,1,5,9,21$ every orbit is reflection invariant. Classes here agree with the minimum masks under translations and reflections. There are 18 classes. The empty and full masks give one each, 14 nonconstant classes give seven each, and 11 and 23 have 14 masks each. The maximal families are

| Family | Classes | Raw masks | Reachable row dimension |
|---|---|---:|---:|
| A | 0, 5, 11, 21, 43, 127 | 37 | 2 |
| B | 0, 5, 21, 43, 47, 127 | 30 | 3 |
| C | 0, 1, 5, 9, 21, 27, 55, 127 | 44 | 3 |

Set $f=(1,-7,7,7,-7)$, $e=(1,0,0,0,0)$, $u=(1,0,0,7,-7)$ and $v=(1,-7,0,7,0)$. Substitution gives $eM_S=f$ throughout and the following images. A dash means the image is unused.

| Class | $fM_S$ | $uM_S$ for B | $vM_S$ for C |
|---|---|---|---|
| 0, 127 | $f$ | $f$ | $f$ |
| 5, 21 | $e$ | $f$ | $2e-f$ |
| 11 | $e$ | — | — |
| 43 | $e$ | $f$ | — |
| 47 | $u$ | $f$ | — |
| 1, 9 | $v$ | — | $e-f+v$ |
| 27, 55 | $e+f-v$ | — | $e+f-v$ |

For A use $f,e$, for B use $f,e,u$, for C use $f,e,v$. Each displayed image in the relevant columns is an affine combination of rows whose coordinate sums equal 1. This proves sufficiency. Each basis is independent and reachable within one step.

For necessity, classes $3,7,19$ already give $-13$ on two layers. Classes $15,63$ give 8, class 23 gives $-6$ and class 31 gives 15. Among survivors put $P=\{1,9,27,55\}$. Multiplication excludes these pairs.

| Word | Restrictions | $Z$ |
|---|---|---:|
| $(p,q,p)$ | $p\in P$, $q\in\{11,43\}$ | 8 |
| $(p,47)$ | $p\in\{1,9\}$ | 8 |
| $(p,47)$ | $p\in\{27,55\}$ | −6 |
| $(47,11,47)$ | | 8 |

If an allowed class is in $P$, all classes must lie in C. Otherwise 11 and 47 cannot both occur, leaving A or B. For sharpness the four two-seam words from $\{1,11\}$ all give 1 by substitution, while $(1,11,1)$ fails.

## Computer-assisted proof and controls

The experiment supplies the model, search space, transfer formula and witness checks. The [discovery companion](../../../companions/discovery/discover.py) constructs exact invariant row spaces. Its [separate verifier](../../../companions/discovery/verify.py) checks origins, independence and intertwining. The predicate on coordinate sums is checked separately.

1. [census.py](census.py) builds every transfer class and tests each singleton, then each surviving pair by fraction-free row elimination. It generates all maximal cliques of the compatible-pair graph and checks all triples they contain. At width 11 the 41 maximal pair cliques are only intermediate candidates.
2. A failed triple forces omission of at least one of its members. Splitting candidate cliques recursively on these omissions and discarding contained sets yields the proposed maximal alphabets.
3. [replay.py](replay.py) proves each candidate valid by closing the initial row under its matrices. The interface accepts at most six operators per call. Each batch starts with the entire previous basis, so spaces can only grow. After a pass without a dimension increase, one common space is invariant under every matrix. The program checks that each matrix preserves the coordinate sum on every basis vector. This gives the claim at all heights by induction.
4. For independent coverage, a second recursion branches on including or excluding a single surviving class. Inclusion discards forbidden partners and cannot complete a forbidden triple. A branch is covered when its chosen and remaining classes all lie in a proven family. Every surviving alphabet must reach such a branch. This rules out a missing higher obstruction without assuming pair or triple sufficiency.
5. The run checks 130 quotient certificates and rejects 33 altered ones. A second dynamic program uses the actual subsets and backward edge constraints to re-evaluate all 1,853 failing words. Vertex deletion also rechecks the 23 witnesses at widths 5 and 7. Every single deletion from each failed alphabet must be covered by a proven family. All checks use exact integers or rationals.

To inspect the candidate lists and the full negative record, run the following. These commands emit JSON to standard output. The default replay compares the regenerated summary against the stored file.

```sh
python3 -IB research/kits/graphs/replay.py --emit summary
python3 -IB research/kits/graphs/replay.py --emit failures
```

For each width the failure list contains triples of sorted class masks, witness word and signed count. The digest covers that width's compact JSON list in order. The summary records each maximal family's reachability rank, representative masks and count of raw choices.

## A general bound from reflection

For odd $n=2k+1\ge5$ coprime to 3, let $D$ be the number of rotation orbits of independent subsets of the cycle. Use $F_0=0$, $F_1=1$ and the ordinary Fibonacci recurrence. For **any** alphabet it suffices to check up to

$$
1+\min\{D,\ D-F_{k-1}+2\}
$$

layers. This bound gives 39 layers at width 13 where $D=41$. The sharp cutoff there remains open in this kit.

**Proof.** The one-layer sum is 1. Indeed the matrix with rows $(1,-1)$ and $(1,0)$ records consecutive empty or occupied vertices, signing each newly occupied vertex. Its $n$th power has trace $2\cos(n\pi/3)=1$ by its eigenvalues. Let $W=\operatorname{diag}(f)$ and let $J$ permute the orbits by reflection. Counting compatible pairs after exchanging layers gives $WM_S=M_{-S}^{\mathsf T}W$, and reflecting both layers gives $M_{-S}=JM_SJ$. Since $J$ commutes with $W$, every $M_S$ is self-adjoint for the symmetric form

$$
B(x,y)=xW^{-1}Jy^{\mathsf T}.
$$

For a word $u$ put $x_u=fM_u$, using the identity for the empty word. Then $B(x_u,f)=Z(u)$ and $B(x_u,x_v)=Z(u\,\mathrm{reverse}(v))$.

The form has signature difference $F_{k-1}$. A pair of exchanged orbits contributes one positive and one negative eigenvalue. A fixed orbit contributes its sign. This signed count of fixed orbits equals the average over the $n$ reflections of their signed counts of fixed subsets. In fact each reflection-stable orbit of size $b$ has $b$ subsets each fixed by $n/b$ reflections, while a nonstable orbit has none. All reflections are conjugate for odd $n$. Fix a reflection through one vertex. Its opposite edge cannot be occupied. The remaining choices lie on a path with the fixed vertex of weight $-1$ and $k-1$ mirrored pairs of weight $+1$. Excluding or including that vertex gives $F_{k+1}-F_k=F_{k-1}$, using the elementary path count. The negative index is therefore $q=(D-F_{k-1})/2$.

Let $H_j$ be the affine hull of the rows reached in at most $j$ seams. Once $H_j=H_{j-1}$ the hull is invariant under every generator. Its initial dimension is zero. If all words through $D$ seams give 1, every such row lies in a fixed hyperplane, forcing stabilization by step $D$.

Alternatively, if every word through $2q+2$ seams gives 1, then $B(x_u-f,x_v-f)=0$ whenever both words have at most $q+1$ seams. The direction space of $H_{q+1}$ is totally isotropic. Its dimension is at most $q$ because projection to the negative coordinates in a diagonal basis is injective there. Stabilization must again have occurred. Taking the smaller bound and adding the initial layer proves the claim.

## Scope and related work

This is an exploratory follow-up. It uses [linear closure](../../accumulation/rep/README.md) on newly supplied layer models. The repeated matching is a known special case of [Jonsson's odd-cylinder result](https://www.combinatorics.org/ojs/index.php/eljc/article/view/v16i2r5). See also [Adamaszek's cylinder analysis](https://arxiv.org/abs/1202.1655). The specific questions here concern freely varying circulant seams, minimal incompatible sets and sharp finite cutoffs. The proofs concern signed counts on open stacks. They give no homotopy classification. No Lean check or publication priority is claimed.
