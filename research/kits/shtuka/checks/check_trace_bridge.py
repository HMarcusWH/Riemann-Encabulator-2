"""Finite trace observations through the RE2 discovery reviewers at 4dddfd11.

python3 -IBS check_trace_bridge.py --re2 /path/to/RE2

The five-model menu tests a single next observation. The observable and
quotient problems instead concern the entire rational state space.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


PINS = {
    "companions/discovery/verify.py": "bb6b89b96df24b1ee022c48ee5f8480b40cb3464704359f838e3ca521232aba4",
    "companions/discovery/operator_words.py": "0db73e15eff09c873a94faf60f3056a7306d020680896789228990aac5abfdce",
    "companions/discovery/distinguish_models.py": "438fd41ac63a842d313b5757a8e830c486d5b0307aba899c988e71247aa54ff6",
    "verification/check_operator_words.py": "ee0487835982cc6c4af2a1e21bfd2de769a7abfea3e92987811a2d56b50ae0b2",
    "verification/check_distinguish_models.py": "170426054fa956e57e15d4068ba2c085d264bfe5f07d21b5aad1c9045cb20e49",
}
ZERO = ["0"] * 4
E = [[str(int(i == j)) for j in range(4)] for i in range(4)]
PROBES = [(1,0,0,1), (1,0,0,-1), (0,1,1,0), (0,1,-1,0), (1,1,2,3)]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load(root):
    for path, digest in PINS.items():
        data = (root / path).read_bytes().replace(b"\r\n", b"\n")
        need(sha256(data).hexdigest() == digest, "RE2 source mismatch in " + path)
    spec = spec_from_file_location("words", root / "companions/discovery/operator_words.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rejected(fn, error, expected):
    try:
        fn()
    except error as ex:
        need(expected in str(ex), "unexpected rejection: " + str(ex))
        return
    raise ValueError("control accepted: " + expected)


def right_multiply(z):
    # Row-major coordinates on M2(Q). The columns encode X -> X Z.
    a,b,c,d = z
    return [list(map(str, row)) for row in
            ((a,c,0,0), (b,d,0,0), (0,0,a,c), (0,0,b,d))]


def operator_words(words):
    ops = [right_multiply(z) for z in PROBES]
    labels = ["zero","E11","E12","E21","E22"]
    models = [dict(id=k, initial=x, operators=ops, output=["1","0","0","1"])
              for k,x in zip(labels, [ZERO]+E, strict=True)]
    menu = [dict(id=name, word=[i], cost="1") for i,name in enumerate("IHPJU")]
    q = dict(format=words.replay.PROBLEM, candidates=models, observations=[], menu=menu)
    proof = words.propose(q)
    result = words.replay.check(q, proof)
    # Independent trace(X Z) values at the five initial states.
    expected = [dict(query=name, values=list(map(str, (0,a,c,b,d))))
                for name,(a,b,c,d) in zip("IHPJU", PROBES, strict=True)]
    need(proof["predictions"] == expected, "trace table mismatch")
    need(result["status"] == "optimal" and result["chosen"] == "U"
         and result["evaluated"] == 5 and result["survivors"] == labels
         and max(map(len, result["partition"])) == 2, "wrong minimax split")
    bad = deepcopy(proof)
    bad["predictions"][-1]["values"][2] = "1"
    rejected(lambda: words.replay.check(q, bad), words.c.Rejected, "predictions for U differ")
    return dict(models=labels, predictions=expected, chosen=result["chosen"],
                largest_cell=2, partition=result["partition"], objective="one_step_minimax")


def transport(v):
    # Ad(P) for the swap matrix P sends (a,b,c,d) to (d,c,b,a).
    action = list(reversed(E))
    common = dict(dimension=4, operators=[action])
    q = dict(common, kind="observable", rows=[E[0],E[3]], rhs=["0","0"],
             target=E[0], word=[0])
    single = dict(q, rows=[E[0]], rhs=["0"])
    closed = dict(common, kind="quotient", outputs=[E[0]])

    def verify(goal, cert):
        answer = v.verify(goal, dict(problem_sha256=v.problem_digest(goal), certificate=cert))
        need(answer["status"] == "accepted" and answer["kind"] == cert["kind"], "wrong verdict")
        return answer["kind"]

    force = {"kind":"forced", "point":ZERO, "lambda":["0","1"], "value":"0"}
    ambiguity = dict(kind="ambiguous", point=ZERO, direction=E[3])
    quotient = dict(kind="quotient", basis=[E[0],E[3]], origins=[["output",0],["step",0,0]],
                    actions=[[["0","1"],["1","0"]]], output_map=[["1","0"]])
    answers = [verify(q, force), verify(single, ambiguity), verify(closed, quotient)]
    rejected(lambda: verify(q, dict(force, **{"lambda":["1","0"]})),
             v.VerificationError, "estimator does not reproduce")
    rejected(lambda: verify(single, dict(ambiguity, direction=E[1])),
             v.VerificationError, "direction leaves the effective target fixed")
    rejected(lambda: verify(closed, dict(quotient, actions=[[["1","0"],["0","1"]]])),
             v.VerificationError, "intertwining identity")
    return dict(two_diagonal_rows=answers[0], first_row_only=answers[1],
                kernel_witness="E22", closure=answers[2], closure_basis=["E11","E22"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--re2", type=Path, required=True, help="trusted RE2 checkout")
    words = load(parser.parse_args().re2.resolve())
    print(json.dumps(dict(sources_checked=len(PINS), operator_words=operator_words(words),
                          conjugation=transport(words.v), mutations_rejected=4), indent=2))
