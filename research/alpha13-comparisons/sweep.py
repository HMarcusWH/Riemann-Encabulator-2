"""Additional finite coverage, same synthetic source and epsilon=1/4 at every level."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from c06 import peer


def sweep():
    rows = []
    for r in range(5,29):
        q = dict(peer.request(),origin=r,cap=r,after_X=0,epsilon_den=4)
        proof = peer.produce(q)
        outcome = peer.review(q,proof)
        if not outcome["objective_met"] or outcome["level"]!=r:
            raise ValueError(f"unestablished objective at level {r}")
        e,g = proof["energy"],proof["green"]
        rows.append(dict(r=r,events=e["events"],K=proof["scale"]["K"],full=e["full"],
                         positive=e["positive"],extra=g["extra"],short_squared=g["short_squared"],
                         q=g["q"],distinct=e["positive"][1]<e["full"][0]))
    if [t["r"] for t in rows if t["distinct"]]!=[28]:
        raise ValueError("unexpected sign-separation threshold on this panel")
    swapped = Fraction(rows[-1]["positive"][1],e["grid"])
    bogus = peer.green.produce(28,swapped)
    try:
        peer.green.review(28,swapped,bogus)
    except ValueError as exc:
        if str(exc)!="underpaid full energy":
            raise
    else:
        raise ValueError("energy substitution accepted")
    return dict(denominator=e["grid"],epsilon="1/4",source="synthetic",rows=rows,
                regenerated_wrong_q=bogus["q"],rejected="underpaid full energy")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    opts = parser.parse_args()
    with opts.out.open("x",encoding="utf-8") as f:
        json.dump(sweep(),f,indent=2,sort_keys=True)
        f.write("\n")
