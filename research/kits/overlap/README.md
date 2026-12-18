# Which Rule 90 rows have a common live site?

Start with a single live cell at 0 on the infinite line. Each cell at the next time is the XOR of its two neighbors. Write $A(n)$ for the occupied sites at time $n$. All times in this kit are nonnegative integers. There is no wraparound.

**A finite nonempty family of rows has a common live site if and only if every pair has one.** When compatible, its intersection size is exactly two raised to the number of ones in the bitwise AND of all the times. For example, each pair among 15, 23 and 27 shares eight sites. All three share exactly four, at $-11,-9,9,11$.

[Offline explorer](explorer.html) · [First experiment and multiplier classification](multipliers.md) · [Weighted Stern identities](stern.md) · [Implementation](geometry.py) · [Replay](replay.py)

## Run the experiment

Open the downloaded HTML file locally to compare direct XOR evolution and the digit test. To reproduce the calculations, run from the repository root with Python 3.12. These commands use only the standard library.

~~~sh
python3 -IB research/kits/overlap/replay.py --rows 15 23 27
python3 -IB research/kits/overlap/replay.py --multiplier 21
python3 -IB research/kits/overlap/replay.py
python3 -IB research/kits/overlap/replay.py --discover
~~~

The second command prints modulus 2 and minimal losses 0 and 3. Positive fractions for multiplier 21 have exponents $0,2,3,4,\ldots$. Exactly one half is impossible. The query accepts odd non-Mersenne multipliers between 3 and 4095. The proofs have no such size limit. Queries list at most 256 sites.

The default replay checks 71,566 intersections by direct evolution, 247 multiplier spectra, 741 prefix constructions, 510 extreme examples, 84 weighted series and 672 Hankel determinants. It verifies all 92 scalar recurrences, including 64 distinct sequences in the original 88-case panel. The last command also runs the larger searches and 1,144 direct dyadic totals. Models are supplied throughout. This is post-selection analysis.

## Signed digits become subcubes

For an integer $x$, use sign-extended binary digits and put

$$
G(x)=x\mathbin{\mathrm{xor}}(2x).
$$

This left-shift variant of the Gray transform is a bijection from the integers to the nonnegative integers. Adjacent equal sign bits cancel, so the result has finite support. Its low bit is $x_0$ and each subsequent bit is $x_j\mathbin{\mathrm{xor}}x_{j-1}$. Conversely, cumulative XOR recovers $x_j$ and is eventually constant, giving a unique signed integer.

**Row theorem.** Write $u\preceq v$ if every one of $u$ is a one of $v$. Then

$$
x\in A(n)\quad\Longleftrightarrow\quad G(x)\mathbin{\mathrm{xor}} n\preceq 2n .
$$

