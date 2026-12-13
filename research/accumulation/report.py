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
out=Path('Encabulator-Accumulation.pdf');out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=A4,invariant=1)
c.setTitle('Riemann Encabulator | Recursive mathematical capability accumulation')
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
    s(L,H-23,'ACCUMULATION     /     13 DEC 2026     /     BUILT ON PR 23',8,'M',muted)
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
def summary(y,h,t,hh=76):box(y,h,t,hh)
def stack(y,*pairs):
 for h,t in pairs:y=block(y,h,t)+19
 return y
def bar(y,i,title,n,maxv,col=teal):
 s(L,y+12,title,9.7,'B',navy);rect(L+169,y,276,14,pale);rect(L+169,y,276*n/maxv,14,col);s(R-4,y+12,f'{n} / {maxv}',9.5,'M',col,'r')
growth=rows('analysis/growth.csv');cost=rows('analysis/development.csv');arms='ABCD'
def r(g,a):return growth[4*g+arms.index(a)]
def val(g,a,key='verified'):return r(g,a)[key]
header(1,'Research verdict','Can one discovery enable another?')
tagrow(111,[('10','Development rounds'),('34 / 50','Cumulative methods'),('+8  /  −3','Gains and losses'),('50 / 50','Strong static controls')])
block(211,'Yes, within a bounded search language',
'An exact recurrence found in generation 7 supplied a filter that helped find a higher-order law in generation 8. The system turned its pattern of nonzero coefficients into an executable method. On an unseen counting problem, the method recovered a different law. Removing either link during retraining lost the same problem.')
label(315,'Final bank     /     minimum recurrences proved for the entire infinite orbit')
for i,(a,v) in enumerate([('A   Static schedule',29),('B   Accumulated facts',27),('C   Integrated methods',34),('D   Conventional reuse',47),('Static Hankel or BM',50)]):bar(334+28*i,i,a,v,50,[muted,rust,teal,navy,navy][i])
block(500,'Most of the gain appeared in the first round',
'Generation 1 already scored 35. Generation 10 finished one lower, despite retaining 62 distinct laws and 94 executable specializations. Five of its eight gains against A came from one control family. An ordinary symbolic implementation made the same 50 pass or fail decisions as C. No distinctive computational superiority emerged.')
block(608,'The strongest proof result came from a separate chain',
'Lean checked the original Rule 14 stability estimate and the stronger coefficient 985/17 in place of 1950. A paper theorem gives a sharp threshold for testing arbitrary local densities at one balanced period. These arguments required AI-assisted mathematical work. Their historical novelty is unresolved.')
summary(703,'What the evidence establishes','The experiment isolates one example of acquired methods enabling later discovery. It gives no evidence of sustained improvement beyond existing complete algorithms. The independent Zeta-23 upper bound remains open.',78)
end()
header(2,'Design and integrity','What counted as a discovery')
formula(110,'aₙ = cᵀ Aⁿ x,    1 ≤ d ≤ 16,    n ≥ 0.      Find the least monic P with P(S)a = 0.')
stack(175,('The solver saw 32 exact integers per problem','S shifts a sequence forward by one place. Each source model was an integer matrix of dimension d with an initial vector and a readout. A separate generator chose ten development families and ten disjoint final families. Each of ten batches contained eight examples. Five examples per final family gave 50 retrospective tests. There were no duplicate observation prefixes. Only one final minimum polynomial matched a development law.'),
('Two facts had to be proved for every answer','First, if the first d residuals vanish, every later residual vanishes by Cayley–Hamilton applied to the same matrix and the initial vector P(A)x. Second, a nonzero leading Hankel determinant of size r rules out any recurrence of order smaller than r. The 32 samples cover the largest needed residual index d+r−1. The bank independently reduced a scalar resolvent by a polynomial gcd.'),
('Failure stayed a failure','The constructor propagated columns and used SymPy. The fixed verifier propagated rows, checked the problem digest and used fraction-free integer elimination. Matching 32 samples alone earned nothing. A polynomial multiple can pass every sample and even be valid forever while failing minimum order. The verifier rejected these outputs. The original planner did not retry them.'),
('Separation and timing of the disclosures','All four arms committed their proposals before scoring each batch. Only verified results entered later configurations. All eleven configurations froze before final-bank predictions. Final outputs and primary ablations froze together. Each replay checked ordered hash links and the recorded reference bindings. Later historical interventions are exploratory.'))
summary(670,'Blinding boundary','The controller loaded complete records to extract prefixes. Answer data were excluded from solver arguments. A separate AI contributor built the bank on the same host. Local digests document consistency. They do not provide an external timestamp, tamper-proof isolation or third-party blind review.',95)
end()
header(3,'Executable accumulation','How a law became a search method')
table(110,['Arm','State retained','Proposal mechanism'],[
 ['A   Static','None','PR 23 single pass'],
 ['B   Knowledge','Certified polynomials','First matching law, then A'],
 ['C   Methods','Laws, programs, usage','Native constrained kernels'],
 ['D   Conventional','Own laws, programs, usage','SymPy and rational BM']], [124,176,217],27,9,3)
