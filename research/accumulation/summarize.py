"""Derived tables. No scores are fitted here."""
import csv,sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path.cwd()))
from audit import read,load,base,bank
from collections import Counter,defaultdict
import json,gzip
p=Path('analysis');p.mkdir(exist_ok=True)
def table(name,r):
 with (p/(name+'.csv')).open('w',newline='')as f:
  w=csv.DictWriter(f,list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
cat,tx=[read(Path('run')/(q+'.json.gz')) for q in ['catalog','transfers']]
s=load('scores');ts=read(base/'timing.json.gz')
t=defaultdict(Counter)
for k,i,m,v in ts:t[k][m]+=v
data={};z={};meta={}
for g in range(1,12):
 q='final' if g==11 else f'{g:02}';data.update({x['id']:x for x in read(bank/(q+'.json'))});z.update(read(base/(q+'.frozen.json.gz')))
def key(k,a=None,g=None):
 b=z[k];v=s[k];r=t[k];isfinal=len(b)==50;ref=s['f00-A' if isfinal else k[:-1]+'A']
 row=dict(run=k,verified=sum(v.values()),gains=sum(ok and not ref[i]for i,ok in v.items()),losses=sum(not ok and ref[i]for i,ok in v.items()),rejected=sum(bool(u['v']) and not v[i] for i,u in b.items()),no_answer=sum(not u['v'] for u in b.values()),kernels=sum(u['kernels'] for u in b.values()),tracked_Rust_updates=sum(u['ops'] for u in b.values()),peak_bits=max(u['peak']for u in b.values()),program_calls=sum(len(u['calls'])for u in b.values()),program_wins=sum(v[i] and u['via'] in u['calls'] for i,u in b.items()),law_wins=sum(v[i] and u['via'].startswith('L')for i,u in b.items()),wall_ns=sum(r[m]for m in ('proposals','scoring','maintenance')))
 row.update({m+'_ns':r[m] for m in ('search','construct','verify','maintenance','proposals','scoring')})
 if a:
  st=load('G%02d'%g)[a];new=[x for x in cat.values() if x['arm']==a and x['generation']==g]
  row.update(arm=a,generation=g,facts=len(st['facts']),programs=len(st['programs']),new_facts=sum(q['kind']=='mathematical fact' for q in new),new_programs=sum(q['kind']!='mathematical fact' for q in new),depth=max([cat[q['id']]['depth']for q in st['facts']+st['programs']]+[0]),cross_domain=sum(w[0]==k and w[4]!=w[5] and not w[-1] for w in tx))
 return row
for name,c,lo in [('growth','f',0),('development','d',1)]:
 rows=[key(f'{c}{g:02}-{a}',a,g) for g in range(lo,11) for a in 'ABCD'];table(name,rows)
 for a in 'ABCD':
  r=[x for x in rows if x['arm']==a];print(name,a,[x['verified']for x in r],{k:round(sum(x[k] for x in r if c=='d' or x['generation']==10)/1e6,2)for k in ('wall_ns','search_ns','construct_ns','verify_ns','maintenance_ns')})
  if a=='C' and c=='f':print([[x[q] for q in ['facts','programs','program_calls','program_wins','law_wins','gains','losses','depth','cross_domain']]for x in r])
table('controls',[key(k)for k in s if not (k[0] in 'fd' and k[1:3].isdigit())])
table('decisions',[dict(run=k,id=i,domain=data[i]['domain'],family=data[i]['family'],order=len(data[i]['reference'])-1,verified=int(s[k][i]),via=u['via'],calls=' '.join(u['calls']),kernels=u['kernels'],updates=u['ops'],peak_bits=u['peak'],error=u['error'])for k,b in z.items() for i,u in b.items()])
table('transfers',[dict(zip('run id via source source_domain target_domain source_family target_family same_law'.split(),q))for q in tx])
def rule(id,kind,domain,assumptions,statement,code,proof,status,cost,dependency):
 return dict(id=id,kind=kind,domain=domain,assumptions=assumptions,statement=statement,executable=code,certificate=proof,status=status,cost=cost,dependencies=dependency,generation='external',origin='established methods or AI-assisted derivation, see PRIOR-ART.md')
rules=[
rule('shift','inference rule','integer orbits','a(n)=c A^n x, d<=16, monic law of degree 1..16','First d vanishing residuals imply all','verify.py','run/original/certificates.json.gz','Cayley-Hamilton','d residuals',['origin']),
rule('minor','proof strategy','integer orbits','leading r by r Hankel minor nonzero','Every annihilator has order at least r','verify.py','run/original/certificates.json.gz','rank lower bound','cubic exact updates',['origin']),
rule('compiler','transformation','integer orbits','p monic, Q(S)P(S)a=0','QP annihilates a, including n=0','learn.py','run/original/integrations.json.gz','algebraic identity, does not imply minimum','convolution plus solve',['shift','minor']),
rule('sector','certified algorithm','binary elementary dynamics','cyclic, r=2..4','Use minimum cumulative cutoff, verify with independent local-current test','bridge/sector.rs','ca/classes.json','checked finite ranks','exponential in cutoff',['origin']),
rule('stability','theorem','binary rule 14','r>=2, mean defect at the two lengths of Optimize','Uniform anchored error at most (985/17) r times defect','lean/Optimize.lean','lean/replay.py','Lean 4, see audit','two critical lengths',['origin']),
rule('lift','certified reduction','switched dynamics','closed finite quadratic lift','Word span gives minimum invariant subspace of observables','rep/demo.py','rep/results.json','exact finite certificates','rank of lifted matrices',['minor']),
rule('bilateral','transformation','spectral sequences','finite integer P, gate in spectral notes','Admissible bilateral filter preserves nonnegative spectral weights under stated hypotheses','spectral/run.py','spectral/cert.json','conditional algebra, finite computations checked','see spectral notes',['origin'])]
for i,x in cat.items():
 x.update(id=i,integration=x['generation'],usable='subsequent batches only',scope='own arm',negative_controls='run/rejections.json.gz',failures='run/counterexamples.json.gz',invocations='analysis/decisions.csv',applicable_to='32 exact integers from a finite integer orbit',proof_primitives=['shift','minor'] if i.startswith('L') else ['compiler'] if x['kind']=='filter' else ['minor'])
(p/'registry.json').write_text(json.dumps(dict(version=1,basis=rules,earned=cat,proposal_authority=False,case_binding='bank/data/*.json',negative_index='run/counterexamples.json.gz',other_claims=['ca/claims.json','lean/README.md','spectral/README.md','rep/README.md']),separators=(',',':'),sort_keys=True)+'\n')
