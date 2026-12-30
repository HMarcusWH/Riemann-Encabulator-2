"""Wire contract for offline direct-source construction and a finite secant action."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

FORMAT = "encabulator/weil-action-v1"
PIN = "f2df1d937f1da73bd216174cf21344da90aeea81"
UNIT = 1 << 116
KERNEL = 1 << 128
PAIR_CAP = 200_000_000
VECTOR_CAP = 17_211
CUTOFF_CAP = 250_000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",",":")).encode()+b"\n"


def digest(obj):
    return hashlib.sha256(raw(obj)).hexdigest()


def read(path, size=1_000_000):
    def pairs(items):
        mapping = dict(items)
        require(len(mapping) == len(items), "duplicate key")
        return mapping

    def refuse(_):
        raise ValueError("noninteger numeric token")
    with path.open("rb") as file:
        data = file.read(size+1)
    require(len(data) <= size, "payload size limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_float=refuse, parse_constant=refuse)


def fraction(x):
    require(type(x) is str and 0 < len(x) <= 256, "rational syntax")
    # Reject decimal/scientific forms before invoking Fraction.
    require(x.isascii() and set(x) <= set("-/0123456789"), "rational alphabet")
    value = Q(x)
    require(str(value) == x, "rational normalization")
    return value


def bounded(i, lo, hi):
    return type(i) is int and lo <= i <= hi


def validate(q):
    require(type(q) is dict and set(q) == {"format","source","vector","limits"}
            and q["format"] == FORMAT, "action envelope")
    source = q["source"]
    require(type(source) is dict and set(source) == {"revision","basis","aperture","K","formula","shift"}
            and source["revision"] == PIN and source["basis"] == "centered-unit"
            and source["formula"] in ("direct-4.4","printed-4.14")
            and bounded(source["K"],1,VECTOR_CAP), "source contract")
    shift = fraction(source["shift"])
    require(abs(shift) <= 4096 and shift.denominator.bit_length() <= 80, "shift limit")
    aperture = source["aperture"]
    require(type(aperture) is dict and len(aperture) == 1, "aperture")
    if "log_integer" in aperture:
        require(bounded(aperture["log_integer"],55,CUTOFF_CAP), "event cutoff")
    else:
        require("rational" in aperture, "aperture form")
        a = fraction(aperture["rational"])
        require(4 <= a <= 13 and a.denominator.bit_length() <= 80, "aperture range")
    limits = q["limits"]
    require(type(limits) is dict and set(limits) == {"event_work","action_work"}
            and bounded(limits["event_work"],1,PAIR_CAP+CUTOFF_CAP)
            and bounded(limits["action_work"],1,1_000_000_000), "work limits")
    require(type(q["vector"]) is list and len(q["vector"]) == 2*source["K"]+1
            and all(bounded(x,-(1<<30),1<<30) for x in q["vector"]), "integer vector")
    # Reject requests which cannot pay even for the known operands before building a source.
    n = len(q["vector"])
    minimum_bits = 128+2*max(abs(x).bit_length() for x in q["vector"])+n.bit_length()+5
    require(2*n*(1+n.bit_length())*((minimum_bits+31)//32) <= limits["action_work"],
            "insufficient minimum action work")


def example(k, aperture, shift="0", formula="direct-4.4"):
    request = dict(format=FORMAT, source=dict(revision=PIN, basis="centered-unit", aperture=aperture,
                   K=k, formula=formula, shift=shift),
                   vector=[(37*i*i+17*i+1)%101-50 for i in range(-k,k+1)],
                   limits=dict(event_work=PAIR_CAP+CUTOFF_CAP,action_work=1_000_000_000))
    validate(request)
    return request


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--modes",type=int,required=True)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--log-integer",type=int)
    group.add_argument("--rational")
    cli.add_argument("--formula",default="direct-4.4")
    cli.add_argument("--shift",default="0")
    args = cli.parse_args()
    require(1 <= args.modes <= VECTOR_CAP,"mode limit")
    specification = (dict(rational=args.rational) if args.rational is not None
                     else dict(log_integer=args.log_integer))
    with args.out.open("xb") as file:
        file.write(raw(example(args.modes,specification,args.shift,args.formula)))