stack(280,('Search and integration were separate','A tried exact shifts of orders 1–8, four rational-ratio templates and shifts 9–12. A ratio does not meet this endpoint. C first tried stored laws. After order 8 it could replace the ratio trials with up to four learned instructions before trying 9–12. D had the same reuse opportunities, with independent admissions, and could fall back on Berlekamp–Massey (BM).'),
('Two operations could be specialized','A filter applies a proved P to a fresh sequence, solves for a complementary Q and proposes QP. A support instruction takes the positions of nonzero terms in P, optionally dilates them by a positive integer, and fits new coefficients on that set. Each instruction had a source, a deterministic identifier and a companion-orbit qualification probe. The grammar was designed before testing.'),
('The policy could change without changing the verifier','A rank estimate modulo 2,147,483,647 routed trials. A bad prime can hide rank. Eligible programs were ordered by (wins + 1)/(calls + 2) with size and identifier tie-breaks. Two slots preferred each kind. Training outcomes updated the counts. Proof criteria and the number of available slots stayed fixed.'),
('Where the intelligence resided','Rust executed exact kernels and composed polynomials. Python generated typed instructions, planned trials and staged the evidence. The code did not synthesize arbitrary procedures, edit its own verifier or infer a new proof calculus. The dictionary and program list are independently reversible in every snapshot.'))
summary(700,'A useful separation','A source proof licenses a new proposal strategy. Only a fresh proof on the target can establish a transferred result. A program that fails on a new sequence retains no authority over it.',74)
end()
header(4,'Matched comparisons','Growth plateaued after generation 1')
table(110,['Snapshot','A','B','C','D','C laws','C methods','C calls','C wins'],[
 [f'G{g:02}']+[val(g,a) for a in arms]+[val(g,'C',k) for k in ['facts','programs','program_calls','program_wins']]for g in range(11)],[76,40,40,40,40,63,88,65,65],22,9.1,11)
