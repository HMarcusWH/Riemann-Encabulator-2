"""Merge registered dependencies and analytic proof modules. Reject unknown parents and cycles."""
from search import *
from score import validate_dag
def graph():
 nodes=load('data/dependencies.json')
 def add(name,*args):nodes.append([name,list(args)])
 R=load('data/registry.json');F=load('data/followup.json')
 for k in load('data/bm.json'):add(k+'/BM',k+'/input',k+'/law')
 for k in F:add(k+'/refinement',k+'/native/result',k+'/input',k+'/law')
 for k,z in R.items():
  if z['arm']=='native' and z['proof'] and z['proof']['rule']=='Cayley-Hamilton':add(k+'/lean',k+'/proposal',z['id']+'/law')
 for name in ['B.truth','hierarchy','finite.data','prior-art','spectral.grid']:add(name)
 add('B.law','B.truth');add('B.choice','B.law');add('B.pair','B.choice','B.truth')
 add('B.mixed','B.pair','B.truth');add('B.connect','B.pair');add('B.directed','B.mixed','B.connect')
 add('B.pressure','hierarchy');add('B.expected','hierarchy','B.law')
 add('B.traffic','B.truth');add('B.critical','B.traffic','B.law');add('B.continuous','B.critical')
 add('B.join','B.critical');add('B.upper','B.join');add('B.lower','B.truth');add('B.order','B.lower','B.upper')
 add('B.falsification','B.order','finite.data')
 add('gap.native','spectral.grid')
 spec=load('spectral/claims.json');pending={z[0]:z[3] for z in spec}
 while pending:
  old=len(pending)
  for name,deps in list(pending.items()):
   if all(q not in pending for q in deps):add('Z.'+name,*['Z.'+i for i in deps]);del pending[name]
  if len(pending)==old:raise ValueError('cycle')
 # The assisted context also saw unscreened native proposals, never their judgments.
 for node,deps in nodes:
  if node.endswith('/assisted/proposal'):deps.append(node.split('/')[0]+'/native/proposal')
 ordered=[];seen=set()
 while nodes:
  n=len(nodes);todo=[]
  for node,deps in nodes:
   if all(p in seen for p in deps):ordered.append([node,deps]);seen.add(node)
   else:todo.append([node,deps])
  if n==len(todo):raise ValueError("unknown premise or circular dependency")
  nodes=todo
 validate_dag(ordered);return ordered
if __name__=='__main__':
 a=graph();print(len(a));dump('data/graph.json',a)