Indeed $x$ is a signed sum of the powers indexed by the ones in $n$, by the [row polynomial](multipliers.md#proof). Its parity is $n_0$. Whenever $n_j=0$, the partial sum below position $j$ has absolute value less than $2^j$. Its digits at $j$ and $j+1$ are equal, both sign bits. Adding the higher powers preserves digit $j$ and toggles digit $j+1$ precisely when $n_{j+1}=1$, regardless of sign. Thus $G(x)_{j+1}=n_{j+1}$ at every constrained position. There are exactly $2^{w(n)}$ possible codes, where $w$ counts set bits. The row contains that many sites and $G$ is injective, proving equality.

Every row now fixes some coordinates of a binary string and leaves others free. The only possible inconsistency is two rows fixing the same bit differently. For times $a,b$ this gives the exact compatibility condition

$$
(a\mathbin{\mathrm{xor}}b)\preceq 2(a\mathbin{\mathrm{or}}b).
$$

If all pairs agree, all remaining bits are free precisely on twice the bitwise AND of the times. Counting these assignments proves the joint statement. In particular every positive two-row overlap as a fraction of the earlier row is a reciprocal power of two. This deduction uses the common seed and common spatial origin.

## Which fractions occur for one multiplier?

For $m>0,n>0$, set $R_m(n)=|A(n)\cap A(mn)|/|A(n)|$. The [original theorem](multipliers.md) classifies all-or-nothing behavior, gives the gap rule for $m=2^r-1$ and constructs a positive loss $h$ for every other odd $m$. Here $h$ is the number of zeros in the standard binary expansion of $m$.

For odd $m$, the loss when the rows intersect is $w(n)-w(n\mathbin{\mathrm{and}}mn)$. A finite graph computes its exact range. Read the bits $b$ of $n$ from low to high, starting at carry $c=0$. The output bit $y$ and next carry $c'$ satisfy $c+mb=2c'+y$. All carries lie in $0,\ldots,m-1$.

- At the first position parity already agrees. Whenever $b=y=0$, compatibility requires equality of the two next digits, equivalently an even next carry. Suppress exactly the transition $b=0$ at $c\equiv2\pmod4$.
- Charge one if $b=1$ and $y=0$, zero otherwise. The total is the loss. Append enough zero input digits to flush the carry. The closed walks from zero to zero give precisely the attainable losses. For loss zero one may replace the empty walk by a [positive full-overlap time](multipliers.md#both-extremes-exist).

### Every non-Mersenne odd multiplier misses only finitely many dyadic powers

Write $E_m$ for the attainable exponents of positive overlap fractions. Equivalently these are the total losses of walks from carry zero back to carry zero. Concatenation makes $E_m$ additive. For odd $m$ other than a Mersenne number, every sufficiently large integer belongs to $E_m$.

**Proof.** Write $m=2^k q-1$ with $q\ge3$ odd, $k\ge1$. Let $w$ denote binary popcount. Relabel carry $c$ as $z=c+1$, using representatives $1,\ldots,m$ modulo $m$. The edge producing output bit 1 always exists and costs zero. It sends $z$ to $z/2$ modulo $m$, so the inverse permutation $z\mapsto2z\bmod m$ is also achievable for free by repeated forward steps. From any even $z<m$, choosing input bit 1 gives output bit 0 and costs one. Follow it by free doubling to reach $z+1$.

Consequently binary append operations reach every $z$ from 1 at cost $w(z)-1$. Call a vertex good if it has a path back to 1. Goodness is closed under modular doubling, modular halving and taking nonempty binary prefixes, by reversing those append paths. Two good vertices in the same doubling orbit give two closed walks whose costs differ by the difference of their popcounts, using the same return path after a free orbit adjustment. The gcd $g$ of positive closed costs therefore divides every such difference. In particular $q$ and 1 belong to the same orbit, so $g$ divides $w(q)-1$.

- If $q\equiv3\pmod4$, then $q-1$ is good since it is even and can increment to $q$. Free doubling takes it to $(q-1)2^k$ and then $(q-2)2^k+1$ modulo $m$. The last two popcounts differ by one, since $q-1$ ends in 10 and $q-2$ ends in 01.
- If $q\equiv1\pmod4$, every good $s<q$ implies that $2s\bmod q$ is good. Indeed, double $k+1$ times modulo $m$, obtaining $2^k(2s)$ when $2s<q$ and $2^k(2s-q)+1$ otherwise, and drop the final $k$ binary digits. Starting from 1, the permutation of doubling modulo $q$ gives its predecessor $(q+1)/2$ as a good vertex. For that vertex the same construction *before* dropping the digits gives $2^k+1$. Its modular half is $(q+1)2^{k-1}$. These two popcounts are 2 and $w(q)$ respectively, since $q$ ends in 01. Hence $g$ divides both $w(q)-2$ and $w(q)-1$.

Thus $g=1$. The attainable residues modulo the known positive loss $h$ form an additive submonoid of a finite cyclic group and hence a subgroup. The gcd proves this subgroup is the entire group. If $D_a$ is the least loss in residue $a$, every $D_a$ is finite and
$$
 E_m=\bigcup_{a=0}^{h-1}(D_a+h\mathbb N_0),\qquad
 \text{conductor}(E_m)=1+\max_a D_a-h .
$$
Here the conductor is the first integer from which all larger exponents occur. The residue graph has $mh$ vertices and binary edge costs, so shortest simple paths give $D_a\le mh-1$. In particular the conductor is at most $(m-1)h$.

[The implementation](geometry.py) uses a zero-one shortest path search on pairs of carry and loss residue. A returned time is a witness for the minimum loss in its class. It need not be the earliest such time.

| Multiplier | Number of zero bits | Least losses by residue | Unattainable positive exponents |
| ---: | ---: | --- | --- |
| 5 | 1 | 0 | None |
| 21 | 2 | 0, 3 | 1 |
| 85 | 3 | 0, 4, 5 | 1, 2 |

For 21, zero-cost paths from carry 0 reach precisely $F=\{0,1,3,7,10,15\}$. Zero-cost paths to 0 can start only in $F\cup\{20\}$. The one-cost edges leaving $F$ land in $\{11,12,14,18\}$, so loss 1 is impossible. Times 47 and 187 realize losses 2 and 3.

### A family with arbitrarily many missing initial powers

Take $r,L\ge2$ and let $m=1+2^r+\cdots+2^{r(L-1)}$. Then

$$
E_m=\{0\}\cup\{L-1,L,L+1,\ldots\}.
$$

Thus among reciprocal powers of two the first $L-2$ strictly below one are impossible, and every smaller one occurs. For example $21=1+4+16$ misses only one half. The same holds for $73=1+8+64$.

**Proof.** In the $z=c+1$ coordinates above, all transitions reduce to free modular rotations and increments. An output of 1 gives modular halving. An output of 0 followed by free doubling gives $z\mapsto z+1$ modulo $m$. That increment costs one for even $z$, costs zero for $z\equiv1\pmod4$ and is forbidden for $z\equiv3\pmod4$. The extra doubling can be undone for free.

Put $D=rL$, $A=2^r-1$. Represent $Az$ by $D$ bits, so $Am=2^D-1$. Modular doubling rotates this word, including the all-ones word for $z=m$. The weight $W=w(Az)$ starts at $r$. A paid increment adds $A$ and increases $W$ by at most $r$. A free increment without wrap cannot increase $W$ since the word ends in 11 and adding $A$ subtracts 1 from an odd number and adds $2^r$. Wrap from $m$ to 1 decreases $W$.

Consider a positive-cost walk returning to the starting rotation orbit. The orbit consists of words with $r$ cyclically consecutive ones. Take the first increment landing in the orbit at or after the first paid increment. Such an increment exists since rotations preserve orbit membership.

- Ordinary targets $A\cdot2^i$, $2\le i\le D-r$, have forbidden predecessors $z=2^i-1$. The target $2A$ comes freely from 1, which would already be in the orbit. Returning to $A$ via wrap requires $W=D$ before the increment and therefore at least $L-1$ paid steps.
- The other targets straddle the word boundary. With $1\le j<r$ ones at the high end, the target is $2^D-2^{D-j}+2^{r-j}-1$. Before adding $A$ the word therefore equals

$$
(2^D-2^{D-j+1})+(2^{D-j}-2^r)+2^{r-j}.
$$

The three parts have disjoint weights $j-1,D-j-r,1$. This even word has weight $D-r$, requiring at least $L-2$ paid steps from the start. The increment itself costs one. This proves the lower bound in all cases.

**Attainment.** Grow the block of ones by $r$ at a time. At each stage choose a boundary of $r$ zeros followed by $r$ ones. The selected $2r$ bits have value $A$. Rotate the chosen low position to the low end of the word for each addition, then undo the rotation. All additions below stay inside this block.

1. For a cost of one, add $A$ at position $r$, filling the upper half.
2. For a cost of two, shift the $r$ ones left one place at a time, $r-1$ times. Each shift adds $A$ at the lowest one of the run, freely since the rotated word ends in 11. The block is now $2^{r-1}A$. Add $A$ at the low end for cost one. The new value $(2^{r-1}+1)A$ has a zero in position $r-1$ because the two ones there add to a carry with no incoming carry. Add $A$ at that position for cost one, obtaining $(2^r+1)A=2^{2r}-1$.

After $L-1$ independently chosen stages all bits are one, and $z=m\equiv1\pmod4$ wraps freely to 1. All costs from $L-1$ through $2(L-1)$ occur. Concatenation gives the entire tail.

## An open question

For **every** odd non-Mersenne multiplier, let $a$ be its smallest positive loss. Is every integer at least $a$ attainable? Cofiniteness alone allows gaps above $a$. The [bounded search](sweep.cpp) finds **no interior gaps for all 19,985 odd non-Mersenne multipliers below 40,000**. The largest $a$ in this range is 7, first attained at 21,845. This observation leaves the general question open.

The search propagates sets of reachable losses at each carry, retaining only $0$ through $2h-1$. Costs are nonnegative, so discarding larger losses cannot change these sets. We know $a\le h$ and can add $h$ to any attained loss. Hence finding $a,\ldots,a+h-1$ suffices for each tested multiplier. When 1 occurs, closure under addition suffices immediately. Run from the repository root with a C++20 compiler.

```sh
tmp=$(mktemp -d)
c++ -std=c++20 -O3 research/kits/overlap/sweep.cpp -o "$tmp/sweep"
"$tmp/sweep"
```

## Attribution and limits

The signed-power formula is classical, and consistency of coordinate subcubes is elementary. The research questions are the specific encoding of centered rows, the multiplier classification, the attainable-loss calculation and the [weighted Stern connection](stern.md). The engine supplied exact recurrence and closure calculations. The models, combinatorial deductions and general proofs were developed during the study. A bounded search cannot establish historical priority. These written arguments have not been formalized in Lean.
