# Which time multipliers preserve entire Rule 90 rows?

[Joint intersections and spectra](README.md) · [Discovery panel](panel.py) · [Minimal laws](laws.jsonl)

This elementary proof followed the first exploratory panel. Priority remains open.

Start with one live cell at 0 on the infinite line. Each subsequent bit is the XOR of its two neighbors. Let $A(n)$ be the set of occupied sites at time $n$, and put

$$
R_m(n)=\frac{|A(n)\cap A(mn)|}{|A(n)|}.
$$

## Theorem

For positive integers $m,n$ the following classification holds.

- For even $m$, $R_m(n)=0$.
- For $m=2^r-1$ with $r\ge1$, $R_m(n)=1$ precisely when consecutive set bits of $n$ have positions differing by at least $r$. Otherwise it is 0.
- For every other odd $m$, put $d=\lfloor\log_2 m\rfloor+1$ and $h=\operatorname{popcount}(2^d-m)-1$. Then $h\ge1$, and **every** $2^{-kh}$ with $k\ge1$ occurs as $R_m(n)$ for a constructive choice of $n$. In particular nonzero overlap can be arbitrarily small.

Thus the odd multipliers with all-or-nothing overlap for every row are exactly the Mersenne numbers, including 1. Primality is irrelevant. At $n=0$ all multipliers give overlap 1.

## Proof

Write $i\preceq n$ when each set bit of $i$ is a set bit of $n$. In characteristic two, the polynomial $(x^{-1}+x)^n$ factors into one factor $(x^{-2^j}+x^{2^j})$ for each set bit $j$ of $n$. Each choice of signs produces a different exponent $2i-n$. Hence

$$
A(n)=\{2i-n:i\preceq n\},\qquad |A(n)|=2^{\operatorname{popcount}(n)}.
$$

Every such site has exactly the same 2-adic valuation as $n$ because its least signed power of two has a unique exponent. This proves the even case.

**Mersenne multipliers.** Put $m=2^r-1$. If the set bits are sufficiently separated, multiplying by $m$ replaces each $2^j$ by a disjoint block of $r$ consecutive ones starting at $j$. Within the block, the top power minus all lower powers is $2^j$. Reversing the signs gives $-2^j$. We can therefore realize every site in the earlier row.

Suppose a gap is too small. Choose the highest position $p$ of a set bit whose next lower set bit is less than $r$ places away. Put $B=2^{p+r}$ and $L=n\bmod 2^p$. There are no set bits at $p+1,\ldots,p+r-1$ by maximality. Thus $n\bmod B=2^p+L$ and $2^r L\ge2^{p+1}>2^p+L$.

A common site would give carry-free decompositions $n=a+b$ and $mn=U+V$ with $a-b=U-V$. Solving gives $U=2^{r-1}n-b$ and $V=2^{r-1}n-a$. Denote least nonnegative residues modulo $B$ by bars. Since $\overline{2^{r-1}n}=B/2+2^{r-1}L$ and $\bar a+\bar b=2^p+L$, we get

$$
\bar U+\bar V\ \ge\ B+2^rL-(2^p+L)>B.
$$

A carry-free sum requires $\bar U+\bar V<B$. This contradiction proves disjointness.

**Converse.** Let $m$ be odd and non-Mersenne. Put $N=mn$ and $c=(m-1)n/2$. The site $2i-n$ occurs in both rows exactly when $i\preceq n$ and $i+c\preceq N$.

We build an $N$ whose binary expansion is all ones except $h$ zero bits, and whose quotient $n=N/m$ has a one at every such position. Every choice of the free bits of $i\preceq n$ outside those positions then admits exactly one assignment at them. Proceed from low to high. The incoming carry is already known, and exactly one choice of $i_j$ makes bit $j$ of $i+c$ zero. There is no overflow since $0\le i+c\le N$. This proves the fraction $2^{-h}$.

Here is the construction. Start with $P=2^d-1$. Its quotient by $m$ is 1 and its remainder $s=2^d-1-m$ is positive and even. Let $T$ be the multiplicative order of 2 modulo $m$, which exists by oddness. While the remainder $s$ is positive, write $s=2^v u$ with $u$ odd, set $\ell=T-v$ and replace

$$
P\longleftarrow 2^\ell P-1.
$$

The gap $\ell$ is positive since $2^v\le s<m<2^T$. The new remainder is $u-1$, even and strictly smaller. The new quotient is odd, since its product with $m$ equals the old $P$ times $2^\ell$ minus the odd integer $u$. Each step removes one set bit from the remainder, so the number of steps is $\operatorname{popcount}(s)=h$. Stop at remainder zero and take $N=P$.

To check the binary claim, write the successive prefixes as $P_0,\ldots,P_h$. Put $j_t$ equal to the sum of the gaps after $P_t$, so $j_0>\cdots>j_{h-1}>j_h=0$. Expanding the construction gives

$$
N=2^{d+j_0}-1-\sum_{t=0}^{h-1}2^{j_t}.
$$

For $t<h$, $N=2^{j_t}P_t-E_t$ where $E_t=\sum_{a=t+1}^h 2^{j_a}$ satisfies $0<E_t<2^{j_t}$. The remainder of $P_t$ is positive, hence $\lfloor n/2^{j_t}\rfloor=\lfloor P_t/m\rfloor$. This quotient is odd. All zero positions of $N$ therefore correspond to set bits of $n$, as required.

Finally choose $w$ with $2^w>N$ and set $n_k=n\sum_{a=0}^{k-1}2^{aw}$. The products $mn_k$ and offsets $(m-1)n_k/2$ consist of disjoint copies of $N$ and $c$. The submask test factors over the copies because $i+c\le N$ in each block. Fractions multiply, giving $2^{-kh}$. This completes the proof.

