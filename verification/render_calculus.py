"""Render the calculus field reference or print one ready-to-run offline request."""
import argparse
import csv
from html import escape
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from release_identity import LABEL
from calculus_catalogue import FORMAT, LIMITS, QA, ROOT, read

TARGET = ROOT / "docs/SOLVER_CALCULUS.md"
PREFACE = r"""# Certified calculus

Each request fixes a mathematical object, a question about it and separate budgets for solving and replay. A checked proof may answer a weaker question than the one you asked. Read `objective_met`, `assessment` and every outstanding obligation before using the conclusion.

[Run one request](#run-one-request) · [Choose an operation](#operation-index) · [Migrate a case](#move-an-earlier-calculation) · [Check a composition](SOLVER_COMPOSITION.md) · [Qualification](@CURRENT_GUIDE@_RELEASE_CHECKLIST.md)

## Run one request

Use a [matching source checkout](@CURRENT_GUIDE@.md#select-the-source), Python 3.12 and Rust 1.100.1. The first Cargo fetch needs registry access. This example computes the cutoff and aperture for level 307. Change `id` to any identifier from the tables below to generate the corresponding complete question. V60 and V61 are large offline calculations.

```sh
set -eu
manifest=companions/mcp/native/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --locked --offline --release --manifest-path "$manifest"
solver="${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
id=V05
work=$(mktemp -d)
python3 -IBS verification/render_calculus.py --request "$id" > "$work/request.json"
"$solver" expect --request "$work/request.json" > "$work/expect.json"
"$solver" plan --request "$work/request.json"
"$solver" solve --request "$work/request.json" --out "$work/result"
"$solver" check --case "$work/result" --expect "$work/request.json"
```

For V05 the result has `Y=94249`, `X=28934443`, `cutoff=17211` and `dimension=34423`. The cutoff is the ceiling of the fourth power of the natural log of Y. The dimension counts the centered indices from −K through K inclusive. A successful scale check supplies neither a spectral sign nor a Green estimate.

### Independent replay

Keep the original request and expectation under your control. These commands continue in the same shell and use the Python checker without the native solver. Send the portable directory and the independently retained expectation to another reviewer.

```sh
case_tool=companions/discovery/research_case.py
python3 -IB "$case_tool" handoff --request "$work/result/replay.json" \
  --expect "$work/expect.json" --source-revision "$(git rev-parse HEAD)" \
  --out "$work/portable"
python3 -IB "$case_tool" check --case "$work/portable" \
  --expect "$work/expect.json" --require-objectives
```

A direct regression run also changes the objective, corrupts a specific field, tries the domain control and tests replay work at the measured cost and one unit on either side. It moves the case into a fresh directory, copies just the reviewer and data, clears producer paths and checks it with isolated Python. For V08 the small request uses level 5 and the full regression uses level 307.

```sh
python3 -IB companions/solver/tests/calculus.py "$solver" --only "$id"
```

### Interpret the result

| Observation | What you can use |
| --- | --- |
| `status=checked`, `assessment=exact` | The stated finite identity or decision for the supplied object. |
| `enclosed` | The interval, including rounding and all charged error terms. Use the adverse endpoint for a strict comparison. |
| `conditional` | The implication with the named premises. A matching objective must request the same obligations. |
| `unresolved` | The reason a decision remains open. Example causes include distinct rounded endpoints, a singular matrix or an unverified parity slice. |
| `status=open` or a resource error | No new certified conclusion. Keep the original question and follow the reported limit or offline route. |
| Invalid request or rejected evidence | Correct the input or discard the altered proof. Do not treat either result as a mathematical disproof. |

Use reduced rational strings such as `"-3/2"` and `"0"`. Indices and counts are JSON integers. Intervals list their lower endpoint first. Supply exactly the fields for one operation along with `format`, `kind` and `op`. The request names its scope, a nonempty conclusion projection and an empty assumptions list. The [example collection](../qa/calculus/examples.json) contains the nested data. The [machine catalogue](../companions/solver/data/calculus.json) identifies the routes, output names and discovery schemas. The native provider and [independent reviewers](../verification/check_solver_calculus.py) enforce the mathematical constraints.

The wire format allows a requested precision through 65,536 bits. The current finite implementation supports at most 512 precision bits and checks the separate integer bit budget. The producer also checks the returned conclusion and every witness against the replay limits. A rational token may contain at most 2,050 characters. A small final value can still require an oversized intermediate witness. If the solver reports `capacity`, keep the original input and adjust the requested calculation or the supported bit budget before retrying.

The base work charge includes the input size and a precision-dependent term. Arithmetic, parent replay and serialized evidence add to it. A budget is a ceiling, never a proof of admissibility. The standalone calculation may exceed the [inline MCP limits](../companions/mcp/README.md). Never truncate an input or a certificate to fit.

## Move an earlier calculation

| Earlier calculation | Alpha 13 route | What must be reconstructed |
| --- | --- | --- |
| Integer scale or a rounded log | `scale.certify/window` | Recompute Y = r², X = r³, A = X/(log X)², the aperture and K with directed bounds. Supply the original r and n. |
| `energy.signed_window` or its positive-sign control | `energy.literal_window/both` | Rebuild the continuous event stream. The discrete sign control and the integral of the squared positive part are different objects. Keep `energy.prefix` for the repaired finite moments. |
| C1 ratio and two parity witnesses | `witness.synchronize/c1` | Use positive-part energy and two compatible full-slice proofs for the same scale, cutoff and source. An explicitly synthetic pair stays synthetic. |
| Integer S5 receiver | `witness.synchronize/s5` | Supply a proved nonnegative rational upper q for the quotient, the full-energy branch and a reduced positive exponent. Test q and 1+q separately. |
| Two independently frequent suppliers | `witness.synchronize/combined` | Derive one common hit. Two unlinked cofinal sets do not establish an intersection. |

The old [signed and prefix providers](SOLVER_ZETA.md) remain available. Archived proof bytes retain their original registry, method and claim scope. Creating a new goal from an earlier result requires new evidence and a new objective comparison.

## Operation index

The identifier in the first column selects the example, offline command and independent replay above. Each row lists the extra input fields, the strongest output fields of the operation, one reference calculation and a boundary at which a stronger conclusion is unavailable. Use the [full regression plan](../qa/calculus/test-plan.csv) for the corresponding proof mutation and budget control.
"""

