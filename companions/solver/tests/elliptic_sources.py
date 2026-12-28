"""Regenerate the nine elliptic domain examples from a trusted BS #56 checkout.

    python3 -IB companions/solver/tests/elliptic_sources.py BS_PATH NEW_DIR

No source files are imported by the solver at runtime. Use a reviewed checkout.
"""
from pathlib import Path
import json
import sys
import subprocess
from itertools import combinations, permutations

def emit(root,kind,method,**payload):
    data=dict(format="encabulator/solver-goal-v1",kind=kind,method=method,**payload)
    (root/(method+".json")).write_text(json.dumps(data,separators=(",",":"))+"\n")

def strings(x):
    return [strings(u) for u in x] if isinstance(x,(tuple,list)) else str(x)

def main(bs,output):
    if not __debug__:
        raise ValueError("assertions required in research checkout")
    if subprocess.check_output(["git","-C",bs,"rev-parse","HEAD"],text=True).strip()!="d155398c7563dec22581098e3346fc12f9fbb527":
        raise ValueError("expected BS #56")
    if subprocess.check_output(["git","-C",bs,"status","--porcelain"]):
        raise ValueError("use a clean checkout")
    sys.path.insert(0,str(bs/"roadmap"))
    import strict_grids as sg
    output.mkdir()
    left,right=sg.inverse_data()
    n=tuple(range(6))
    t={(i,j):sg.entry(left[i],right[j]) for i,j in permutations(n,2)}
    def frame(rows,cols,tie=False):
        x=[t[i,j] for i in rows for j in cols]
        if tie:x[0]=sg.pl.combine(x[0],sg.PIVOT,1)
        return strings([sg.PIVOT,*x])
    four=[frame([j for j in range(4) if j!=i],[4,5,i]) for i in range(4)]
    tied=frame([0,2,3],[4,5,1],True)
    emit(output,"array.signed","marked_minor_faces",frames=[tied])
    emit(output,"array.pool","compatible_pool",frames=four,columns=list(range(4)),weights=[1,-1,1,-1],rows="all",target_rows="top")
    emit(output,"elliptic.repair","separator_enlargement",frames=four,columns=[0,1,2],weights=[1,-1,1,-1],rows="all",target_rows="all")
    def family(tied):
        frames=[]
        weights=[]
        free=n[1:5] if tied else n
        for r in combinations(free,2 if tied else 3):
            c=[i for i in free if i not in r]
            a,b=([0,*r],[5,*c]) if tied else (r,c)
            frames.append(frame(a,b,tied))
            weights.append(sg.parity([*r,*c]))
        return dict(frames=frames,weights=weights)
    emit(output,"elliptic.block_image","order_six_blocks",**family(True))
    emit(output,"elliptic.repair","prepared_signed_grid",**family(False),columns=list(range(20)),rows="sigma",target_rows="lower")
    emit(output,"elliptic.terminal_member","terminal_comparison",pivot=strings(sg.PIVOT),lifts=strings(list(t.values())))
    # The six basis functions in roadmap/TERMINAL-FLAGS.md and terminal_flags.py, §4.
    basis=[[[3,5,2],[7,4,1]],[[4,1,3],[2,1]],[[1,4,7],[3,5]],[[7,2,1],[6,3]],[[1,3,8],[4,7]],[[6,5,4],[1,2]]]
    src=[[sg.pl.combine(sg.PIVOT,basis[1],t),*basis] for t in (1,2,3)]
    emit(output,"elliptic.terminal_member","joint_terminal_flags",sources=strings(src),weights=[1,-3,2],columns=[0,1,2],rows='all',target_rows='all')
    emit(output,"symbols.relation","symbol_templates",weight=2,tuples=[["2","3"]],target=[["2",1],["3",-1],["3/2",1],["3/4",-1],["1/2",1]],columns=[0])
    x=[[0,1],[]]
    y=[[],[1]]
    emit(output,"curve.project","both_planes",matrix=strings([[[1],[]],[[],[]],x,y,[[],[]],[[1],[]],y,[[0,0,1],[]]]))

if __name__=="__main__":
    main(*(Path(t).resolve() for t in sys.argv[1:]))
