"""Fresh process with no seed/labels or reference file arguments."""
from common import read,write,csvout,sys,Path
import solver,resource,platform,os,tracemalloc,random,gc
from itertools import product

def run(source,path,lib,j):
    solver.load(lib)
    records=read(source)
    order=list(records)
    rng=random.Random(170009+j)
    rng.shuffle(order)
    routes=list(product(('enc','formula','python'),('poly','group','contract')))
    rows=[];answers={};peaks=[]
    for name in order:
        sites=records[name]
        rng.shuffle(routes)
        ref=None
        for r in range(-1,5):
            routes=routes[4:]+routes[:4]
            for engine,kind in routes:
                *result,dts=solver.solve(sites,engine,kind)
                if ref is None:ref=result
                if ref!=result:raise ValueError('routes disagree')
                if r>=0:
                    rows.append(dict(id=name,engine=engine,kind=kind,round=r,
                        **dict(zip(('discovery','init','query','verify','whole'),dts))))
        proof,rank,answer=ref
        answers[name]=[proof,rank,hex(answer)]
        for engine,kind in routes:
            gc.collect()
            tracemalloc.start()
            solver.solve(sites,engine,kind)
            peak=tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            peaks.append(dict(id=name,engine=engine,kind=kind,peak_B=peak))
    csvout(path/'times.csv',rows)
    csvout(path/'memory.csv',peaks)
    write(path/'predictions.json.gz',answers)
    write(path/'meta.json',dict(affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
        platform=platform.platform(),maxrss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        rounds=5,clock='perf_counter_ns',warmup=1))

if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
