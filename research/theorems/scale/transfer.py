"""Transfer of the discovered additive statistic to a hierarchical Gibbs chain."""
import sys,time,resource,json
def block(j,a,b):
    # Full ordered pairs 00,01,10,11. Variation is per 2-adic level.
    M=(2+j%2, 1+(2*j+1)%4, 1+(j+1)%4, 2+(j+1)%3)
    return M,(0,0,M[2]*a,M[3]*(a+b))
def mul(A,B):
    p,q,r,s=A;x,y,z,w=B
    return (p*x+q*z,p*y+q*w,r*x+s*z,r*y+s*w)
def join(X,Y):
    A,D=X;B,E=Y
    return mul(A,B),tuple(u+v for u,v in zip(mul(D,B),mul(A,E)))
def contract(m,a,b,rec):
    state=((1,0,0,1),(0,0,0,0))
    blocks=[block(j,a,b) for j in range(m+1)]
    if rec:
        for j in range(m):state=join(join(state,blocks[j]),state)
        mass=sum(state[0])
        state=join(state,blocks[m])
    else:
        for i in range(1,1<<m):
            j=(i&-i).bit_length()-1
            state=join(state,blocks[j])
        mass=sum(state[0])
        state=join(state,blocks[m])
    T,D=state
    return T[0]+T[3],D[0]+D[3],mass
def run(a,b,t):
    ans={};rows=[]
    for m in [2,3,4,8,10,11,12,13,14,15]:
        for rec in ((True,False) if t==1 else (False,True)):
            start=time.perf_counter_ns()
            result=contract(m,a,b,rec)
            elapsed=time.perf_counter_ns()-start
            key=str(m);v=list(map(hex,result))
            if key in ans:assert ans[key]==v
            else:ans[key]=v
            rows.append(dict(pass_id=t,m=m,method='reuse' if rec else 'sequential',joins=(2*m+1 if rec else 1<<m),ns=elapsed,
                z_bits=result[0].bit_length(),s_bits=result[1].bit_length(),process_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    return dict(answers=ans,rows=rows)
if __name__=='__main__':print(json.dumps(run(*map(int,sys.argv[1:]))))
