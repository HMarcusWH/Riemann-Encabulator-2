"""Shared wire format and metered rational arithmetic. No search policy."""
from collections import Counter
import hashlib
import json
import re
from dataclasses import dataclass, field
from fractions import Fraction


Q = Fraction
ZERO, ONE = Q(0), Q(1)
INPUT_BYTES = 524_288
EVIDENCE_BYTES = 4_194_304
MAX_DIM = 24
MAX_BITS = 12_288
MAX_WORK = 10_000_000
RAT = re.compile(r"(?:0|-?[1-9][0-9]{0,4095})(?:/[1-9][0-9]{0,4095})?\Z")


class BudgetStop(ArithmeticError):
    """Resource exhaustion does not decide the mathematical goal."""


@dataclass
class Budget:
    work_limit = MAX_WORK
    max_work: int = 2_000_000
    max_bits: int = MAX_BITS
    work: int = 0
    peak_bits: int = 0
    counts: Counter = field(default_factory=Counter)
    peak_numerator_bits: int = 0
    peak_denominator_bits: int = 0

    def __post_init__(self):
        if not (type(self.max_work) is int and 0 <= self.max_work <= self.work_limit
                and type(self.max_bits) is int and 1 <= self.max_bits <= MAX_BITS):
            raise ValueError("arithmetic budgets outside supported bounds")

    def tick(self, units=1):
        if type(units) is not int or units < 0:
            raise ValueError("work must be a nonnegative integer")
        if self.work + units > self.max_work:
            raise BudgetStop("work cap reached")
        self.work += units

    def observe(self, value):
        num_bits, den_bits = value.numerator.bit_length(), value.denominator.bit_length()
        self.peak_numerator_bits = max(self.peak_numerator_bits, num_bits)
        self.peak_denominator_bits = max(self.peak_denominator_bits, den_bits)
        width = max(num_bits, den_bits)
        self.peak_bits = max(self.peak_bits, width)
        if width > self.max_bits:
            raise BudgetStop("exact rational width cap reached")
        return value

    def _apply(self, name, a, b):
        self.tick()
        self.counts[name] += 1
        if name == "add":
            value = a + b
        elif name == "sub":
            value = a - b
        elif name == "mul":
            value = a * b
        else:
            value = a / b
        return self.observe(value)

    def add(self, a, b):
        return self._apply("add", a, b)

    def sub(self, a, b):
        return self._apply("sub", a, b)

    def mul(self, a, b):
        return self._apply("mul", a, b)

    def div(self, a, b):
        return self._apply("div", a, b)

    @property
    def operations(self):
        return sum(self.counts.values())

    def apply(self, operation, a, b):
        """Adapter for the existing discovery companion's exact elimination."""
        return self._apply(operation, a, b)

    def scaled_subtract(self, vector, scalar, other):
        return [self.sub(u, self.mul(scalar, v)) for u, v in zip(vector, other, strict=True)]

    def dot(self, a, b):
        return dot(a, b, self)

    def action(self, row, operator, width):
        return rows_times([row], operator, width, self)[0]

    def metrics(self):
        return {"work": self.work, "peak_bits": self.peak_bits,
                "arithmetic": dict(self.counts)}


def require(conclusion, reason):
    if not conclusion:
        raise ValueError(reason)


def number(value, digits=256):
    if type(value) is str and digits >= 1:
        if value == "0":
            return ZERO
        if value == "1":
            return ONE
    require(type(value) is str and len(value) <= 2 * digits + 2 and RAT.fullmatch(value),
            "expected exact canonical rational string")
    numerator, _, denominator = value.partition("/")
    require(len(numerator.lstrip("-")) <= digits and len(denominator) <= digits,
            "rational input digits exceeded")
    q = Q(value)
    require(str(q) == value, "noncanonical rational")
    return q


def vector(values, size, budget=None, digits=256):
    require(type(values) is list and len(values) == size, "wrong vector dimension")
    parsed = [number(x, digits) for x in values]
    if budget:
        for x in parsed:
            budget.observe(x)
    return parsed


def matrix(values, height, width, budget=None, digits=256):
    require(type(values) is list and len(values) == height, "wrong row dimension")
    return [vector(row, width, budget, digits) for row in values]


def identity(n):
    return [[ONE if i == j else ZERO for j in range(n)] for i in range(n)]


def fields(obj, required, optional=()):
    require(type(obj) is dict and set(required) <= obj.keys() <= set(required) | set(optional),
            "invalid fields")


def bounded_int(value, low, high, label):
    require(type(value) is int and low <= value <= high, f"invalid {label}")
    return value


def transpose(values, width):
    return [[r[j] for r in values] for j in range(width)]


def dot(a, b, budget):
    value = ZERO
    for u, v in zip(a, b, strict=True):
        if u and v:
            value = budget.add(value, budget.mul(u, v))
    return value


def rows_times(left, right, width, budget):
    columns = transpose(right, width)
    return [[dot(row, col, budget) for col in columns] for row in left]


def plain(obj):
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, (tuple, list)):
        return [plain(x) for x in obj]
    if isinstance(obj, dict):
        return {key: plain(val) for key, val in obj.items()}
    return obj


def wire(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"), sort_keys=True,
                      allow_nan=False).encode("ascii")


def digest(obj):
    return hashlib.sha256(wire(obj)).hexdigest()


def read(path, byte_limit=INPUT_BYTES):
    def pairs(items):
        data = dict(items)
        require(len(data) == len(items), "duplicate JSON key")
        return data

    def integer(word):
        require(len(word) <= 10, "JSON integer too wide")
        return int(word)

    def bad_number(_):
        raise ValueError("rational values must be strings")

    with open(path, "rb") as stream:
        raw = stream.read(byte_limit + 1)
    if len(raw) > byte_limit:
        raise BudgetStop("wire byte limit reached")
    return json.loads(raw.decode("utf8"), object_pairs_hook=pairs, parse_int=integer,
                      parse_float=bad_number, parse_constant=bad_number)


def subject(problem):
    """Bind the public goal and record numeric type and coordinate semantics."""
    return {"kind": problem["kind"], "domain": "Q", "original_sha256": digest(problem)}
