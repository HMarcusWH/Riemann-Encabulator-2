"""Check integrity, assembled ledger, proposal binding, supplied claims and independently derived outcomes."""
from graph import graph
from search import load
from replay import audit
from score import claim
from verify import require
from pathlib import Path
import subprocess
if not __debug__:raise RuntimeError('Require assertions')
subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],check=True)
audit()
require(graph()==load('data/graph.json'))
P=load('data/predictions.json');R=load('data/registry.json');U={x['id']:x for x in load('data/public.json')}
for key,r in R.items():
 ident,arm=key.split('/')
 if arm in ('cold','assisted'):h=load('data/'+arm+'.json')[ident]
 elif arm=='claim':h=claim(U[ident])
 elif arm=='transfer':
  source=next(a['source']for a in load('data/transfer.json') if a['id']==ident)
  require(R[source]['status']=='proved');h=R[source]['candidate']
 else:h=P[key]['answer']
 require(r['id']==ident and r['arm']==arm and h==r['candidate'])
print('All artifact checksums, graph and proposal bindings agree.')
