"""Reproduce the compact public P17 and X01 fixture collections exactly."""

import argparse
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("p17a", "p17b", "x01")


def require(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def values(items):
    return ",".join(map(str, items)) or "-"


def dense(matrix, left, right=None):
    if right is None:
        right = left
    return sum(a * matrix[i][j] * b for i, a in enumerate(left) for j, b in enumerate(right))


def flattened(matrix):
    return values(value for row in matrix for value in row)


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def block(x, y, weight):
    return [[weight * (a*b - c*d) for b, d in zip(x,y)] for a, c in zip(x,y)]


def gram_record(name, x, y, weight, vector):
    a, b, g = dot(x,x), dot(y,y), dot(x,y)
    determinant = a*b - g*g
    witness = [a*v-g*u for u,v in zip(x,y)]
    matrix = block(x,y,weight)
    energy = dense(matrix,witness)
    require(dot(x,witness)==0 and dot(y,witness)==determinant, name)
    require(energy == -weight*determinant**2, name)
    return ("REF-P17A-"+name, "gram", ";".join((values(x),values(y),str(weight),values(vector))),
            ";".join((values((a,g,b,determinant,energy,int(energy<0),dense(matrix,vector))),
                      values(witness))))


def p17a():
    q=Fraction
    yield gram_record("FRACTIONAL", [q(1,2),1,-1], [1,q(-1,3),q(1,2)], q(7,5), [2,-1,q(1,3)])
    yield gram_record("INDEPENDENT", [1,0,0], [1,2,0], 1, [1,-1,7])
    yield gram_record("ZERO-X", [0,0], [2,0], 1, [1,0])
    yield gram_record("COLLINEAR", [1,-1,2], [-2,2,-4], 3, [0,1,1])
    yield gram_record("EMPTY", [], [], 1, [])
    yield gram_record("ZERO-WEIGHT", [1,0], [0,1], 0, [1,2])
    yield gram_record("NEGATIVE-WEIGHT", [1,0], [0,2], -2, [1,2])
    yield gram_record("NEAR-DEPENDENT", [1,1], [1,q(1001,1000)], 2, [-1,1])


def rank(rows):
    working = [[Fraction(x) for x in row] for row in rows]
    cursor = 0
    for column in range(len(working[0])):
        pivot = next((i for i in range(cursor,len(working)) if working[i][column]), None)
        if pivot is None:
            continue
        working[cursor],working[pivot] = working[pivot],working[cursor]
        for i in range(cursor+1,len(working)):
            multiplier = working[i][column] / working[cursor][column]
            working[i] = [a-multiplier*b for a,b in zip(working[i],working[cursor])]
        cursor += 1
    return cursor


def completion_record(name, matrix, pivot, vector):
    n = len(matrix)
    basis = [[int(i==j)-int(pivot==j) for j in range(n)] for i in range(n)]
    pairings = [(i,j,dense(matrix,basis[i],basis[j])) for i in range(n) for j in range(i,n)
                if i != pivot and j != pivot]
    nonzero = next((pair for pair in pairings if pair[2]),None)
    key = "REF-P17B-"+name
    args = ";".join((str(n),str(pivot),flattened(matrix),values(vector)))
    if nonzero:
        return key,"completion",args,"Nonmatching;"+values(nonzero)
    coefficients = [Fraction(matrix[i][i],2) for i in range(n)]
    require(all(matrix[i][j]==coefficients[i]+coefficients[j] for i in range(n) for j in range(n)),name)
    exact_rank=rank(matrix)
    require(exact_rank<=2,name)
    return key,"completion",args,";".join(("Complete",values(coefficients),str(exact_rank),str(dense(matrix,vector))))


def p17b():
    q=Fraction
    make=lambda a:[[u+v for v in a] for u in a]
    coefficients=[q(1,2),q(-3,2),q(2,3)]
    for pivot in range(3):
        yield completion_record(f"FRACTIONAL-{pivot}",make(coefficients),pivot,[2,-1,3])
    yield completion_record("CONSTANT",make([q(-3,4)]*3),0,[1,1,1])
    yield completion_record("ZERO",make([0,0]),1,[3,1])
    yield completion_record("SINGLETON",[[1]],0,[3])
    yield completion_record("IDENTITY-REJECTED",[[1,0],[0,1]],0,[1,-1])
    yield completion_record("PIVOT-FENCE",make([1,0,-1]),2,[1,-2,1])


def margin_record(name,x,y,weight,background):
    a,b,g=dot(x,x),dot(y,y),dot(x,y)
    w=[a*v-g*u for u,v in zip(x,y)]
    u=[b*left-g*right for left,right in zip(x,y)]
    matrix=block(x,y,weight)
    n=len(x)
    target=[[matrix[i][j]+background[i][j] for j in range(n)] for i in range(n)]
    norm=dot(w,w)
    margin=Fraction(-dense(matrix,w),norm)
    frobenius=sum(v*v for row in background for v in row)
    require(dense(matrix,u)>0 and margin>0,name)
    expected=values((norm,margin,dense(matrix,u),frobenius,dense(background,w),dense(target,w),
                     int(frobenius<margin**2),n-2))
    args=";".join((values(x),values(y),str(weight),flattened(background),flattened(target)))
    return "REF-X01-MARGIN-"+name,"margin",args,expected+";"+values(u)


def rank_one_record(name,x,y,weight):
    spanning=x if any(x) else y
    value=dense(block(x,y,weight),spanning)
    expected=values(spanning)+";"+str(value) if value<0 else "None"
    return "REF-X01-RANK-ONE-"+name,"rank_one",";".join((values(x),values(y),str(weight))),expected


def translate_record(name,diagonal,coupling):
    matrix=[[diagonal,coupling],[coupling,diagonal]]
    eigenvalues=[diagonal+coupling,diagonal-coupling]
    inertia=tuple(sum((v>0)-(v<0)==s for v in eigenvalues) for s in (1,-1,0))
    determinant=diagonal**2-coupling**2
    header=values((determinant,*inertia))
    if inertia[1]==0:
        witness="None"
    else:
        direction=([1,0] if diagonal<0 else [-coupling,1] if diagonal==0 else [-coupling,diagonal])
        energy=dense(matrix,direction)
        require(energy<0,name)
        witness=values((*direction,energy))
    return "REF-X01-TRANSLATE-"+name,"translate",f"{diagonal};{coupling}",header+";"+witness


def x01():
    q=Fraction
    yield margin_record("BELOW",[1,0],[1,2],1,[[1,0],[0,3]])
    yield margin_record("EQUALITY",[1,0],[1,2],1,[[0,0],[0,4]])
    yield margin_record("DIRECT-ONLY",[1,0],[1,2],1,[[9,0],[0,-1]])
    yield margin_record("FRACTIONAL",[q(1,2),1,0],[1,q(-1,2),1],q(2,3),
                        [[1,q(1,2),0],[q(1,2),1,0],[0,0,-2]])
    yield rank_one_record("ZERO-X",[0,0],[2,0],1)
    yield rank_one_record("COLLINEAR",[1,2],[2,4],q(1,2))
    yield rank_one_record("NONNEGATIVE",[1,2],[0,0],1)
    for d in range(-2,3):
        for c in range(-2,3):
            yield translate_record(f"{d+2}{c+2}",d,c)
    yield translate_record("FRACTIONAL",q(1,2),q(3,4))
    yield translate_record("FRACTIONAL-TIE",q(2,3),q(-2,3))


def run(write=False, packages=PACKAGES):
    for package in packages:
        cases = list({"p17a":p17a,"p17b":p17b,"x01":x01}[package]())
        require(len({case[0] for case in cases})==len(cases),"duplicate fixture ID")
        raw="# case\toperation\targuments\texpected\n"+"".join("\t".join(row)+"\n" for row in cases)
        file=ROOT/f"tests/fixtures/{package}-production.tsv"
        if write:
            file.write_bytes(raw.encode("utf-8"))
        require(file.read_bytes()==raw.encode("utf-8"),package+" fixture mismatch")
        for identifier,*_ in cases:
            print(f"REFERENCE_CASE {identifier}: PASS")
        print(f"PASS: {len(cases)} independent {package} production fixtures")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="regenerate checked-in fixtures")
    parser.add_argument("--package",choices=PACKAGES,action="append")
    options=parser.parse_args()
    run(options.write,options.package or PACKAGES)
