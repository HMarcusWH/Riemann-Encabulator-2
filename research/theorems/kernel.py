"""Post-selection test. A modeller chose the target and degree, not the answer coefficients."""
from search import *
from itertools import product
from math import prod
def run():
 import sympy as s
 X=s.symbols('x y a b')
 def gap(x,y,a,b):
  return (1+x*x+y*y)*(1+a*a+b*b)-(1+x*a+y*b)**2-(y*a-x*b)**2
 B=[e for e in product(range(3),repeat=4) if sum(e)<=2]
 def mon(x):return [prod(t**j for t,j in zip(x,e)) for e in B]
 A=[mon(v)+[gap(*v)] for v in product((-1,0,1),repeat=4)]
 engine=Engine()
 r=engine.run(dict(kind='kernel',rows=A,cols=len(B)+1));engine.close()
 z,=r['answer'];v=list(map(int,z));assert v[-1]!=0
 p=sum(i*t for i,t in zip(v,mon(X)))
 assert s.expand(p+v[-1]*gap(*X))==0
 assert s.expand(p+v[-1]*((X[0]-X[2])**2+(X[1]-X[3])**2))==0
 for u in range(len(v)):
  w=v[:];w[u]+=1
  assert s.expand(sum(i*t for i,t in zip(w,mon(X)+[gap(*X)])))!=0
 r.pop('ns')
 return dict(kernel=r,powers=B,relation=str(-p/v[-1]),mutations=len(v))
if __name__=='__main__':dump(sys.argv[1],run())
