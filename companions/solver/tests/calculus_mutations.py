"""Field-specific witness and conclusion alterations for the 62 wire fixtures.

Each change is made to an independently retained proof. The caller supplies
the original goal and recomputes the outer request digest on the new bytes.
"""
from copy import deepcopy


def tamper(key, evidence):
    bad = deepcopy(evidence)
    result = bad["result"]
    witness = result["proof"]["witness"]
    claim = result["conclusion"]
    match key:
        case "V01":
            del witness["remainder"]
        case "V02":
            witness["root"] = str(int(witness["root"])+1)
        case "V03":
            claim["integer"] = -1
        case "V04":
            claim["integer"] += 1
        case "V05":
            claim["cutoff"] -= 1
        case "V06":
            witness["through_X"] -= 1
        case "V07":
            counts = claim["cell_counts"]
            counts["nonpositive"] -= 1
            counts["nonnegative"] += 1
        case "V08":
            witness["through_X"] += 1
        case "V09":
            claim["moment"] = claim["moment"].lstrip("-")
        case "V10":
            witness["terms"].pop()
        case "V11":
            claim["measure"] = "dx"
        case "V12":
            witness["terms"][0][1] = "0"
        case "V13":
            witness["dual"] = "3"
        case "V14":
            claim["side"] = "negative"
        case "V15":
            witness["fixed"] = ["1", "2"]
        case "V16":
            witness["relation"] = "le"
        case "V17":
            witness["shift"] = "1"
        case "V18":
            claim["value"][0] = "-6"
        case "V19":
            claim["residual"] = "0"
        case "V20":
            del witness["allowance"]
        case "V21":
            claim["counts"][-1] = 0
        case "V22":
            witness["matrix"][0][0] = "2"
        case "V23":
            claim["jets"][2][0][0] = "1/8"
        case "V24":
            claim["unique"] = True
        case "V25":
            claim["odd"], claim["even"] = claim["even"], claim["odd"]
        case "V26":
            del claim["costs"]["padding"]
        case "V27":
            witness["tolerance_upper"] = "1"
        case "V28":
            witness["kernel"] = "exp(-izu)"
        case "V29":
            witness["kernel"] = "x^s"
        case "V30":
            witness["support"].pop()
        case "V31":
            del claim["multiplier"]
        case "V32":
            claim["boundary"] = []
        case "V33":
            claim["principal_parts"][0].pop(0)
        case "V34":
            claim["residue"] = witness["principal"][0]
        case "V35":
            witness["removable"] = False
        case "V36":
            claim["surviving"] = [0] * len(claim["surviving"])
        case "V37":
            witness["partial_fractions"][0]["residue"][0] = "-1"
        case "V38":
            claim["witness"]["residue"] = ["0", "0"]
        case "V39":
            del claim["region"]["radius"]
        case "V40":
            claim["events"] -= 1
        case "V41":
            witness["sign"] = "add"
        case "V42":
            witness["prime"] = 9241
        case "V43":
            row = witness["class"]
            row["nu"], row["d"] = row["d"], row["nu"]
        case "V44":
            witness["polynomials"][0][0] = "2"
        case "V45":
            witness["residual"]["plus"] = ["1"]
        case "V46":
            witness["terms"].append(witness["terms"][0])
        case "V47":
            witness["long"]["plus"] = ["2"]
        case "V48":
            witness["kernel"] = "s(s+1)"
        case "V49":
            witness["orientation"][1] = "top_right"
        case "V50":
            claim["envelope"]["constant"] = "1"
        case "V51":
            claim["corrections"].pop(0)
        case "V52":
            del witness["absolute"]
        case "V53":
            del witness["periodic"]
        case "V54":
            witness["first"] = "0"
        case "V55":
            witness["endpoint"] = "0"
        case "V56":
            witness["first"] = "1/6"
        case "V57":
            claim["upper"] = "1"
        case "V58" | "V59":
            claim["hit"] = 5
        case "V60":
            del witness["c1"]["odd_minor"]
        case "V61":
            del claim["checks"]["one_plus_q"]
        case "V62":
            witness["s5"]["full"] = ["0", "0"]
        case _:
            raise ValueError(f"No alteration for {key}")
    if evidence == bad:
        raise AssertionError(f"Vacuous alteration for {key}")
    return bad