TEXT = {
    "scale.certify":"Use a positive argument for log. The power routine requires a real branch. Rounding an interval succeeds only when the endpoint integers agree. A point and its degenerate closed interval have the same integer-tie flag. Near one, the reviewer bounds log(x) between (x−1)/x and x−1 before falling back to integer logarithms. A scale level lies between 2 and 2,000,000.",
    "energy.literal_window":"For 2 ≤ r ≤ 400, pass the consistent triple (r, r², r³) and the literalG-v1 formula. Each prime-power break closes its left cell before the event is applied. Full and positive integrals share the stream and retain separate enclosures.",
    "energy.moment":"The function, weight, measure and interval belong to the question. For signed powers use p > 0. The integer convention at p = 0 gives the unit integrand even for the zero polynomial. Positive moments raise max(f(x), 0)/√x to the specified power before weighting. Every atom must have x > 0. A unit mass with x = 4, f(x) = 2 and p = 2 contributes 1.",
    "growth.bound":"Any transfer retains its premises and units. A finite comparison gives a margin for the named operands. It cannot supply an eventual rate.",
    "structured.operator":"A divided difference fixes each off-diagonal entry. Supply diagonal data separately. Ordered consecutive nodes, dimensions and shifts are checked. Build and apply allow up to 42,001 coordinates, enough for a centered cutoff of 21,000. Finite Pick data exclude poles on a node. See the [large direct-source experiment](ALPHA13.md#what-level-307-establishes) for the separately checked analytic source.",
    "spectral.flow":"Use symmetric path coefficients and a valid basis for the stated restriction. The inverse check is two-sided. Jets report ordinary derivatives. A change in endpoint inertia or a singular endpoint proves existence. Equal endpoint counts alone cannot exclude a root. Bracketing returns `unique: null` in either case. An unknown value cannot satisfy a requested Boolean. Check `objective_met` even for a verified bracket.",
    "spectral.pair":"Bind the reflection, metric, slice and cutoff before transport. Trial vectors constrain their own image. A whole-slice sign requires a certificate covering that entire subspace.",
    "transform.apply":"Supply the transform convention and support. Translations, differentiation, boundary terms and omitted tails are part of the proof. A change of variable must include its Jacobian. Combine terms with the same exponent and power before checking convergence. A shift moves the surviving poles. The matching `pole_orders` record their orders. For the zero transform both arrays are empty.",
    "analytic.poles":"The finite series order must expose the required principal terms. Cancellation of a leading coefficient alone does not remove a higher-order pole.",
    "analytic.obstruction":"Local exclusion requires an extension on the stated region. A finite sample of zeros cannot establish a zero-free disc or strip.",
    "arithmetic.weighted_transfer":"Use the original arithmetic support, centering, character and endpoint policy. In normalization, `error` covers the published interval after outward rounding. A symbolic rate carries its assumptions. An unspecified constant cannot be substituted into a numeric inequality.",
    "green.quotient":"A valid background supplies an upper bound. Only a separate optimality argument can establish a minimum. Cover the full horizon including the part between A and Y when A < Y. Bind the same short and long backgrounds throughout. The split residual includes the widths of all three reported intervals. See [method ranges and the level-307 replay](SOLVER_COMPOSITION.md#choose-a-green-method).",
    "contour.perron":"The ramp kernel uses s(s−1). Keep the orientation, boundary, truncation and growth hypotheses. A pole on an edge makes the residue comparison unresolved.",
    "series.euler_maclaurin":"The endpoint convention, derivative order, first omitted term and proved remainder travel together. A finite sum is independent of any proposed asymptotic shortcut.",
    "tail.bound":"Each tail includes its first omitted index and convergence condition. The merge operation counts every use of a shared error and checks coverage of the entire requested region.",
    "witness.synchronize":"Convert thresholds to the same selection variable before testing a progression. Finite selection tests its explicit endpoint. A cofinal arithmetic progression has no implicit last level. A strict threshold of 2⁶⁴−1 on the level may require a result above 2⁶⁴−1. Use a lossless integer reader. Report each receiver separately. A failure at one loose upper bound leaves the true quotient undecided.",
}


