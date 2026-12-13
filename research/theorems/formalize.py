"""Emit proof terms for every certified matrix model, without using precomputed orbit values."""
from pathlib import Path
import json,sys
def lin(c,vs):
 return ' + '.join(f'({z} : Int) * ({u})' for z,u in zip(c,vs) if int(z)) or '(0 : Int)'
def mv(c,A):return [sum(y*z for y,z in zip(c,t)) for t in zip(*A)]
def theorem(k,l,v):
 n=len(l['A']);r=len(v)-1;A=l['A'];c=l['c']
 X=[f'x{i}' for i in range(n)];u=[f'{z} t' for z in X]
 name='orbit_'+k
 stmt=f"theorem {name} ({' '.join(X)} : Nat → Int)\n"
 for j,row in enumerate(A):stmt+=f'    (h{j} : ∀ t, x{j} (t+1) = {lin(row,u)})\n'
 forms=[]
 for j in range(r+1):forms.append(lin(c,u));c=mv(c,A)
 stmt+='    (n : Nat) :\n    '+lin(v,[forms[0].replace(' t',f' (n+{j})') for j in range(r+1)])+' = 0 := by\n'
 for j,expr in enumerate(forms):stmt+=f'  let f{j} := fun t : Nat => {expr}\n'
 stmt+='  change '+lin(v,[f'f0 (n+{j})' for j in range(r+1)])+' = 0\n'
 for j in range(r):
  stmt+=f'  have e{j} (t : Nat) : f{j} (t+1) = f{j+1} t := by\n    dsimp only [f{j}, f{j+1}]\n    simp only ['+', '.join('h'+str(q) for q in range(n))+']\n    omega\n'
 for j in range(1,r+1):
  if v[j]:
   stmt+='  rw ['+', '.join(f'e{i} (n+{j-i-1})' for i in range(j))+']\n'
 stmt+='  dsimp only ['+', '.join(f'f{i}' for i in range(r+1) if v[i])+']\n  omega\n'
 return stmt+f'#print axioms {name}\n'
def run(root,out):
 get=lambda n:json.loads((Path(root)/(n+'.json')).read_text())
 P=get('registry');Y=get('private')
 text='import Init\nset_option maxHeartbeats 4000000\nset_option linter.unusedSimpArgs false\nset_option linter.unusedVariables false\n'
 for y in Y:
  k=y['id'];z=P[k+'/native']
  if z['status']=='proved' and y.get('law',{}).get('type')=='matrix':
   text+=theorem(k,y['law'],list(map(int,z['candidate']['v'])))
 Path(out).write_text(text)
if __name__=='__main__':run(*sys.argv[1:])
