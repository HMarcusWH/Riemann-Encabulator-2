"""Deterministic requests and closed-form oracles. No solver or verifier imports."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

HERE = Path(__file__).resolve().parent
SOLVER = HERE.parents[2]/"companions/solver"
LANES = ("graded", "hidden", "product", "sum", "completion", "lag", "sweep",
         "tensor", "tower", "condition", "classes", "operad")
DEV = "RE2-11-development-1"


def raw(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",",":"))+"\n").encode()


def base(name):
    if name[0].isupper():
        path = SOLVER/f"tests/alpha11/{name}.request.json"
    else:
        path = SOLVER/f"examples/composition/{name}.json"
    q = json.loads(path.read_bytes())
    q["objective"]["formal"] = True
    return q, q["objects"][q["subject"]]


def case(lane, i, seed):
    positive, opened = i < 6, i >= 8
    word = sha256(f"{seed}/{lane}/{i}".encode()).digest()
    t = 3 + int.from_bytes(word[:3],"big")%2300
    m = 2 + word[3]%19
    sign = -1 if word[4]%2 else 1
    if lane=="graded":
        q,s=base("F2")
        a=s["source"]
        x=word[5]%7-4
        a.update(weights=[[x,x],[x,x+1]],differentials=[[["1",str(t)],["1",str(t+m)]]])
        if not positive:
            s["target"]="limit"
        reason="unit pivot leaves cokernel Z/m, finite colimit strong and zero limit impossible"
    elif lane=="hidden":
        q,s=base("CB2")
        # No scalar unit. Rows and columns 1,2 give determinant -1.
        shifted=[[["0", "0", "0"],["0",str(t),str(t+1)],["0",str(t+1),str(t+2)]],
                 [[str(m),"0","0"],["0","0","0"],["0","0","0"]]]
        s["source"]["bands"]=shifted
        if not positive:
            s["target"]="limit"
        reason="unimodular minor and one free head class"
    elif lane in ("product","completion","sum"):
        q,s=base(dict(product="CP2",completion="CM3",sum="DS1")[lane])
        b=s["source"]["bands"]
        b[0][0][1]=b[0][1][1]=str(t)
        if lane!="sum":
            b[-1][1][1]=str(sign*m)
            if not positive:
                s["target"]="limit"
            reason="C=A gives scalar residual with positive delay and free head"
        else:
            b[-1][1][1]=str(sign if positive else m)
            reason="finite support complete exactly for unit residual"
        if opened:
            b.append([["0","0"],["0","1"]])
    elif lane in ("lag","sweep"):
        q,s=base("variable_lag" if lane=="lag" else "countable_sweep")
        s.update(divisor=2+word[6]%12, slope=str(sign*t), offset=str(word[7]),
                 diagonal=str(sign if positive or opened else sign*m))
        reason="strict predecessors and a unit, or a nonsurjective zeroth coordinate"
    elif lane=="tensor":
        q,s=base("joint_tensor_lift")
        a,b=s["panels"]
        a["rhs"]=str(2*t)
        b["rhs"]=str(-t if positive else 1-t)
        reason="two odd factors force signed equations 2x=2t and -x=-t or 1-t"
    elif lane=="tower":
        if positive or opened:
            q,s=base("tower_section")
            s["maps"][0][0][0][1]=str(t)
            s["maps"][1][1][0][1]=str(sign*m)
            reason="rectangular projection and polynomial shear have explicit sections"
        else:
            q,s=base("product_difference")
            s["transition"]=str(sign*t)
            reason="alternating right side, transition has absolute value above one"
    elif lane=="condition":
        q,s=base("parametric")
        s["variables"]=[]
        s["law"].update(weights=[0 if positive else m,t], q=[word[5]+1,2])
        reason="one directed two-cycle is nilpotent exactly when a weight is zero"
    elif lane=="classes":
        if i%2==0:
            q,s=base("k0_comparison")
            s.update(left=[str(2*t+int(not positive)),"0"],right=["0",str(t)])
            reason="the single relation is P=2L, dimension separates the odd case"
        else:
            q,s=base("finite_field_prediction")
            p=(2,3,5,7,11,13,17,19,23,29,31)[word[6]%11]
            e=word[4]%3+1
            r=word[2]%5+1
            s.update(prime=p,exponent=e,degree=2*r-1,order=str(p**(e*r)-1+int(not positive)))
            reason="conditional order prediction only"
    else:
        assert lane=="operad"
        q,s=base("strict_augmentation")
        a=sign*(2+word[6]%30)
        s.update(weight=-(word[5]%128),products=[str(a),str(a*a),str(a**3+int(not positive))])
        reason="binary scalar forces the arity-four coefficient by insertion"
    if opened:
        if lane in ("sum","product","completion"):
            reason="mixed residual is outside the pinned single-delay criterion"
        elif lane=="condition":
            q["limits"]["construct_work"]=1
            reason="one work unit cannot even parse the two-state law"
        else:
            q["limits"]["max_attempts"]=1
            reason="one construction attempt cannot complete the registered graph"
    return dict(id=f"{lane}-{i}",stratum=lane,request=q,
                expected="open" if opened else "proved" if positive else "refuted",oracle=reason)


def generate(seed):
    rows=[case(lane,i,seed) for lane in LANES for i in range(10)]
    assert len(set(raw(row["request"]) for row in rows))==120
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--holdout",type=Path)
    p.add_argument("--out",type=Path,required=True)
    opt=p.parse_args()
    seed=DEV
    if opt.holdout:
        seed=opt.holdout.read_text()
        assert sha256(seed.encode()).hexdigest()==(HERE/"commitment.txt").read_text().strip()
    rows=generate(seed)
    data=b"".join(map(raw,rows))
    opt.out.write_bytes(data)
    print(sha256(data).hexdigest(),len(rows))