**Example.** For $m=5$ the construction starts at 7 and uses gap 3. It gives $N=55=(110111)_2$ and $n=11=(1011)_2$. The site sets meet at $\{-11,-9,9,11\}$, four of the original eight. Two copies give $n=715$ and intersection size 16 out of 64.

## Both extremes exist

For any odd $m>1$ there is a row of full overlap. Take $n=(2^T-1)/m$ with $T$ as above. Every integer between 0 and $mn$ is a submask of $mn$. There is also a row of zero overlap. Take $n=2^d-1$. Then $2^{2d-1}\le mn<2^{2d}$ because $m\ge 2^{d-1}+1$. Every signed sum representing an element of $A(mn)$ has absolute value at least $2^{2d}-mn=(2^d-m)2^d+m>n$ by dominance of the highest set bit. Finally $h$ above is exactly the number of zeros in the standard binary representation of $m$, since $s=2^d-1-m$ is its bitwise complement in $d$ digits and $s$ is even.

## Minimal recurrence as a corollary

For $m=2^r-1$, let $S_k=\sum_{0\le n<2^k}|A(n)\cap A(mn)|$. Admissible binary strings have weight 2 per one. Splitting on the high bit yields

$$
S_k=1+2k\quad (0\le k<r),\qquad S_k=S_{k-1}+2S_{k-r}\quad(k\ge r).
$$

The generating function is $(1+2z+\cdots+2z^{r-1})/(1-z-2z^r)$, with numerator 1 for $r=1$. Multiplying its numerator by $1-z$ and subtracting the denominator yields $2z$. The denominator has constant term 1, so there is no cancellation over the rationals. The recurrence has minimal order $r$.

## How the computation led here

This was an exploratory search. We chose two additive one-dimensional automata, ran them at different speeds, and measured the number of sites occupied in both. Each four-tuple in the data gives two bit masks $p,q$ and two clock rates $i,j$. A set bit at position $a$ means translate by $a$ minus the radius, then XOR. Mask 5 gives Rule 90 and 7 gives Rule 150. The panel crosses eight mask pairs and eleven speed pairs. Symmetry and identical effective rules yield repeated sequences.

The supplied harness builds polynomials $P,Q$ for the two clocks by taking those powers in characteristic two and translating to a common center. A state $(u,v)$ counts the size of the support intersection of $uP^n$ and $vQ^n$. For input $2n+b$, use $P^{2n}=P(x^2)^n$, and the analogous formula for $Q$. Separate even and odd exponents of $uP^b,vQ^b$. Each pair of sections gives a child state, dropping empty products and removing a common monomial factor. Hence state vectors obey $F(2n+b)=M_b F(n)$. Summing gives $S_k=e_0^\top(M_0+M_1)^k F(0)$. The search starts with $(1,1)$, and $F(0)$ counts the intersections of the two state masks.

- For 38 models up to dimension 24 the unmodified discovery companion closes the output row under the summed matrix. A second closure for the transposed reduced action and the initial state finds the scalar recurrence. The repository verifier checks both quotients and rejects 76 altered certificates.
- The first pass left 42 models over the verifier's dimension limit and eight beyond a preliminary 80-state exploration limit. The second pass expanded the exploration limit to 512. For these 50 larger models the companion's exact rational Span finds a dependence between successive length-$N$ Hankel rows, where $N$ is the state count. A separate integer check verifies $N$ consecutive zero residuals. The Cayley–Hamilton theorem propagates them to every index since the residual is a scalar output of the same matrix. These cases use a separate checker outside the bounded quotient interface.
- The panel gives 88 verified recurrences, 64 distinct initial-value and minimal-law pairs, orders 1 through 64. Direct XOR simulations through time index 4,095 agree at all 1,144 dyadic totals. Models determine the sequences, so these checks test implementations. They do not constitute a blinded forecasting study.
- The two short laws at multipliers 3 and 7 motivated inspection of individual rows. The separation criterion and converse above came from subsequent mathematical reasoning. Follow-ups at multipliers 15, 31, 63 and 127 gave respective orders 4, 5, 6, 7. A separate digit counter checked all 247 non-Mersenne odd multipliers through 511 for one, two and three copies.
- The standalone audit reconstructs state transitions with sets of exponents, checks 6,813 integer residuals over 92 laws, and rejects 1,320 single-coefficient changes. It certifies minimal order $r$ by a nonzero leading $r$-by-$r$ Hankel determinant modulo a prime. A shorter recurrence would make this matrix singular.

The [compact data](laws.jsonl) store mask and speed inputs, the number of states, initial values and the law in oldest-first order for each of the 92 models. Each row specifies $S_{t+r}=\sum_{j=0}^{r-1} c_j S_{t+j}$. The current [replay](replay.py) rebuilds the state graphs using sets of exponents, checks every law and repeats both quotients on the small systems. Pass <code>--discover</code> to repeat the larger Hankel searches and the direct simulations. The early 80-state cutoff above describes the first trial only. The current generator stops on exceeding 512 states.

## Prior work

The Rule 90 polynomial and signed powers description are standard. See [Wolfram's note on Pascal's triangle and Rule 90](https://www.wolframscience.com/nks/notes-2-1--pascals-triangle-and-rule-90/). See also [Ekhad, Sloane and Zeilberger](https://sites.math.rutgers.edu/~zeilberg/mamarim/mamarimPDF/CAcount.pdf) for recurrences counting occupied cells via polynomial sections. The weighted gap recurrence is elementary once the overlap criterion is known. The candidate contribution is the integer-multiplier classification and the constructive partial-overlap theorem. A targeted search for row intersections, dilations, Rule 90 correlations and odd-binomial identities found related methods. It does not settle historical priority.
