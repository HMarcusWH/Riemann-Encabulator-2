"""Independent, goal-bound rational checker. No solver or Rust imports."""
import json,sys,hashlib,math,copy,re
from pathlib import Path
def require(ok):
    if not ok: raise ValueError('invalid proof or goal')
def load(path):
    def pairs(items):
        d=dict(items);require(len(d)==len(items));return d
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs)
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(encode(x)).hexdigest()
def integer(s):
    require(type(s) is str and len(s)<=5000 and re.fullmatch(r'0|-?[1-9][0-9]*',s))
    x=int(s);require(x.bit_length()<=16384);return x
def vector(v,n):
    require(type(v) is list and len(v)==n);return [integer(x) for x in v]
def matrix(m,r,n):
    require(type(m) is list and len(m)==r);return [vector(v,n) for v in m]
def source(src):
    require(set(src)=={'id','n','C','x','A'} and type(src['id']) is str)
    n=src['n'];require(type(n) is int and 1<=n<=128 and 1<=len(src['C'])<=128 and 1<=len(src['A'])<=20)
    return [matrix(a,n,n) for a in src['A']],matrix(src['C'],len(src['C']),n),vector(src['x'],n)
def times(v,M,n):
    out=[0]*n
    for a,row in zip(v,M,strict=True):
        if a:
            for j,b in enumerate(row):
                if b:out[j]+=a*b
    return out
def independent(rows,p,actions=(),stop=None):
    # Independent lower bound over a prime field. A spanning set of right
    # histories is expanded from a reduced row queue, not raw construction rows.
    piv={}; queue=list(rows);i=0
    while i<len(queue):
        v=queue[i];i+=1
        v=[x%p for x in v] if p else v[:]
        for j in range(len(v)):
            a=v[j]
            if not a:continue
            if j in piv:
                q=piv[j]
                if p:v=[(b-a*d)%p for b,d in zip(v,q)]
                else:
                    v=[q[j]*b-a*d for b,d in zip(v,q)];g=math.gcd(*v)
                    if g>1:v=[b//g for b in v]
            else:
                if p:
                    z=pow(a,-1,p);v=[x*z%p for x in v]
                piv[j]=v
                if len(piv)==stop:return stop
                queue.extend(times(v,m,len(v)) for m in actions);break
    return len(piv)
def scaled(v,r):
    require(type(v) is list and len(v)==2)
    d=integer(v[0]);a=vector(v[1],r);require(d>0 and math.gcd(d,*a)==1);return d,a
def matvec(a,x):
    return [sum(i*j for i,j in zip(row,x,strict=True)) for row in a]
def mul(a,x):
    result=[]
    for d,v in a:
        q,r=divmod(sum(i*j for i,j in zip(v,x,strict=True)),d);require(r==0);result.append(q)
    return result
def check(src,receipt,allow_larger=False):
    require(set(receipt)=={'goal','cert','y'} and receipt['goal']==digest(src))
    a,c,x=source(src);n=len(x);b=receipt['cert']
    require(set(b)=={'kind','rank','W','R','G'} and b['kind'] in ('identity','partition','krylov','stock'))
    r=b['rank'];require(type(r) is int and 0<=r<=n)
    w=matrix(b['W'],r,n)
    require(len(b['R'])==len(c) and len(b['G'])==len(a) and all(len(z)==r for z in b['G']))
    h=[[scaled(v,r) for v in m] for m in b['G']]
    l=[scaled(v,r) for v in b['R']]
    if b['kind']=='partition':require(all(z in (0,1) for row in w for z in row) and all(sum(w[i][j] for i in range(r))==1 for j in range(n)))
    if b['kind']=='identity':require(r==n and all(x==int(i==j) for i,t in enumerate(w) for j,x in enumerate(t)))
    for (d,v),row in zip(l,c):
        require(times(v,w,n)==[d*t for t in row])
    for op,m in zip(a,h):
        for row,(d,v) in zip(w,m):
            require(times(v,w,n)==[d*t for t in times(row,op,n)])
    # A modular lower bound equal to r plus the rational identities proves equality.
    # A bad prime or larger-than-needed partition triggers exact integer elimination.
    rank=independent(c,2147483647,a,r)
    if rank!=r:rank=independent(c,None,a,r)
    require(rank==r or (allow_larger and b['kind']=='partition' and rank<r and independent(w,None)==r))
    require(type(receipt['y']) is list and len(receipt['y'])==2)
    for i,t in enumerate((8,16)):
        y=matvec(w,x)
        for j in range(t):y=mul(h[0 if not i else j%len(h)],y)
        require(mul(l,y)==vector(receipt['y'][i],len(c)))
    return rank
def corrupt(src,rec,allow):
    def bad(q,v):
        try:check(q,v,allow)
        except (ValueError,TypeError):return 1
        raise AssertionError('modified claim accepted')
    s=0
    for kind in ('rank','basis','transition','output','answer','source','binding'):
        v=copy.deepcopy(rec);z=v['cert'];q=copy.deepcopy(src)
        def bump(row):row[0]=str(int(row[0])+1)
        if kind=='rank':z['rank']+=1
        elif kind=='basis' and z['rank']:bump(z['W'][0])
        elif kind=='transition' and z['rank']:bump(z['G'][0][0][1])
        elif kind=='output' and z['rank']:bump(z['R'][0][1])
        elif kind=='answer':bump(v['y'][0])
        elif kind=='source':bump(q['A'][0][0])
        else:v['goal']='0'*64
        s+=bad(q,v)
    return s
if __name__=='__main__':
    sys.set_int_max_str_digits(6000)
    inputs={r['id']:r for r in load(sys.argv[1])}
    ar=load(sys.argv[2]);count=neg=0
    require(set(ar)==set(inputs))
    for name,receipts in ar.items():
        for method,v in receipts.items():
            if 'cert' not in v:continue
            allow=method=='partition'
            check(inputs[name],v,allow);count+=1
            if method=='portfolio':neg+=corrupt(inputs[name],v,allow)
    print(count,'certificates checked and',neg,'alterations rejected')
