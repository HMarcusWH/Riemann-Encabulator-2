"""Independent row-action, residual and rank checks on pre-scoring models."""
def must(ok):
    if not ok:
        raise ValueError('Fixture admission failed')

def det_mod(a, p):
    a = [[v%p for v in r] for r in a]
    r = len(a)
    det = 1
    for j in range(r):
        k = next((i for i in range(j, r) if a[i][j]), None)
        if k is None:
            return 0
        if j != k:
            a[j], a[k] = a[k], a[j]
            det = -det
        v = a[j][j]
        det = det*v%p
        inv = pow(v, -1, p)
        for i in range(j+1, r):
            t = inv*a[i][j]%p
            for h in range(j+1, r):
                a[i][h] = (a[i][h] - t*a[j][h])%p
    return det

def admit(y):
    M, a, b, terms, v = (y[k] for k in ['A', 'x', 'c', 'train', 'reference'])
    d = len(M)
    r = len(v)-1
    must(1 <= r <= d <= 16 and len(terms) == 32 and v[-1] == 1)
    must(all(len(z) == d for z in M+[a,b]))
    must(all(type(h) is int for z in M+[a,b,terms,v] for h in z))
    for term in terms:
        must(term == sum(ai*bi for ai,bi in zip(a,b)))
        b = [sum(w*z for w,z in zip(b,col)) for col in zip(*M)]
    def holds(coeffs):
        return all(sum(z*w for z,w in zip(coeffs, terms[t:])) == 0 for t in range(d))
    must(holds(v) and not holds([v[0]+1]+v[1:]))
    H = [terms[i:i+r] for i in range(r)]
    if not any(det_mod(H, p) for p in [2147483647, 1000000007, 1000000009]):
        from sympy import Matrix
        must(Matrix(H).det(method='bareiss') != 0)

def batchcheck(bank):
    must(len(bank)==11 and list(map(len,bank)) == [8]*10 + [50])
    allrows = sum(bank,[])
    must(len(set(y['id'] for y in allrows)) == len(allrows))
    must(len(set(tuple(y['train']) for y in allrows)) == len(allrows))
    must(not set(y['family'] for y in sum(bank[:-1],[])) & set(y['family'] for y in bank[-1]))
    for y in allrows:
        admit(y)
    twins = [y['train'] for y in bank[-1] if y['family']=='Late feedback']
    must(len(twins)==5 and len(set(tuple(v[:31]) for v in twins))==1)
    must(len(set(v[31] for v in twins)) == len(twins))
