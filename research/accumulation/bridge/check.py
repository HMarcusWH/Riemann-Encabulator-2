"""All-cycle potential identity over the full binary de Bruijn graph."""
def check(rule,r,f):
 R=r+2
 def edge(u):
  x=format(u,'0%db'%R)
  y=''.join(str((rule>>int(x[j:j+3],2))&1)for j in range(r))
  return f[int(y,2)]-f[int(x[1:-1],2)]
 m=2**(R-1)
 weight=[edge(i)for i in range(2*m)]
 # Unique chosen path from zero using the bits of the endpoint, leading zeros included.
 phi=[sum(weight[j>>k] for k in range(R-1)) for j in range(m)]
 return all(phi[j%m]-phi[j//2]==w for j,w in enumerate(weight))
def witness(rule,r,f,x):
 u=lambda i:(x*(2+(r+1)//len(x)))[i:i+r]
 y=''.join(str((rule>>(4*int(x[j-1])+2*int(x[j])+int(x[(j+1)%len(x)])))&1) for j in range(len(x)))
 def value(z):
  t=z*(2+r//len(z));return sum(f[int(t[j:j+r],2)]for j in range(len(z)))
 return x.count('1')>=0 and len(x)==4*(x+x[0]).count('10') and value(x)!=value(y)
