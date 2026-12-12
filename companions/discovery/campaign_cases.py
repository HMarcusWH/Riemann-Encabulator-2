"""Frozen synthetic campaign v3. Generate goals independently of either solver."""
from hashlib import sha256, shake_256
from itertools import product
import json

WIDTHS = (32, 128, 512)
LENGTHS = (4, 12, 24, 48)
ORDERS = ("original", "reversed", "shuffled")
LANES = ("direct", "quotient", "auto", "qualified", "quotient-auto", "quotient-ordered")
CAPS = (600, 100000)
BITS = 4096
ADMISSION = 10000000
PROTOCOL = dict(version="observable-campaign-v3", dimension=6, ranks=[2, 3], widths=WIDTHS,
                lengths=LENGTHS, orders=ORDERS, lanes=LANES, caps=CAPS, bits=BITS,
                admission=ADMISSION, development=list(range(8)), heldout=list(range(8, 32)))


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def digest(x):
    return sha256(wire(x)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def groups(split):
    if split == "sentinel":
        # One instance of every rank, lift, width and order across two word lengths.
        return [(0, r, d, 4 if i == 0 else 48, w, ORDERS[i])
                for r, d in product((2, 3), (False, True)) for i, w in enumerate(WIDTHS)]
    require(split in ("development", "heldout"), "unknown partition")
    return list(product(PROTOCOL[split], PROTOCOL["ranks"], (False, True), LENGTHS, WIDTHS, ORDERS))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def oracle(target, operators, word, point):
    # Independent column evolution, in reverse order, over unbounded integers.
    for index in reversed(word):
        point = [dot(row, point) for row in operators[index]]
    return dot(target, point)


def generate(key, n=6, variant=0):
    block, rank, dense, length, width, order = key
    require(1 <= rank < n <= 24 and 0 <= length <= 128 and width in (*WIDTHS, 768),
            "unsupported synthetic dimensions")
    tail = n - rank

    def draw(label, size):
        seed = f"observable-v3/{block}/{n}/{rank}/{label}".encode("ascii")
        return shake_256(seed).digest(size)

    def positive(label, height, columns, start=1):
        values = iter(draw(label, height * columns))
        return [[start + next(values) % 4 for _ in range(columns)] for _ in range(height)]

    def identity(r):
        return [[int(i == j) for j in range(r)] for i in range(r)]

    mixing = positive("mix", rank, tail, 3)
    basis = [a + b for a, b in zip(identity(rank), mixing, strict=True)]
    # I + shift generates the full rank-dimensional span from the first row.
    shift = [[int(j in (i, i + 1)) for j in range(rank)] for i in range(rank)]
    operators = []
    for index, action in enumerate((shift, positive("action", rank, rank))):
        lower = (positive(f"lower{index}", tail, n) if dense
                 else [[0] * rank + row for row in identity(tail)])
        # B M = A B with rectangular B = [I | D]. Only the lift changes.
        upper = [[dot(row, b) - dot(d, col)
                  for b, col in zip(zip(*basis), zip(*lower), strict=True)]
                 for row, d in zip(action, mixing, strict=True)]
        operators.append(upper + lower)
    word = ([0, 1] + [v % 2 for v in draw(f"word{variant}", 126)])[:length]
    # Nonsingular triangular mixture with an extra dependent equation.
    coefficients = positive("coefficients", rank, rank)
    scales = [1 + x % 17 for x in draw("scales", rank)]
    rows = [[scales[i] * (value + sum(coefficients[i][k] * basis[k][j] for k in range(i)))
             for j, value in enumerate(row)] for i, row in enumerate(basis)]
    rows.append(list(map(sum, zip(*rows))))
    high = 1 << (width - 1)
    point = [(1 if i < rank else -1) *
             (high + 8 + int.from_bytes(draw(f"point{width}/{variant}/{i}", width // 8), "big")
              % (high - 16)) for i in range(n)]
    alternate = [point[i] + mixing[i][0] for i in range(rank)] + point[rank:]
    alternate[rank] -= 1
    target = basis[0]
    expected = oracle(target, operators, word, point)
    require(expected == oracle(target, operators, word, alternate)
            and point[0] != alternate[0] and all(x.bit_length() == width for x in point + alternate)
            and all(dot(row, point) == dot(row, alternate) for row in rows), "invalid planted fibre")
    if order == "reversed":
        rows.reverse()
    elif order == "shuffled":
        permutation = sorted(range(rank + 1), key=lambda i: draw(f"shuffle{i}", 8))
        if permutation == sorted(permutation) or permutation == sorted(permutation, reverse=True):
            permutation = list(range(1, rank + 1)) + [0]
        rows = [rows[i] for i in permutation]
    else:
        require(order == "original", "bad equation order")

    def strings(values):
        require(all(len(str(abs(v))) <= 256 for v in values), "input digit cap")
        return list(map(str, values))

    raw = dict(kind="observable", dimension=n, operators=[[strings(row) for row in op] for op in operators],
               rows=[strings(row) for row in rows], rhs=strings([dot(row, point) for row in rows]),
               target=strings(target), word=word)
    require(len(wire(raw)) <= 256 * 1024, "goal byte cap")
    return raw, str(expected)
