"""Synthetic divided differences. Preserve the power-sum oracle independently of the direct source."""
from argparse import ArgumentParser
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT/"verification"))
from check_solver_calculus_operator import large

PANEL = ROOT/"qa/calculus/secant.json"
SIZES = (257,1025,4097,34423)


def require(ok, label):
    if not ok:
        raise ValueError(label)


class Budget:
    bits = 65536
    used = 0

    def charge(self, n):
        self.used += n
        require(self.used <= 1_000_000_000, "independent work limit")


def verify(n, rows, expected):
    require(len(rows) == n == expected["coordinates_checked"],"row count")
    require(sha256(b"".join(row+b"\n" for row in rows)).hexdigest()==expected["rows_sha256"],"row digest")
    bits = expected["convolution_bits"]
    unit = 1 << bits
    k = n//2
    xs = range(-k,k+1)
    v = [(37*i*i+17*i+1)%101-50 for i in xs]
    d = [3*i*i+4 for i in xs]
    psi = [i**3+3*i for i in xs]
    budget = Budget()
    start = time.perf_counter_ns()
    y, error = large(d,psi,v,bits,budget)
    review = time.perf_counter_ns()-start
    require(error == Q(expected["max_radius"]), "independent radius")
    a,b,c = (sum(x**j*t for x,t in zip(xs,v)) for j in range(3))
    norm = sum(map(abs,v))
    mixed = sum(abs(p*t) for p,t in zip(psi,v))
    dense_ns = 0
    for j,line in enumerate(rows):
        i,exact,center,radius = map(int,line.split())
        require(i==xs[j] and exact==(i*i+3)*a+i*b+c+v[j],"power sum")
        if n <= 1025:
            start = time.perf_counter_ns()
            dense = sum((d[j] if i==z else (psi[j]-psi[h])//(i-z))*v[h] for h,z in enumerate(xs))
            dense_ns += time.perf_counter_ns()-start
            require(dense==exact,"dense action")
        require(center == y[j]*unit and radius == abs(psi[j])*norm+mixed,"packed action")
        require(abs(center-exact*unit)<=radius and 2*radius<unit,"enclosure")
        require(abs(2*unit*d[j]*v[j]-center-exact*unit)>radius,"orientation control")
    return dict(checked=n,proof_bytes=sum(len(row)+1 for row in rows),
                rows_sha256=expected["rows_sha256"],max_radius=str(error),max_width=str(2*error),
                work=budget.used,review_ns=review,dense_ns=dense_ns or None)


def measure(n, binary, out, samples, expected):
    usage = out/f"{n}-usage.json"
    storage = out/f"{n}.txt"
    with storage.open("xb") as file:
        subprocess.run([sys.executable,"-IB",HERE/"monitor.py","--out",usage,"--pin",binary,
                        "--pin",PANEL,"--track",storage,"--",binary,"--rows","--repeat",str(samples+1),
                        "--size",str(n)],check=True,stdout=file)
    records = storage.read_bytes().splitlines()
    result = verify(n,records[:n],expected)
    checked = [list(map(int,line.split()[1:])) for line in records[n:] if line.startswith(b"CHECKED ")]
    layout, = [list(map(int,line.split()[1:])) for line in records[n:] if line.startswith(b"LAYOUT ")]
    require(len(records)==n+samples+2 and len(checked)==samples+1 and layout[0]==n,"sample coverage")
    for size,setup,action,review,work,bad,radius in checked:
        require(size == n == bad and work==result["work"] and min(setup,action,review)>0, "work or timing")
        require(Q(radius,1<<expected["convolution_bits"])==Q(result["max_radius"]),"raw radius")
    rss = json.loads(usage.read_bytes())
    require(rss["returncode"]==0 and 0 < rss["sampled_peak_sum_rss_bytes"] < (2<<30),"RSS threshold")
    warm = [z[2] for z in checked[1:]]
    center = median(warm)
    result.update(input_bits=layout[1],max_output_bits=layout[2],five_vector_storage_bytes=layout[3],
                  fractional_bits=128,setup_ns=checked[0][1],cold_action_ns=checked[0][2],warm_action_ns=warm,
                  warm_median_ns=center,warm_mad_ns=median(abs(t-center) for t in warm),
                  oracle_ns=[z[3] for z in checked],rss=rss)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--samples",type=int,choices=range(5,31),default=5)
    parser.add_argument("--size",type=int,choices=SIZES)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    panel = json.loads(PANEL.read_bytes())
    require(tuple(row["n"] for row in panel)==SIZES,"reference sizes")
    data = dict(format="secant-action/v1",python=platform.python_version(),rows={},complete=False)
    for expected in panel:
        n = expected["n"]
        if args.size and n!=args.size:
            continue
        row = measure(n,args.binary.resolve(strict=True),args.out,args.samples,expected)
        data["rows"][str(n)] = row
        print(n,row["work"],row["warm_median_ns"],row["review_ns"],flush=True)
        data["complete"] = len(data["rows"])==len(SIZES)
        (args.out/"summary.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    main()
