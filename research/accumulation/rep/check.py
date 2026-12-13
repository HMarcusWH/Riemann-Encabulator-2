import sympy as s
def need(q):
 if not q:raise ValueError('rejection')
def scaled(rows):
 return s.Matrix([[s.Rational(int(i),int(den))for i in row]for den,row in rows])
def check(A,C,cert,inputs):
 W=s.Matrix([[int(i)for i in r]for r in cert['W']]);r=W.rows
 need(len(A)==len(cert['G'])and W.cols==C.cols and r==cert['rank'])
 need(scaled(cert['R'])*W==C)
 for m,q in zip(A,cert['G']):need(scaled(q)*W==W*m)
 # No closure solver. A recorded minor of actual observable words attains rank r.
 need(len(inputs)==r and W.rank()==r)
 ws=[]
 for i,word in inputs:
  v=C[i,:]
  for j in word:v=v*A[j]
  ws.append(v)
 M=s.Matrix.vstack(*ws);J=M.rref()[1];need(len(J)==r)
 det=M.extract(list(range(r)),J).det();need(det!=0)
 return dict(pivots=list(J),minor=str(det))