note(394,'Each arm column counts passes on the same 50 held-out tasks. Calls count learned program attempts. Wins count verified program outputs, including cases A already solved. Direct solves and whole-law lookup also count in the total.')
stack(452,('The library grew faster than its utility','G1 had 28 programs and 35 passes. G10 had 94 programs and 34 passes. C issued 71 program calls on the terminal bank. Four distinct programs produced eleven passes. One more pass came from a whole-law lookup. The rest were direct solves. Maximum source depth reached eight edges, counting from the origin.'),
('Development and generalization gave different answers','Across the 80 sequential development tasks A and C both solved 64. B solved 58 and D solved 65. C ended with 62 unique development laws. Its compiler admitted 94 instructions and skipped 92 proposals. All 92 skips were duplicates. Distinct parameter settings can implement the same mathematical principle.'),
('Why there is no trend estimate','All eleven snapshots face the same 50 tasks, so there are 50 paired cases, with additional dependence within each family. The study has one seeded history. No independence model, significance test or population success rate is inferred. The fluctuation from 35 to 34 is descriptive.'))
end()
header(5,'Causal trace','A chain that survived removal tests')
label(120,'Target    4439d495135cd7110e23d0fb    /    Alternating coloured language')
formula(138,'P₅ = (t² − 1)⁴       →       P₇ = (t² − 1)⁶       →       P₈ = (t² − 1)⁷')
formula(177,'support(P₈) = {0, 2, …, 14}       →       t¹⁴ − (1 + t² + t⁴ + ⋯ + t¹²)')
stack(246,('The first two systems shared a dynamics family','A direct generation 5 solve supplied a polynomial filter. It assisted on a generation 7 system with two hidden Jordan blocks. The static solver could also solve this order-12 case. Retaining that law emitted filter 9cdb3bb32856ebde. Blocking the generation 5 filter throughout training left the final result intact.'),
('Generation 8 crossed the order cap','On orbit 9cdeeeb393ddcdd0a48b70b8, the filter removed a degree-12 factor and left a degree-2 fit. Multiplication restored the monic degree-14 law. A and B missed it. D solved it by BM. The new polynomial generated support instruction 62d884a295c642a1.'),
('The final target had different coefficients','The eight-position fit solved the counting problem. Both annihilation and minimum order were checked on the new matrix. Snapshots G0–G7 missed the target. G8–G10 passed. The source pattern reduced the number of columns from 15 to eight on this trial. It did not change the intrinsic recurrence order.'))
table(569,['Intervention','G10 total','Target'],[
 ['Original C','34','pass'],['Remove all filters at evaluation only','34','pass'],['Block G7 filter during retraining','33','fail'],['Block G8 support during retraining','33','fail'],['Block the G5 filter during retraining','34','pass']],[335,92,90],23,9,4)
note(729,'Training removals were run after scoring. Dependence is relative to this planner, history and budget. The complete algebraic proof on the target uses only its own certificate. It does not require the discovery history.')
end()
header(6,'Controls and generalization','Where gains and regressions came from')
dec=rows('analysis/decisions.csv')
fams=sorted(set(x['family']for x in dec if x['run']=='f10-C'))
table(110,['Unseen family, five tasks each','A','B','C','D'],[[f]+[sum(int(q['verified'])for q in dec if q['run']=='f10-'+a and q['family']==f)for a in arms]for f in fams],[285,58,58,58,58],21.8,9.1,4)
stack(386,('Five gains came from late feedback controls','All five have a shared 31-term prefix and differ on the last observation. Their apparently diverse successes depend on one simple support pattern. Excluding this control family, A and C each solve 29 of 45. C gained two counting cases and one tensor phase case, while losing two polynomial translations and a delay problem.'),
('An operational test of transfer','Across snapshots there were 91 successful logged reuses in C, counting repeated targets. At G10 ten wins combined a different law and a different domain label. Five of these went to the control family. The verifier checked support inclusion or exact factor division and the entire target recurrence. The common scalar-orbit language carries much of the transfer.'),
('What was actually shared','Development and evaluation cover dynamics, statistical mechanics, graphs, combinatorics, finite quantum amplitudes, probability, functional analysis, spectral theory and number theory. The systems are generated finite mathematical models. These results cannot predict transfer to arbitrary physical data, new proof languages or unbounded operators.'))
end()
header(7,'Costs and ablation','What a fair baseline changes')
table(107,['Method','Pass','Search','Build proof','Verify','Total ms'],[
 [title,k['verified']]+[f"{int(k[m+'_ns'])/1e6:.2f}" for m in ['search','construct','verify','wall']]
 for title,k in zip(['A   Static','B   Knowledge','C   Methods','D   Conventional','SymPy mirror','Hankel solve','Rational BM'],growth[-4:]+[next(t for t in rows('analysis/controls.csv') if t['run']==a)for a in ['mirror','wide','BM']])],[141,48,75,96,75,82],22.6,9,3)
