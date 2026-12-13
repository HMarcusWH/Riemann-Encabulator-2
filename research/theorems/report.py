"""Report builder for the experimental release. Run at bundle root."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from pathlib import Path
import math,statistics as st,json
import csv
for name,src in [('R','inter/Inter_400Regular.ttf'),('B','inter/Inter_700Bold.ttf'),('M','dm-mono/DMMono_400Regular.ttf')]:
    fm.registerFont(TTFont(name,'/usr/share/fonts/truetype/artifacts/'+src))
W,H=A4; L=39;R=W-L;D=R-L
navy='#122B42';ink='#20374A';muted='#486374';teal='#007362';tint='#E6F4EF';rust='#A3431A';pale='#F0F4F6';line='#CEDADE';white='#FFFFFF'
out=Path('Encabulator-Theorems.pdf');out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=A4,invariant=1)
c.setTitle('Riemann Encabulator | Autonomous conjecture generation and theorem discovery')
c.setAuthor('ChatGPT')
c.setSubject('Blinded discovery, universal certificates, complexity and limits.')
c.setCreator('ChatGPT')
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def rule(y,start=L,end=R,color=line,thick=.6):
    c.setStrokeColor(HexColor(color));c.setLineWidth(thick);c.line(start,H-y,end,H-y)
def s(x,y,t,size=10,font='R',color=ink,align='l'):
    c.setFillColor(HexColor(color));c.setFont(font,size);w=fm.stringWidth(t,font,size)
    x=x if align=='l' else x-w if align=='r' else x-w/2
    if x<8 or x+w>W-8:print('MARGIN',x,y,t)
    c.drawString(x,H-y,t)
def para(y,t,w=D,x=L,size=10.35,lead=15,font='R',color=ink):
    words=t.split();buf=''
    for q in words:
        row=(buf+' '+q).strip()
        if fm.stringWidth(row,font,size)>w:
            s(x,y,buf,size,font,color);y+=lead;buf=q
        else:buf=row
    if buf:s(x,y,buf,size,font,color)
    return y+lead
def header(num,cat,title):
    global page
    page=num
    rect(0,0,W,6,teal)
    s(L,34,'RIEMANN ENCABULATOR',9.1,'B',teal)
    s(R,34,f'{num:02d}   /   {cat.upper()}',8.6,'M',muted,'r');rule(47)
    s(L,86,title,24,'B',navy)
    rule(H-41)
    s(L,H-23,'THEOREM LAB     /     13 DEC 2026     /     BUILT ON PR 22',8,'M',muted)
    s(R,H-23,f'{num}    /    12',8.2,'M',muted,'r')
def sub(y,t):
    s(L,y,t,13.5,'B',navy)
def label(y,t):
    s(L,y,t.upper(),8.4,'M',teal)
def note(y,t):
    return para(y,t,size=9,lead=12.7,color=muted)
def box(y,heading,body,hh=77):
    rect(L,y,D,hh,tint);rect(L,y,3,hh,teal)
    s(L+13,y+19,heading,11.25,'B',teal)
    bottom=para(y+36,body,D-25,L+13,9.8,13.4,color=navy)
    if bottom>y+hh+1:print('BOX',page,bottom-y,hh)
def table(y,heads,rows,widths,row=24,size=9,highlight=None):
    assert abs(sum(widths)-D)<1
    for i,vv in enumerate([heads]+rows):
        yp=y+i*row
        col=navy if i==0 else tint if i==highlight else pale if i%2 else '#FFFFFF'
        rect(L,yp,D,row,col);cur=L
        for j,(t,w) in enumerate(zip(vv,widths)):
            f=(('B' if j==0 else 'M') if i else 'B')
            color=white if not i else teal if i==highlight else ink
            fs=size if i else min(size,8.4)
            if fm.stringWidth(str(t),f,fs)>w-11:print('cell',page,t,fm.stringWidth(str(t),f,fs),w)
            s(cur+(7 if j==0 else w-7),yp+row*.5+fs*.34,str(t),fs,f,color,'l' if j==0 else 'r')
            cur+=w
    rule(y+row*(1+len(rows)))
def end():c.showPage()
def link(y,t,url):
    s(L,y,t,9.2,'R',teal)
    c.linkURL(url,(L,H-y-2,min(R,L+fm.stringWidth(t,'R',9.2)),H-y+10),relative=0,thickness=0)
def tagrow(y,items):
    rect(L,y,D,66,navy)
    for i,(v,k) in enumerate(items):
        x=L+14+i*D/len(items)
        s(x,y+29,v,17,'B',white);s(x,y+49,k,8.9,'R','#C9E7E0')
def p(y,t):return para(y,t,size=10.05,lead=14.4)
def rows(name):
    with open(name) as f:return list(csv.DictReader(f))
def j(name):return json.load(open(name))
def text(y,t):
    bot=para(y,t,size=9.9,lead=14)
    print(page,y,round(bot-14))
def eq(y,t):
    s(L+9,y,t,10.2,'R' if 'δ' in t else 'M',teal)
def caption(y,t):s(L,y,t,8.6,'R',muted)
def q(n):return f'{n:,}'
def fmt(x):
    z=float(x)
    if z>=1e6:return f'{z/1e6:.2f} ms'
    if z>=1e3:return f'{z/1e3:.2f} µs'
    return f'{z:.1f} ns'
fm.registerFont(TTFont('S','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
def formula(y,t):
 fs=min(11.2,(D-23)*100/fm.stringWidth(t,'S',100))
 rect(L,y,D,32,tint);s(L+11,y+20,t,fs,'S',teal)
def block(y,h,t):
 sub(y,h);bottom=para(y+21,t,size=10.2,lead=14.8)
 if bottom>790:print('overflow',page,bottom)
 return bottom
header(1,'Findings','Can the Encabulator discover a theorem?')
tagrow(110,[('50 / 71','Verified results'),('36 / 44','Known rediscoveries'),('7 / 13','Held-out proofs'),('0','Established novelties')])
block(212,'It can find relationships in a specified mathematical language',
 'Given integer observations or a polynomial vector field, the new Rust engine proposed 57 relationships. Independent checking proved 50 against disclosed models, refuted six and left one supported by observations alone. Fourteen tasks received no proposal. Two valid outputs matched supplied claims, leaving 48 verified answers beyond those repeats.')
block(335,'The recursive search did not outperform simpler methods',
 'A conventional SymPy implementation made the same decisions and proposed identical coefficients on all 71 tasks. Single-pass Rust proved 51. The recursive search found a valid 28th-order relation on a path graph, but a later symbolic reduction cut it to order nine. The most interesting recursive step was simplifying the proof after selection.')
block(455,'A mathematical candidate emerged from a different experiment',
 'An automated scan of 256 binary update rules selected rules 12 and 14. Follow-up analysis produced a finite stability test for approximate conservation under rule 14. The proof gives a bound linear in observation width and a construction showing that this order is necessary. The argument came from AI-assisted mathematical work after selection.')
box(567,'What remains unestablished','The study found no evidence of unrestricted autonomous theorem invention, a mathematical advantage over matched methods or a result established as new to mathematics. In the separate Zeta-23 track the decisive cofinal inequality remains open.',88)
label(695,'Reading guide')
text(716,'Pages 2–6 cover the blinded study and costs. Pages 7–9 give the nonlinear large-scale result and stability proof. Pages 10–11 cover the independent spectral problem. Page 12 links the evidence, limitations and release recommendation.')
end()
header(2,'Design','What the program was allowed to know')
block(120,'Independent construction and a local freeze',
 'A separate generator author received the mathematical domains and a common input schema. The public input contained opaque identifiers and 32 consecutive integer values, or a sparse real vector field and its objective. Nine sequences also carried a claim to test. The search code ignores that field. No model label, coefficient law or intended observable entered its search.')
block(245,'What was hidden',
 'The generator committed the private seed, model descriptions, classifications, 48 further terms per sequence and reference witnesses. All five automated arms ran three times. Two isolated AI submissions were frozen before opening the answers. The commitments show file consistency. There was no trusted timestamp, hostile-code sandbox or guarantee against prior model exposure.')
table(356,['Stage or split','Tasks','Proved','Refuted','Finite only','No answer'],[
['Main',54,39,6,1,8],['Held-out families',13,7,0,0,6],['Transfer targets',4,4,0,0,0],['Total',71,50,6,1,14]],[155,63,70,75,75,D-438],25,9,4)
block(514,'What a score means',
 'A prediction must solve for each next term and satisfy every hidden equation. A theorem additionally needs a universal model argument. The ODE objective requires either an obstruction to connecting two points along one solution, or a global stability witness. The open spectral investigation and the cellular-automaton extensions have separate protocols and no influence on this score.')
block(653,'The holdout is a test of transfer within a grammar',
 'Entire model families were set aside, including partition and digit sequences, interacting spins and nonlinear oscillators. Several use familiar recurrence or polynomial proof rules. Problems were selected by AI and many reuse mathematical mechanisms. These rates describe this bank only.')
end()
header(3,'Conjectures','When a finite pattern becomes a proof')
formula(110,'P(S)a = 0,    (Sa)ₙ = aₙ₊₁,    or    p(n) aₙ + q(n) aₙ₊₁ = 0')
block(174,'The native search',
 'Integer kernels of shifted prefix rows propose a constant-coefficient recurrence. A second design matrix tests polynomial ratios through degree three. The leading shift coefficient must be nonzero. A positive constant and nonnegative remaining denominator coefficients ensure that each ratio uniquely determines the next term on nonnegative indices.')
block(296,'Matrix proofs for 24 results',
 'After unblinding, the model is a(n) = c Aⁿ x with d rows. The residual sequence c Aⁿ P(A)x satisfies the characteristic recurrence of A by Cayley–Hamilton. Vanishing at indices zero through d−1 therefore implies vanishing everywhere by induction. Rust builds the witness with row actions. The independent checker uses column actions. Lean additionally proves all 24 identities for every integer trajectory satisfying the disclosed transitions.')
block(440,'Seven ratio proofs and 24 generating functions',
 'For a disclosed law Q(n)a(n+1) = P(n)a(n), the checker verifies pQ + qP identically by polynomial multiplication. For each matrix recurrence of order r, reverse its coefficient vector to obtain D(z). Multiplying the formal series by D kills every coefficient from degree r onward. The first r coefficients stored in the registry form the numerator. No analytic convergence assumption enters this proof.')
block(586,'When predictions are impossible',
 'Three altered sequences add a binomial coefficient (n choose d) to a base sequence for d equal to 32, 48 or 71. They are identical to the base before d. Any deterministic function of these observations must give the same forecast on two incompatible continuations. The six failures include duplicates of these three altered laws with a submitted claim.')
note(720,'All seven submitted false claims received exact witnesses. Both true claims were proved. The six incorrect generated predictions are a separate count. A formula describing the model is trusted as its definition.')
end()
header(4,'Dynamics','Finding an observable that answers a question')
formula(110,'L_F P = ∇P · F.    Separation requires L_F P = 0 and P(u) ≠ P(v).')
block(172,'Fifteen trajectory obstructions',
 'The search differentiates all nonconstant monomials through degree three and matches coefficients exactly. Separation is a linear functional on the resulting kernel. If it vanishes on each basis vector it vanishes on their span. Otherwise any successful witness is constant on solution intervals by the chain rule. The 15 successes include three linear, eight quadratic and four cubic laws.')
block(309,'One scalar can replace a full linear measurement',
 'For the disclosed six-coordinate cubic chain, one conserved energy separates the two points. Its gradient coefficient matrix has rank six. Any linear map from which that exact energy can be recovered for every state must have at least six rows. Indeed, invariance under translations in its kernel makes every gradient perpendicular to that kernel. Conversely, gradient span suffices by integrating along each affine fibre.')
block(448,'Four strict Lyapunov functions',
 'For linear flows the program solves for a homogeneous quadratic P satisfying L_F P = −sum of squares. Positive leading principal minors of the Hessian certify positive definiteness. The maximum eigenvalue gives exponential decay by comparison. Four of six systems passed. An unstable direction and a periodic orbit block the requested certificates on the other two.')
block(577,'What the failures taught us',
 'The degree-three search missed the Duffing energy and a weight resonance. After disclosure, expanding to degrees four and five recovered both. Two additional controls admit no qualifying integral. For radial expansion the candidate ratio y/x is constant on its domain but undefined at the stated origin. For the stable contraction continuity forces every first integral to be constant.')
note(719,'The gradient rank concerns recovery of the chosen value. It gives no lower bound for solving a different decision problem. Evaluation of a scalar still reads the state. Constant and objective-irrelevant invariants earn no credit.')
end()
header(5,'Attribution','The comparison that matters')
table(112,['Method','Proved','Refuted','Finite','No answer','Wall, ms'],[
['Recursive Rust',50,6,1,14,'0.743'],['Single-pass Rust',51,6,2,12,'0.714'],['Direct BigInt',50,6,1,14,'0.961'],['SymPy kernel',50,6,1,14,'4.290'],['Rust + SymPy fallback',51,6,1,13,'0.733'],['AI alone, subset',6,1,0,1,'—'],['AI + Rust, subset',6,1,0,1,'—']],[165,63,70,55,80,D-433],24,9,1)
note(323,'Resident end-to-end milliseconds from the separate confirmation. Median of three runs per case, then median over cases. Includes checking and interprocess communication. AI submissions were scored once without timing.')
block(387,'Equal caps, different search paths',
 'Both Rust paths try lags one to eight and four ratio designs. Single pass then tries four larger lags. Recursive search takes differences twice and splits parity streams. A polynomial killing both parity streams yields a law by substituting the square of the shift. A product works if the two laws differ. This missed an 11-dimensional orbit that single pass and the fallback solved.')
block(516,'Why performance cannot be attributed to new mathematics',
 'Direct BigInt removes most checked arithmetic but leaves the same program structure and input checks. Its original search median was 188 microseconds against 218 for checked Rust. Their wall ordering reversed in the separate confirmation. The slower symbolic implementation returned identical candidates. Berlekamp–Massey over rationals proved 25 of 46 sequence tasks, missed 19 continuations and left two empirically supported.')
block(654,'AI attribution is limited',
 'Two fresh contexts received six sequences and two ODEs, one with native proposals as well. Each had one submission under the same format, with a smaller allowed recurrence order of 14. Both simplified the path case to nine and made the same mistake on a deceptive prefix. Compute and training exposure could not be matched across AI and programs.')
end()
header(6,'Reuse and complexity','What could be verified more cheaply?')
table(112,['Source → target','Trials','Lookup, µs','Cold core, µs','Proved'],[
['Graph → probability',4,'48.5','77.3','yes'],['Spectral → dynamics',2,'36.0','80.4','yes'],['Numbers → counting',15,'104.9','62.6','yes'],['Tilings → spins',3,'54.8','59.8','yes']],[186,60,90,98,D-434],25,9)
note(259,'The ordered library held 20 verified laws. The four designed transfers share annihilating polynomials and differ in initial conditions. All cold searches took two solves. Lookup tests cheaper residuals, with distinct Python and Rust costs. Neither time includes building the library. Each proof is checked again.')
block(348,'A discovery can be simplified after the fact',
 'In the nine-site path case the recursive program combined two subsequences into an order-28 relation. The matrix proof checked this risky fit. Removing shift factors and one quartic using prefix tests, then proving the result again, reduced the order to nine. The 9 by 9 Hankel block has rank nine, precluding a smaller scalar recurrence. This extension used SymPy and knew the initial result.')
block(491,'Exact verification and reuse',
 'The median cold check of 50 native proofs was 139 microseconds. Replaying identical fully serialized premises, proposal and proof in a successful-transcript cache took 17 microseconds. For the 19 ODE proofs a separate sparse checker took 46 microseconds versus 902 for symbolic differentiation in a paired follow-up. Each derivative coefficient and every required principal minor was checked.')
block(631,'Complexity and capacity',
 'With h constraints and w columns, elimination uses O(hw min(h,w)) integer row updates plus gcd work and O(hw+w²) integer slots. The monomial count grows as (n+d choose d)−1. Native trials peaked at 40,215 tracked operations and 429 bits. The primary driver and worker high-water readings were 55,844 and 45,732 KiB. These include interpreter and process overhead.')
end()
header(7,'Scale','A nonlinear conserved quantity at scale')
block(121,'The observable was discovered',
 'For each of 256 binary cellular automata a new Rust adapter computed all additive laws through width three. The basis consists of translated products of bits with unknown weights. At widths one, two and three, respectively 5, 38 and 66 rules admitted a nontrivial law. A short-ring fit was misleading. Of 722 candidates from length three, 611 were refuted.')
formula(221,'Rules 12 and 14 share S(x) = ∑ᵢ xᵢ (1 − xᵢ₊₁), the number of cyclic 10 transitions.')
block(282,'The predeclared selection rule found two noncommuting maps',
 'For either local update and even for different choices at adjacent sites, an output 10 occurs exactly at an input 01 shifted by one position. The cyclic counts agree. This proves preservation under every finite switching schedule. A separate rank calculation and 130 telescoping local certificates check the search. Rule selection depended on those results.')
table(390,['Interacting sites','Formal states','Joins','Reuse, ms','Sequential, ms'],[
['2,048','2^2048',23,'0.24','9.81'],['4,096','2^4096',25,'0.60','30.76'],['8,192','2^8192',27,'1.71','106.79'],['32,768','2^32768',31,'15.59','1,419']],[118,110,65,96,D-389],24,9,4)
note(530,'First pass, rounded. These are exact partition and weighted sums in a specified hierarchical chain. The supplied hierarchy allows product reuse. Independent dynamic programming took about 1.22 seconds on the largest triple. Its weighted sum occupies 78,312 bits.')
block(616,'A conventional algorithm can exploit the same structure',
 'At 2^28 streamed sites the observed count was 67,111,148. The scan took 0.659 and 0.672 seconds. Reverse run counting took 0.545 and 0.508 seconds. The hierarchy replaces 32,768 ordinary transfer products with 31 reused joins. It describes interactions compactly. No full enumeration or general inference of tensor structure took place.')
end()
header(8,'Paper result','A finite test for approximate conservation')
block(121,'The candidate theorem',
 'Take any real density on binary windows of width r at least two. Let h be its cyclic average, a and b its values on the rings 0 and 01, and S the number of 10 transitions. Let B denote elementary rule 14. Measure the largest absolute one-step change of h only on critical rings of length at most 36r. Critical means exactly one run per four sites.')
formula(231,'δ = max |h(Bz) − h(z)|   over   4S(z) = |z| ≤ 36r')
formula(272,'For every nonempty cyclic word x,   |h(x) − a − 2(b − a) S(x) / |x|| ≤ 1950 r δ.')
block(342,'Why that restriction has force',
 'If the finite defect vanishes, all cyclic sums are fixed by length and run count. If the defect is small, the same two statistics approximate the average uniformly over every length. The statement concerns sums on periodic words. Different local functions can give the same sum. Exhaustive evaluation of the finite test can be exponential in r.')
block(477,'The dependence on width is necessary',
 'Average the central bit over times zero through t−1 with t = floor((r+1)/2). The light cone fits within r consecutive sites. Its one-step defect is at most 1/t by cancellation. On the rings 0, 01 and 0011 the time-averaged densities are 0, 1/2 and 1/2. The third run density lies midway between the first two. Its value differs from the corresponding midpoint by 1/4, so every affine fit has maximum error at least 1/8.')
box(636,'What is potentially new','The upper and lower estimates give linear order in the width for this finite critical test. The constant 1950 is conservative. The result arose in AI-assisted follow-up after the program selected the rules. Its priority is unconfirmed. The full proof is in stability/THEOREM.md.',92)
end()
header(9,'Derivation','From a critical ring to every length')
block(121,'1    Traffic gives a finite relaxation bound',
 'Rule 14 creates no three consecutive ones. After its first step the adjacent-equality bits follow parallel rightward traffic. Critical words have equal numbers of zeros and ones in this coding. Gaps above one retain their surplus while empty gaps move backward until they cancel a surplus. A surviving deficit would pass every gap in one circuit. A critical N-word reaches a rotation of repeated 0011 within N/2 steps.')
block(264,'2    Two concatenations cancel boundary errors',
 'Write H = n h and c = h(0011). For r ≤ n ≤ 3r and k = S(x), rotate x to start with zero if possible. Set N = 4(n+k). For m = 1, 2 concatenate m copies of x, m(n+4k) zeros and mn copies of 01. The word is critical even when x is all ones. Each block has length at least r, so the three seam corrections are the same at both sizes. The error from relaxation is bounded by (mN)² times the defect divided by two.')
formula(391,'|H(x) + (n+4k)a + 2nb − Nc| ≤ 5N²δ / 2 ≤ 90n²δ.')
block(452,'3    Cut arbitrary words without changing the claim',
 'Using the zero word bounds the absolute value of 2a+2b−4c by 40n times the defect. Subtracting n+k copies leaves an error G = H−na−2k(b−a) bounded by 150n² times the defect. Sum G over all starts of a block of length 2r followed by r zeros, then subtract the corresponding sum for length r followed by r zeros. Seam totals cancel by cyclic reindexing. Interior terms leave r G(x).')
formula(578,'r |G(x)| ≤ 150 n [(3r)² + (2r)²] δ = 1950 n r² δ.')
block(644,'What was checked',
 'The independent finite audit covered 903 vector identities and 2,284 critical paths. Lean checked local coding, integer bookkeeping and the obstruction, with separate proofs for mixed-rule conservation. The full real-valued theorem is a paper derivation. A second AI reading does not constitute external peer review.')
end()
header(10,'Zeta-23','The independent spectral obligation')
block(119,'The remaining quantifier in PR 340',
 'Let h be the coefficients at the specified fixed center of the logarithmic derivative of the completed zeta function. Let S shift a sequence forward, Q(X) = (1−X)(1+iX)/4 and D(n,m) = Q(S)^m h at index n. The independent route needs a comparison at arbitrarily late indices, using spectral data alone.')
formula(219,'For every M, find m ≥ max(1,M) with |D((m+1)²,m+1)|² ≤ |D(m²,m)|².')
block(285,'A different positive quantity',
 'Form a matrix whose columns are the first k shifts of D and whose rows are successive forward differences through L, weighted by the square roots of the binomial coefficients. Write T for its Gram determinant. After expansion into distinct Cayley sites, each normalized pair of columns of the site dictionary has an overlap controlled by the following identity.')
formula(393,'(1+|u|²)(1+|v|²) − |1+ūv|² = |u−v|²,    u = 1−λ.')
block(456,'What the uniform estimate establishes',
 'For fixed exterior rank k, the relative difference between T and a positive sum Z of diagonal site products is bounded by C times an exponential decreasing in L, uniformly over n ≥ 1 and m ≥ 0. The constants can depend on the divisor. A finite anchor set controls the remaining tail by summable amplitudes. The kernel gap then separates the finitely many leading sites. This avoids assuming a minimum gap over infinitely many zeros.')
block(615,'Attribution',
 'The native kernel solver recovered the six nonzero monomial coefficients of the gap polynomial from 81 grid points. The target quantity, degree and analytic use were supplied. SymPy checked the identity and Lean verified the abstract ring algebra. The estimate at arbitrary rank is a paper argument in spectral/README.md. It relies on the stated spectral expansion.')
end()
header(11,'Spectral controls','The stronger all-index claim fails')
tagrow(108,[('672 / 672','Exact finite identities'),('164 / 240','Interval passes'),('76 / 240','Strict failures'),('31','First failed index')])
block(211,'An equivalent question at rank one',
 'At m=0 take integer L growing to infinity more slowly than n. Compare adjacent starting indices with the same L. The limiting ratio recovers the square of the largest Cayley radius. Under RH every radius is one. With a zero off the line a reflected site has radius greater than one. Thus it is enough, and necessary, to obtain the next comparison for arbitrarily large n.')
formula(321,'L T(n+1,0) ≤ (L+1) T(n,0)    with k=1 and the same L in both determinants.')
block(387,'What the counterexamples mean',
 'At L = floor(sqrt(n)) there were 76 certified failures through index 240 using the inherited real coefficient intervals. None was indeterminate. This refutes a strengthened all-index version. On finite synthetic spectra the diagonal approximation erred in both directions. Classical Prony recovered 25 exact annihilators. Both asymptotic estimates were within 0.001 of their limits in only ten of those cases.')
block(526,'A separate conditional finite band',
 'Using the published height H = 3 × 10^12 and the inherited low-site and mass estimates, the new comparison follows for square-root widths from n = 400,000,000 through (H²/125−2)²−1. This is a finite consequence of bounds, with no enumeration of that interval. It neither covers the intervening gap nor increases the verified zero height.')
box(656,'The unresolved implication','No independent argument supplies the cofinal upper comparison. The positive diagonal still carries the unknown radius factors. Neither this estimate nor the finite band closes Step 4 or proves the Riemann hypothesis.',82)
end()
header(12,'Evidence and decisions','What belongs in the next release')
block(118,'Separate the proposal engine from the proof checker',
 'Retain the Rust integer kernel, sparse polynomial generator and orbit interface as opt-in research components. Add typed domains, explicit leading-coefficient conditions and a costed scheduler. Prefer a short single-pass search before parity lifting. Permit an adapter to factor a candidate, but require a fresh proof for every change. Keep failed hypotheses and mismatched domains visible.')
block(246,'Make reuse safe and measurable',
 'Cache only successfully verified immutable transcripts, bound to the complete premise, conclusion, arithmetic domain and checker version. The current cache lives in one process. Cross-run trust, resource isolation and general proof search remain future work. Keep an independent implementation as an audit path for the faster sparse checker.')
block(372,'Evidence and limits',
 'The archive includes the frozen protocols and seeds, native sources, 384 registry entries, a claim graph, measured timings, failed build logs, generated Lean files, the complete stability derivation and the spectral supplement. A fresh build reproduced all deterministic records tested. Some compiler processes were killed in earlier attempts. Splitting the Lean checks allowed all 24 orbit proofs to run.')
label(505,'Selected sources and provenance')
link(529,'Riemann Encabulator PR 22   /   native discovery predecessor','https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22')
link(550,'Zeta-23 PR 340   /   independent spectral obligations','https://github.com/HMarcusWH/zeta-23-lean/pull/340')
link(571,'Fukś and Haroutunian   /   rule 14 and the traffic coding','https://arxiv.org/abs/0711.1338')
link(592,'Takesue   /   single conserved quantities, abstract only','https://www.oldcitypublishing.com/journals/jca-home/jca-issue-contents/jca-volume-3-number-2-2008/jca-3-2-p-123-144/')
link(613,'Salvy and Zimmermann   /   gfun and recurrence discovery','https://perso.ens-lyon.fr/bruno.salvy/software/the-gfun-package/index.html')
link(634,'Platt and Trudgian   /   finite-height input','https://arxiv.org/abs/2004.09765')
box(676,'Assessment','The system can generate useful conjectures and feed a bounded proof pipeline. The strongest new candidate arose from assisted reasoning. Establishing priority and validating its general proof independently are the next scientific tests.',83)
end()
c.save()