def variants():
    with (QA/"variants.csv").open(newline="",encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if {r["kind"] for r in rows}!=set(TEXT) or len(rows)!=62:
        raise ValueError("unreviewed calculus operation")
    return rows


def example(key):
    row, = [r for r in variants() if r["id"]==key]
    item = read(QA/"examples.json")[key]
    return dict(goal=dict(format=FORMAT,kind=row["kind"],op=row["op"],**item["input"]),
                objective=dict(scope=row["scope"],conclusion=item["want"],allowed_assumptions=[]),
                mode="direct",limits=dict(LIMITS,**item.get("limits",{})))


def clean(text):
    return escape(text.replace(" in "+chr(167)+"8"," on the archived 9×9 example")
                  .replace("archived 9×9 maximum row residual on the archived 9×9 example",
                           "Maximum row residual on the archived 9×9 example").replace(";",","),
                  quote=False).replace("|","&#124;")


def render():
    lines = [PREFACE.replace("@CURRENT_GUIDE@", LABEL.upper()).rstrip(),""]
    rows = variants()
    for kind,body in TEXT.items():
        group = [r for r in rows if r["kind"]==kind]
        route, = {r["route"] for r in group}
        scope, = {r["scope"] for r in group}
        lines.extend([f"### `{kind}`","","{0} [Example goal](../companions/solver/examples/calculus/{1}.json) · "
                      "`{1}` · `{2}`".format(body,route,scope),"",
                      "| ID and operation | Input | Checked fields | Example | Boundary control |",
                      "| --- | --- | --- | --- | --- |"])
        for r in group:
            inputs,outputs = (" ".join(f"`{name}`" for name in r[key].split(", "))
                              for key in ("required_inputs","output_fields"))
            lines.append(f"| {r['id']} `{r['op']}` | {inputs} | {outputs} | {clean(r['reference'])} | "
                         f"{clean(r['domain_control'])} |")
        lines.append("")
    return "\n".join(lines).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--request", choices=[r["id"] for r in variants()])
    args = parser.parse_args()
    if args.request:
        sys.stdout.buffer.write((json.dumps(example(args.request),ensure_ascii=False,indent=2)+"\n").encode())
    elif args.write:
        TARGET.write_bytes(render())
    elif TARGET.read_bytes()!=render():
        raise SystemExit("run verification/render_calculus.py --write")


if __name__=="__main__":
    main()
