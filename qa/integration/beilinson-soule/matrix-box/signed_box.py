"""Generate signed kernel columns and replay their boundaries in RE2. Standard library only."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "verification"))
from check_relative_image import coverage, rank, Rejected


def require(ok, message):
    if not ok:
        raise Rejected(message)


def validate(matrix):
    require(isinstance(matrix, dict), "expected sparse column map")
    for col in matrix.values():
        require(isinstance(col, dict), "expected sparse column")
        require(all(type(x) in (int, Fraction) for x in col.values()), "exact rationals required")


def projection(names, labels):
    """Each image is zero (None) or +1/-1 times one basis label."""
    require(isinstance(labels, dict) and names.keys() == labels.keys(), "orbit table must cover exactly the source basis")
    image = {}
    for key in names:
        entry = labels[key]
        if entry is None:
            image[key] = {}
            continue
        require(type(entry) is tuple and len(entry) == 2, "expected (orbit, sign)")
        orbit, sign = entry
        require(type(sign) is int and abs(sign) == 1, "invalid orbit sign")
        try:
            image[key] = {orbit: sign}
        except TypeError as error:
            raise Rejected("orbit labels must be hashable") from error
    return image


def apply(columns, vector):
    out = {}
    for key, coeff in vector.items():
        for row, value in columns[key].items():
            out[row] = out.get(row, 0) + coeff * value
    return {row: value for row, value in out.items() if value}


def kernel_columns(boundary, labels):
    """Return pairs of a source kernel vector and its boundary, in source order."""
    validate(boundary)
    image = projection(boundary, labels)
    first, pairs = {}, []
    for key, col in image.items():
        vector = {key: 1}
        if col:
            (label, sign), = col.items()
            if label not in first:
                first[label] = (key, sign)
                continue
            pivot, orientation = first[label]
            vector[pivot] = -sign * orientation
        require(not apply(image, vector), "nonzero signed source image")
        pairs.append((vector, apply(boundary, vector)))
    require(len(pairs) == len(boundary) - rank(image.values()), "incomplete kernel")
    return pairs


def replay(boundary, source_labels, following, target_labels):
    """Check im(boundary restricted to the signed kernel) = ker(following, target image).

    The report gives the precise deficit when the inclusion is strict.
    All maps are dictionaries of sparse columns. Include zero columns explicitly.
    """
    validate(following)
    pairs = kernel_columns(boundary, source_labels)
    for col in boundary.values():
        require(col.keys() <= following.keys(), "unknown boundary row")
        require(not apply(following, col), "successive boundaries do not vanish")

    def stack(matrix, labels):
        image = projection(matrix, labels)
        for key, col in matrix.items():
            entries = {(0, row): x for row, x in col.items()}
            entries.update({(1, row): x for row, x in image[key].items()})
            yield key, entries

    stacked = dict(stack(following, target_labels))
    result = coverage(list(following), [col for _, col in pairs], stacked)
    # Independent dimension formula for the restriction of the original
    # boundary. Its domain loses one dimension per surviving signed orbit.
    projected_rank = len(boundary) - len(pairs)
    expected = rank([col for _, col in stack(boundary, source_labels)]) - projected_rank
    require(result["covered"] == expected, "incomplete boundary image")
    return result


def incidence(m, degree):
    """Index oriented unit cells by the axes that vary and the lower corner."""
    out = {}
    for axes in combinations(range(m), degree):
        for base in product(*(range(2 if i in axes else 3) for i in range(m))):
            column = {}
            for j, axis in enumerate(axes):
                rest = axes[:j] + axes[j + 1:]
                high = list(base)
                high[axis] += 1
                sign = 1 if j % 2 == 0 else -1
                column[rest, tuple(high)] = sign
                column[rest, base] = -sign
            out[axes, base] = column
    return out


def patterns(m):
    """Enumerate possible translation differences modulo the diagonal."""
    require(m in (2, 3), "two or three directions required")
    window = {v for v in product(range(-4, 5), repeat=m - 1)
              if max((*v, 0)) - min((*v, 0)) <= 4}
    parts = {frozenset({(0,) * (m - 1)})}
    for v in window:
        if next((a for a in v if a), 0) > 0:
            line = (tuple(t * a for a in v) for t in range(-4, 5))
            parts.add(frozenset(window.intersection(line)))
    if m == 3:
        # A basis (a,b), (0,c) has index ac. Any two independent short
        # vectors give an upper bound on this index. Enumerate divisors.
        limit = max(abs(x * v - y * u) for (x, y), (u, v) in combinations(window, 2))
        for index in range(1, limit + 1):
            for a in range(1, index + 1):
                c, residue = divmod(index, a)
                if residue:
                    continue
                for b in range(c):
                    parts.add(frozenset((x, y) for x, y in window
                                        if x % a == 0 and (y - (x // a) * b) % c == 0))
    return sorted(parts, key=lambda group: sorted(group))


def relative(corner):
    return tuple(x - corner[-1] for x in corner[:-1])


@lru_cache(maxsize=4)
def comparisons(cells):
    """Compare actual cells, retaining both translation and inversion tests."""
    data = {}
    for cell in cells:
        axes, low = cell
        mirrored = tuple(-x - int(i in axes) for i, x in enumerate(low))
        for other in cells:
            if other[0] != axes:
                continue
            data[cell, other] = tuple(relative(tuple(a - b for a, b in zip(point, other[1])))
                                      for point in (low, mirrored))
    return data


def orbits(cells, group):
    """Orient every represented orbit relative to its first actual cell."""
    table = comparisons(tuple(cells))
    labels = {}
    for pivot in cells:
        if pivot in labels:
            continue
        sign = 1 if len(pivot[0]) % 2 else -1
        for other in cells:
            if other[0] != pivot[0]:
                continue
            direct, inverse = table[pivot, other]
            same, reflected = direct in group, inverse in group
            if same or reflected:
                require(other not in labels, "overlapping translation classes")
                if same and reflected and sign == -1:
                    labels[other] = None
                else:
                    labels[other] = (pivot, 1 if same else sign)
    return labels


def sweep(m):
    edges, squares = incidence(m, 1), incidence(m, 2)
    ordinary = replay(squares, dict.fromkeys(squares), edges, dict.fromkeys(edges))
    require(ordinary["missing"] == 0, "ordinary coverage gap")
    dims = []
    for group in patterns(m):
        result = replay(squares, orbits(squares, group), edges, orbits(edges, group))
        require(result["missing"] == 0, f"coverage gap at {sorted(group)}")
        dims.append(result["wanted"])
    return (len(edges), len(squares), ordinary["wanted"], len(dims), min(dims), max(dims))


if __name__ == "__main__":
    for directions in (2, 3):
        print(directions, sweep(directions))