note(307,'One G10 batch of 50 problems. Stage durations are in milliseconds. Total includes loop overhead. Controls are fresh static solvers except the mirror, which reuses C’s frozen state. No repeated-time inference is warranted.')
stack(360,('Library costs were charged during training','Ten development batches including verification, failed searches, qualification and administration took 371.71, 420.67, 432.27 and 428.73 ms for A–D respectively. Of these, maintenance took 1.25, 4.40, 48.49 and 67.12 ms. G10 plus training therefore cost C about 697 ms and A about 608 ms. Giving each arm the same 30 s per training batch and 90 s per evaluation left ample slack.'),
('The comparison measures an algorithm choice','G10 A, C and the static wide kernel tracked 1,276,361, 962,991 and 321,284 native updates. Those exclude Python, symbolic arithmetic, planning and proof costs. Exact elimination is cubic for square dense matrices, with bit costs depending on intermediate sizes. BM needs quadratic field work. With 32 fixed samples, these data cannot show an asymptotic speedup.'),
('Ablation exposed an avoidable failure','Keeping C’s laws but removing its learned programs scored 26. Disabling policy ranking scored 32. Removing lookup increased C to 37. After disclosure, a static even-exponent rule scored 37 and retraining with a modular rank guard raised B, C and D to 29, 38 and 50. These diagnostics are unsuitable as fresh test scores.'))
summary(705,'Measurement limits','Run-wide peak RSS was 56,524 KiB for the controller and 45,644 KiB for children as recorded by getrusage. These peaks cannot be assigned to arms or added as a simultaneous footprint.',72)
end()
header(8,'Cellular stability     /     formal result','Rule 14 admits a stronger bound')
formula(107,'| h(x) − a − 2(b − a) S(x)/n |  ≤  (985/17) r δ        for every nonempty cyclic x')
stack(170,('Meaning of the theorem','For width r at least two, h averages a real local function over all n cyclic starts. S counts 10 edges, a is the all-zero value and b the alternating mean. A word is critical when 4S = n. The defect δ bounds absolute one-step change of the mean over all critical words of just the two lengths below. The original maximum through 36r also works.'))
formula(276,'p = r − 1,   m = ⌈17r/4⌉,   N₀ = 4⌈3p/2⌉,   N₁ = 4⌈(3p + m)/2⌉.')
stack(341,('From dynamics to a bound for arbitrary inputs','After one clearing step, adjacent equality bits evolve by a traffic rule. A periodic height envelope forces critical rings to reach rotations of one terminal word within N/2 steps. Two such orbits give a diameter bound of N²δ on critical sums. Comparing separated payloads eliminates boundary terms. Averaging the cuts of lengths p and p+m over every start recovers m times the full centered sum.'),
('The critical calculation','The resulting coefficient is at most (N₁² + N₀²)/m. Since N₁ is at most 29r/2, N₀ at most 6r and m at least 17r/4, the bound follows. The same proof architecture gives a one-length estimate at 8(r−1) with coefficient 128(r−1). The optimized coefficient is an upper bound. Optimality is open.'),
('Proof scope and lower bounds','Lean checked the original 1950r statement, alternatives, the abstract diameter lemma and a linear lower obstruction of floor((r+1)/2)/8 for unit defect. A stronger paper example gives floor((r−1)/2)/2 for best affine error. Both rule out a width-independent constant. The Lean proof clears denominators over ordered commutative rings. Passing to real cyclic means is an elementary division by n.'))
summary(704,'Formal audit','Eleven modules and thirteen axiom audits passed in Lean 4.35.0 with Init. Only propext, Classical.choice and Quot.sound appeared. AI wrote the proof. Lean checked it. Neither status establishes historical priority.',80)
end()
header(9,'Cellular stability     /     extensions','One period can determine a global law')
block(123,'A separate paper theorem for binary windows',
'Let R be at least two. Suppose a real R-window mean is constant on all length N rings with exactly T transitions, where T is even and R ≤ T ≤ N−R. It must be affine in the run density on every nonempty ring. At T = N/2 with N divisible by four, the necessary and sufficient threshold for all such observables is N ≥ 2R.')
block(228,'Why the fixed sector is enough',
'A central flip between opposite neighbors preserves the number of runs. It can be embedded directly at intermediate local transition counts. The mixed difference from toggling far separated outer edges vanishes by locality, extending the identity to all counts. Boundary flips connect the positive run sectors. Repeating each word and moving its runs together yields the affine relation. The sharpness witnesses and proof appear in ca/THEOREMS.md.')
table(349,['Rule 14 width','Minimum cutoff','Anchored','Best affine'],[['2','4','2','1'],['3','8','3','7/4'],['4','8','8','4']],[146,141,110,120],25,9.4)
note(469,'The cutoff is cumulative for zero defect. The exact constants use all critical lengths up to 36r. A de Bruijn cycle reduction, rational upper decompositions and feasible witnesses certify both extrema over arbitrary output lengths.')
stack(529,('A discovery operator with an independent check','Applying the theorem to the change in an r-window mean under a radius-d rule gives width R = r+2d. A Rust adapter used certified cutoffs through width four and the predicted one-period test at widths five and six. For 3,840 decisions across 256 rules it agreed with a local-current check in every case. There were 1,473 invariants. Testing only length four gave 382 false positives.'),
('Where a shorter test fails','Rule 54 at width four admits an observable that passes lengths four and eight but changes on 000000010101. The archive includes all 768 rank classifications, 14 sharp constants across three rules, 635 exact dual decompositions and 42 rejected certificate changes. Enumeration still grows exponentially with width. The general single-period proof awaits independent review.'))
end()
header(10,'Representations','What a compressed state preserves')
formula(110,'b(Tᵢx) = Aᵢ b(x),    W Aᵢ = Gᵢ W,    C = R W       ⇒       y = W b(x) is sufficient.')
block(171,'The smallest closed space depends on the requested observable',
'Pull back the readouts by every word in the generators. Their span must lie in any linear update and readout representation. A basis of that span also suffices. Equality of consecutive horizon spans proves closure. If another valid reduction V acts on the reduced space, the composite VW works by substitution. Independent word minors certify the lower bounds.')
table(282,['Quadratic readout and maps','n = 3','4','5','6'],[
 ['Energy, rotation and reflection','1','1','1','1'],['First square, same maps','3','4','5','6'],['First square, rotation and shear','6','10','15','21'],['Energy and adjacent product','4','5','6','7']],[285,58,58,58,58],24.5,9.1,3)
