"""Export a separate translated-block application to the existing RE2 reviewer."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridge import pinned
from model import canonical, need, read, linear, Q
from review import check


def export(H, g, receipt, step):
    summary = check(g, receipt)
    need("complex" in g, "requires a finite complex")
    f, _, d, k, _ = linear(g)
    need(k and type(step) is int and max(k) - min(k) + 1 < step <= 4096, "invalid translated step")
    p, top = min(f), max(f) + 1
    bound = top - p

    def page(r):
        return H.filtered(
            dict(g, method="filtered_lifts", kind="spectral.page", page=r), None, True
        )

    stable = page(bound)[0]
    h = H.H(d)
    need(len(h) == summary["stable_dimension"], "unstable dimension")
    comp = [H.lift(h + d, [Q(x) for x in v])[: len(h)] for v in stable["lifts"]]
    e, _, project, _ = page(1)
    tails = []
    for t in sorted(set(f)):
        idx = [j for j, x in enumerate(f) if x >= t]
        K = H.kernel([d[j] for j in idx])
        closed = H.mul([H.unit(len(f), j) for j in idx], K, len(f))
        basis = H.image([project(t, y) for y in closed])
        tails.append(dict(level=t, from_page=top - t, basis_in_E1=H.dump(basis)))
    rows = [
        dict(level=s, zero_from=top - s, dimensions=values) for s, values in summary["block_8_7"]
    ]

    def rule(x):
        return H.theorem("FilteredTowers." + x)

    proof = dict(
        block=dict(
            stable=stable,
            cohomology=H.dump(h),
            comparison=H.dump(comp),
            exhaustive_at=p,
            zero_at=top,
            rule=rule("shiftedStrong"),
        ),
        rule=rule("translatedStrong"),
        block_degrees=[min(k), max(k)],
        index_set="Z",
        shift=[step, step],
        cohomology_tower=dict(
            target="H(C)",
            maps="inclusions",
            constant_through=p,
            zero_from=top,
            limit=rule("eventualZero"),
            derived_limit=rule("eventualDifference"),
        ),
        cycle_tower=dict(
            E1=e, maps="inclusions", constant_tails=tails, derived_limit=rule("eventualDifference")
        ),
        obligations=["theorem_8_2"],
        whole_plane=dict(
            definition="Boardman (8.7)",
            kernel_zero_through=p,
            source_zero_from=top,
            towers=rows,
            derived_limit=rule("eventualDifference"),
        ),
    )
    target = dict(
        format=g["format"],
        kind="convergence.strong",
        method="boardman_whole",
        ring="Q",
        complex=g["complex"],
        filtration=g["filtration"],
        step=step,
        compute_W=True,
    )
    evidence = dict(
        route="boardman_whole",
        scope="tower_diagnostic",
        proof=proof,
        conclusion=dict(
            type="boardman_whole",
            degreewise_finite=True,
            translated_strong=True,
            uniform_stable_by=bound,
            boardman_applied=False,
            conditional_to_colimit=True,
            RE_infty_zero=True,
            W_zero=True,
        ),
    )
    H.check(target, evidence)
    return dict(goal=target, result=evidence)


if __name__ == "__main__":
    H = pinned(sys.argv[1], "check_solver_homological")
    print(canonical(export(H, read(sys.argv[2]), read(sys.argv[3]), int(sys.argv[4]))))