note(425,'Minimum ranks in the lifted function space. For all 16 cases the minimum linear measurement of the original input, allowing arbitrary readout, has rank n by the gradient-span test. Changed generator certificates were rejected.')
stack(477,('Small perturbations separate exact and approximate reduction','With a shear adding e times the next coordinate, any nonzero e generates the full quadratic lift. At e = 0 only the n squares are needed. Dropping nonnegative shear incurs at most (1+e)^(2h)−1 error on the first square after h steps in the unit cube of initial conditions. Rational replay checked 8,176 word cases. Repeating the shear precludes a fixed uniform error over all time.'),
('Transfer to the new family gave a negative result','The PR 22 closure engine certified all 16 switched systems after symbolic lifting. On their scalar rotation restrictions, first-match lookup gave twelve nonminimal recurrences. After the documented guard, fourteen direct solves and two old laws sufficed. No learned program earned a win. The monomial lift and general proof were supplied by the investigators.'))
note(742,'Full derivation and resource breakdown are in rep/README.md. The 6-variable coupled horizon rose through ranks 1, 3, 6, 9, 12, 15, 18, 20 and 21 before stabilizing.')
end()
header(11,'Zeta-23     /     independent spectral path','The cofinal descent remains open')
formula(108,'Q(X) = (1 − X)(1 + iX)/4,      Dₘ = (Q(S)ᵐ h)[m²],      |Dₘ₊₁|² ≤ |Dₘ|².')
block(170,'The unresolved quantifier is essential',
'PR 340 requires at least one such descent beyond every cutoff M. Here h denotes coefficients of the transformed logarithmic derivative of the completed zeta function. The study used commit 22f55b2e. No later pull request surfaced at inspection. The requested sign is not implied by a finite list of successes.')
block(277,'A safe use of the learned polynomials',
'For each real P the bilateral operator P(S)P(1/S) preserves nonnegative weights at unit-circle sites. A coefficient test ensures a positive real part at possible off-line sites beyond the published verified height. Without this gate a polynomial can erase an entire reflected quartet. No recurrence learned from the development set is assumed to hold for zeta coefficients.')
formula(377,'β  ≤  α  ≤  max(β, 1/T²)  +  log(2BM/c)/(dn)')
stack(442,('What the paper bound does','Here α is the largest logarithmic radial displacement, β the measured lower estimate on a strided block, T a height parameter and dn the first index. B bounds weight mass, c bounds retained real parts and M is a Turán factor. A power-sum inequality controls cancellation without a spacing oracle. The exact definitions and assumptions appear in spectral/README.md. A vanishing independent upper would suffice. We found none.'),
('Ablation and negative evidence','All 62 learned laws and two controls passed the gate. Native interval operations agreed on 15,340 enclosures. Six of 96 synthetic blocks had a first sum of zero. The checker rejected 128 alterations. Removing the learned laws preserves the analytic criterion. The identity minimizes the bound’s filter penalty. That comparison does not order all observed block values.'))
summary(699,'No change to the proof status','The analytic argument is a paper derivation conditional on stated inputs. Finite arithmetic verifies the adapter. It neither improves the prior verified height nor establishes Step 4 or the Riemann hypothesis.',78)
end()
header(12,'Decision and reproducibility','What to carry into the next release')
table(107,['Hypothesis','Assessment on this study'],[
 ['Knowledge helps','Unsupported, B lost two vs A'],
 ['Integrated methods help','Supported against A and B'],
 ['Earlier discoveries enable later ones','One isolated chain'],
 ['Methods transfer across domains','Within a shared orbit model'],
 ['Cumulative beats static','Only vs the limited schedule'],
 ['Methods outperform facts alone','34 vs 27 in the primary test'],
 ['Later results inaccessible to G0','Limited to the G0 schedule'],
 ['Original mathematics established','Unresolved, no priority claim']],[259,258],23,9)
stack(351,('Separate proof authority from search history','Ship the compiler as a research profile. Keep immutable typed source, task witnesses, qualification tests and rollback snapshots. Recheck every admission outside the planner. Make BM or the full Hankel solver mandatory controls on this class. Reject nonminimal matches before early exit and retain retry capacity. Treat rank pilots as hints.'),
('Spend the next experiment on harder distinctions','Freeze a fresh family-balanced bank, multiple independent histories and a complexity-weighted budget before testing. Include the static parity rule and protected lookup. Require material advantage against a capable baseline and a second problem language. Submit the balanced-period theorem and formal stability argument for external review.'),
('What can be replayed','The clean rebuild matched all 26 deterministic primary files and the historical interventions. The audit covers 130 certified models, 370 earned entries, 2,891 graph nodes and 967 rejected changes. It also rejects broken event order and a cyclic provenance graph. The archive includes raw timing, failed proposals, the corrected supplementary run and the separate Lean log.'))
summary(699,'Evidence map','Start with README.md, PROTOCOL.md and PRIOR-ART.md. The interactive dashboard exposes each task and removal test. The archive holds the full proofs, bibliography, dependency records, certificates and source.',80)
end()
c.save()
