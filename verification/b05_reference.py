#!/usr/bin/env python3
"""Regenerate or compare the independent B05 fixtures: the section 2 digit skeleton.

Section 2 of the preprint recovers an exponent `x < N = q^d - 1`, written in
radix `q = s^2` with every digit split at weight `s`, from two multiplicity
vectors read off an interpolation. The first pass pins each half-digit only to
within a one-sided residue error of `e = 4d + 4`; one simultaneous shift then
moves every half-digit into a central window, and that is what makes the second
pass exact.

Everything in this file is arithmetic on natural numbers. The interpolations
themselves run over `F_{q^d}` and are not represented in this library at all.

Unlike B04.1 and B04.3, this contract has a complete Lean anchor:
`BinaryTwo.Carry` is over the naturals from beginning to end, and
`BinaryTwo.Carry.bounds` is exactly the implication checked here. That changes
what this reference is for. It does not have to establish the statement; it has
to establish that the Rust is the same statement.

**Is the implication true as transcribed?**
    ``self_check_windows`` sweeps the per-position algebra exhaustively at an
    admissible split. Writing the approximation hypothesis as
    `nu = high + t (mod s)` with `0 <= t <= e`, and
    `mu = -low - 1 + w (mod s)` with `0 <= w <= e`, the shifted halves are
    `s/2 - t + c` and `s/2 + w + c'` for one-bit carries, so the windows are a
    function of `(t, w, c, c')` alone. Every combination is enumerated.

**Does the end-around carry reduce correctly?**
    ``self_check_carry`` compares the digit-wise ripple against exact integer
    arithmetic modulo `q^d - 1`, exhaustively at a radix small enough to
    enumerate both operands. The carry logic does not depend on the shape being
    admissible, so testing it below the admissible threshold is legitimate and
    is what exposes an off-by-one at the wrap.

**Do the two routes agree at admissible shapes?**
    ``self_check_shift`` runs the whole skeleton at four admissible shapes,
    comparing the digit-wise route against packed integer arithmetic, and
    checks the round trip of ``Carry.undo``.
"""

import argparse
import hashlib
import json
import random
from pathlib import Path

from profile_reference_source import check_profile_anchors, check_profile_snapshot


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "integer-lattice"
FIXTURES = PROFILE / "tests" / "fixtures"
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "b05-integer-lattice.json"


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


# --- the statement, written from the Lean declarations ---------------------


def admissible(positions, split):
    """`Size d s`: at least two positions, `32 d <= s`, and `s` a power of two."""
    return 2 <= positions and 32 * positions <= split and split & (split - 1) == 0


def margin(positions):
    """The `4 d + 4` of Lemma 2.2."""
    return 4 * positions + 4


def pack(split, high, low):
    """`pack (s*s) (fun i => s * high i + low i)`."""
    radix = split * split
    return sum(radix**index * (split * high[index] + low[index])
               for index in range(len(high)))


def unpack(split, positions, value):
    """The two halves of each of the lowest `positions` radix-`s*s` digits.

    A value the shape cannot hold is refused here rather than reduced, which is
    the refusal `unpack_digits` gives it. Taking the lowest `positions` digits
    of a larger value and returning them as the answer would be the value
    modulo the box, and no caller wants that silently.
    """
    radix = split * split
    if not 0 <= value < radix**positions:
        raise ValueError(f"{value} needs more than {positions} positions at split {split}")
    digits = [(value // radix**index) % radix for index in range(positions)]
    return [digit // split for digit in digits], [digit % split for digit in digits]


def centre_shift(split, nu, mu):
    """`movement`: `u = (s/2 - nu) mod s` and `v = (s/2 + mu + 1) mod s`."""
    half = split // 2
    return ([(half + split - nu[index] % split) % split for index in range(len(nu))],
            [(half + mu[index] + 1) % split for index in range(len(mu))])


def approximate(split, positions, high, low, nu, mu):
    """`Approximate`: the first position that fails, or None."""
    bound = margin(positions)
    for index in range(positions):
        first = (nu[index] + split - high[index]) % split
        second = (mu[index] + low[index] + 1) % split
        if first > bound or second > bound:
            return index
    return None


def central(split, positions, high, low):
    """`Central`: the first position that fails, or None."""
    bound = margin(positions)
    half = split // 2
    for index in range(positions):
        if not (half - bound <= high[index] <= half + 1
                and half <= low[index] <= half + bound + 1):
            return index
    return None


def recover_digits(split, nu, mu):
    """The second pass: `a = nu - 1`, `b = s - mu`, or None out of range."""
    high, low = [], []
    for first, second in zip(nu, mu):
        if not 1 <= first <= split or not 1 <= second <= split:
            return None
        high.append(first - 1)
        low.append(split - second)
    return high, low


def add_end_around(split, positions, high, low, addend_high, addend_low):
    """Radix-`split` ripple over `2 * positions` halves with the end carry.

    Returns the new halves and whether the cyclic carry fired. An all-maximal
    result is the non-canonical representative of zero and is normalized.
    """
    out = []
    carry = 0
    for index in range(positions):
        total = low[index] + addend_low[index] + carry
        out.append(total % split)
        carry = total // split
        total = high[index] + addend_high[index] + carry
        out.append(total % split)
        carry = total // split
    if carry == 0:
        fired = False
    else:
        fired = True
        pending = 1
        for position in range(len(out)):
            if pending == 0:
                break
            total = out[position] + pending
            out[position] = total % split
            pending = total // split
        if pending != 0:
            raise ValueError("a second carry escaped the end-around ripple")
    # Normalization belongs after both paths. The end-around ripple can itself
    # land on the all-maximal vector -- `box + box` for the two operands that
    # are each the modulus -- and leaving that unnormalized contradicts the
    # documented representative of zero.
    if all(digit == split - 1 for digit in out):
        return [0] * positions, [0] * positions, True
    return ([out[2 * index + 1] for index in range(positions)],
            [out[2 * index] for index in range(positions)], fired)


def subtract_end_around(split, positions, high, low, sub_high, sub_low):
    """Subtraction is the same ripple on the complemented subtrahend."""
    return add_end_around(
        split, positions, high, low,
        [split - 1 - value for value in sub_high],
        [split - 1 - value for value in sub_low],
    )


# --- self-checks -----------------------------------------------------------


def self_check_windows(split=64, positions=2):
    """The per-position window algebra, exhaustively at an admissible split.

    This is the content of `Carry.high_exact` and `Carry.low_exact` together
    with the one-bit carries of `Carry.split_carries`, which is all
    `Carry.bounds` is.
    """
    if not admissible(positions, split):
        raise ValueError(f"({positions}, {split}) is not an admissible shape")
    bound = margin(positions)
    half = split // 2
    seen = 0
    for high in range(split):
        for low in range(split):
            for shortfall in range(bound + 1):
                for excess in range(bound + 1):
                    nu = (high + shortfall) % split
                    mu = (-low - 1 + excess) % split
                    if (nu + split - high) % split != shortfall:
                        raise ValueError("the approximation residue is not the shortfall")
                    if (mu + low + 1) % split != excess:
                        raise ValueError("the approximation residue is not the excess")
                    shift_high = (half + split - nu % split) % split
                    shift_low = (half + mu + 1) % split
                    for carry in (0, 1):
                        for other in (0, 1):
                            moved_high = (high + shift_high + carry) % split
                            moved_low = (low + shift_low + other) % split
                            if not half - bound <= moved_high <= half + 1:
                                raise ValueError(
                                    f"high escaped at {(high, low, shortfall, excess, carry)}")
                            if not half <= moved_low <= half + bound + 1:
                                raise ValueError(
                                    f"low escaped at {(high, low, shortfall, excess, other)}")
                            seen += 1
    return seen


def self_check_carry(split=4, positions=2):
    """The end-around ripple against exact integer arithmetic, exhaustively.

    The carry logic is shape-independent, so this runs below the admissible
    threshold where both operands can be enumerated.
    """
    radix = split * split
    modulus = radix**positions - 1
    seen = 0
    wraps = 0
    # `modulus` itself is included: it is the all-maximal vector, the second
    # representative of zero, and the one pairing the sweep used to miss.
    for left in range(modulus + 1):
        left_high, left_low = unpack(split, positions, left)
        for right in range(radix**positions):
            right_high, right_low = unpack(split, positions, right)
            got_high, got_low, fired = add_end_around(
                split, positions, left_high, left_low, right_high, right_low)
            want = (left + right) % modulus
            want_high, want_low = unpack(split, positions, want)
            if (got_high, got_low) != (want_high, want_low):
                raise ValueError(f"ripple disagrees at {left} + {right}")
            if fired != (left + right >= modulus):
                raise ValueError(f"the cyclic carry report is wrong at {left} + {right}")
            wraps += fired
            # and subtraction inverts it
            back_high, back_low, _ = subtract_end_around(
                split, positions, got_high, got_low, right_high, right_low)
            if pack(split, back_high, back_low) != left % modulus:
                raise ValueError(f"subtraction does not invert at {left} + {right}")
            seen += 1
    return seen, wraps


def self_check_shift(samples=3000):
    """The whole skeleton at admissible shapes, both routes compared."""
    rng = random.Random(20261217)
    shapes = ((2, 64), (3, 128), (4, 128), (2, 256))
    total = 0
    for positions, split in shapes:
        if not admissible(positions, split):
            raise ValueError(f"({positions}, {split}) is not admissible")
        radix = split * split
        modulus = radix**positions - 1
        bound = margin(positions)
        candidates = [0, 1, 2, modulus - 1, modulus - 2, modulus // 2]
        candidates += [rng.randrange(modulus) for _ in range(samples)]
        for value in candidates:
            high, low = unpack(split, positions, value)
            nu = [(high[i] + rng.randrange(bound + 1)) % split + split * rng.randrange(3)
                  for i in range(positions)]
            mu = [(-low[i] - 1 + rng.randrange(bound + 1)) % split + split * rng.randrange(3)
                  for i in range(positions)]
            if approximate(split, positions, high, low, nu, mu) is not None:
                raise ValueError("a constructed approximation does not satisfy the window")
            shift_high, shift_low = centre_shift(split, nu, mu)
            shift = pack(split, shift_high, shift_low)
            if shift > modulus:
                raise ValueError("the shift exceeds the modulus")
            moved_high, moved_low, _ = add_end_around(
                split, positions, high, low, shift_high, shift_low)
            # the packed route must agree
            packed = (value + shift) % modulus
            if (moved_high, moved_low) != unpack(split, positions, packed):
                raise ValueError("the digit route disagrees with the packed route")
            escaped = central(split, positions, moved_high, moved_low)
            if escaped is not None:
                raise ValueError(f"a shifted digit escaped at position {escaped}")
            # Carry.undo
            back_high, back_low, _ = subtract_end_around(
                split, positions, moved_high, moved_low, shift_high, shift_low)
            if pack(split, back_high, back_low) != value:
                raise ValueError("undoing the shift did not return the exponent")
            total += 1
    return total, len(shapes)


def self_check_box(split=4, positions=2):
    """The box boundary, exhaustively at a small radix and at both admissible ends.

    `pack` and `unpack` are inverse on the canonical range and nowhere else, so
    a value above the box has no digit vector and must be refused rather than
    reduced. The small radix makes the sweep exhaustive on both sides: every
    value of the box round trips, and every value of the next box up is
    refused. The admissible shapes are then checked at the boundary itself,
    one value either side.
    """
    radix = split * split
    box = radix**positions - 1
    inside = 0
    for value in range(box + 1):
        high, low = unpack(split, positions, value)
        if any(digit >= split for digit in high + low):
            raise ValueError(f"{value}: a digit left the split")
        if pack(split, high, low) != value:
            raise ValueError(f"{value} does not round trip")
        inside += 1
    outside = 0
    for value in range(box + 1, 2 * (box + 1)):
        try:
            unpack(split, positions, value)
        except ValueError:
            outside += 1
            continue
        raise ValueError(f"{value} is above the box and was not refused")
    for shape_positions, shape_split in ((2, 64), (3, 128), (4, 128), (2, 256)):
        if not admissible(shape_positions, shape_split):
            raise ValueError(f"({shape_positions}, {shape_split}) is not admissible")
        shape_box = (shape_split * shape_split) ** shape_positions - 1
        high, low = unpack(shape_split, shape_positions, shape_box)
        if any(digit != shape_split - 1 for digit in high + low):
            raise ValueError("the box is not the all-maximal vector")
        if pack(shape_split, high, low) != shape_box:
            raise ValueError("the box does not round trip")
        try:
            unpack(shape_split, shape_positions, shape_box + 1)
        except ValueError:
            continue
        raise ValueError("one above the box was not refused")
    return inside, outside


# --- fixtures --------------------------------------------------------------


def shape_cases():
    """Declared shapes, each naming whether it is admissible and why not."""
    return [
        ("SHAPE-01", 2, 64, "ok"),
        ("SHAPE-02", 3, 128, "ok"),
        ("SHAPE-03", 4, 128, "ok"),
        ("SHAPE-04", 2, 256, "ok"),
        ("SHAPE-05", 8, 256, "ok"),
        # One position: the statement needs two.
        ("SHAPE-ONE", 1, 64, "positions"),
        ("SHAPE-ZERO", 0, 64, "positions"),
        # Below 32 d.
        ("SHAPE-SMALL", 4, 64, "split"),
        ("SHAPE-TIGHT", 3, 64, "split"),
        # Not a power of two.
        ("SHAPE-ODD", 2, 96, "split"),
        ("SHAPE-THREE", 2, 192, "split"),
    ]


def shape_rows():
    yield row("case", "positions", "split", "verdict", "margin", "box")
    for name, positions, split, declared in shape_cases():
        ok = admissible(positions, split)
        if ok != (declared == "ok"):
            raise ValueError(f"{name}: declared {declared} but admissibility is {ok}")
        if not ok:
            yield row(f"REF-B05-{name}", positions, split, declared, "-", "-")
            continue
        size = (split * split) ** positions - 1
        # The box is published only when it fits the profile's u128 range.
        published = size if size < 1 << 128 else "-"
        yield row(f"REF-B05-{name}", positions, split, "ok", margin(positions), published)


def shift_cases():
    """Declared centring cases, each naming the verdict it expects."""
    return [
        # The exponent, the shortfall of each nu and the excess of each mu.
        ("CENTRE-01", 2, 64, 12345678, [0, 0], [0, 0], "centred"),
        ("CENTRE-02", 2, 64, 0, [0, 0], [0, 0], "centred"),
        ("CENTRE-03", 2, 64, 16777214, [0, 0], [0, 0], "centred"),
        # The extremes of the approximation window on both sides.
        ("CENTRE-04", 2, 64, 9999999, [12, 12], [12, 12], "centred"),
        ("CENTRE-05", 2, 64, 9999999, [0, 12], [12, 0], "centred"),
        ("CENTRE-06", 3, 128, 1234567890123, [16, 0, 8], [0, 16, 8], "centred"),
        ("CENTRE-07", 4, 128, 55555555555555, [20, 1, 20, 1], [1, 20, 1, 20], "centred"),
        ("CENTRE-08", 2, 256, 4000000000, [12, 0], [0, 12], "centred"),
        # Multiplicities above the split, which the windows and the shift
        # see only modulo it.
        ("CENTRE-WIDE-NU", 2, 64, 12345678, [0, 0], [0, 0], "centred"),
        # One past the window on each side: the premise fails, not the
        # conclusion, and the digits must be left alone.
        ("REFUSE-HIGH", 2, 64, 9999999, [13, 0], [0, 0], "not-approximate"),
        ("REFUSE-LOW", 2, 64, 9999999, [0, 0], [0, 13], "not-approximate"),
        ("REFUSE-BOTH", 3, 128, 1234567890123, [17, 0, 0], [0, 0, 17], "not-approximate"),
    ]


def shift_rows():
    yield row("case", "positions", "split", "exponent", "nu", "mu", "verdict",
              "position", "shifted_high", "shifted_low", "shift", "restored")
    for name, positions, split, value, shortfall, excess, declared in shift_cases():
        radix = split * split
        modulus = radix**positions - 1
        if not 0 <= value < modulus:
            raise ValueError(f"{name}: the exponent is outside the canonical range")
        high, low = unpack(split, positions, value)
        nu = [(high[i] + shortfall[i]) % split for i in range(positions)]
        mu = [(-low[i] - 1 + excess[i]) % split for i in range(positions)]
        if name.endswith("WIDE-NU"):
            # Both windows and the shift read the multiplicities modulo the
            # split, so lifting them by multiples of it must change nothing.
            nu = [value + split * (index + 3) for index, value in enumerate(nu)]
            mu = [value + split * (index + 5) for index, value in enumerate(mu)]
        failed = approximate(split, positions, high, low, nu, mu)
        verdict = "centred" if failed is None else "not-approximate"
        shift_high, shift_low = centre_shift(split, nu, mu)
        if failed is not None:
            if declared != "not-approximate":
                raise ValueError(f"{name}: declared {declared} but the window fails at {failed}")
            yield row(f"REF-B05-{name}", positions, split, value, serialize(nu),
                      serialize(mu), verdict, failed, "-", "-",
                      pack(split, shift_high, shift_low), "-")
            continue
        if declared != "centred":
            raise ValueError(f"{name}: declared {declared} but the window holds")
        moved_high, moved_low, _ = add_end_around(
            split, positions, high, low, shift_high, shift_low)
        escaped = central(split, positions, moved_high, moved_low)
        if escaped is not None:
            raise ValueError(f"{name}: a shifted digit escaped at position {escaped}")
        back_high, back_low, _ = subtract_end_around(
            split, positions, moved_high, moved_low, shift_high, shift_low)
        restored = pack(split, back_high, back_low)
        if restored != value:
            raise ValueError(f"{name}: undoing the shift gave {restored}, not {value}")
        yield row(f"REF-B05-{name}", positions, split, value, serialize(nu), serialize(mu),
                  verdict, "-", serialize(moved_high), serialize(moved_low),
                  pack(split, shift_high, shift_low), restored)


def carry_cases():
    """Declared end-around additions, covering both wrap branches."""
    return [
        ("CARRY-01", 2, 64, 100, 200),
        ("CARRY-02", 2, 64, 16777214, 1),
        ("CARRY-03", 2, 64, 16777214, 2),
        # The sum lands exactly on the modulus, which is the all-maximal
        # vector and must normalize to zero.
        ("CARRY-EXACT", 2, 64, 8388607, 8388608),
        ("CARRY-ZERO", 2, 64, 0, 0),
        # Adding the modulus itself: the non-canonical zero.
        ("CARRY-MODULUS", 2, 64, 1234, 16777215),
        # Both operands are the modulus. The end-around ripple lands back on
        # the all-maximal vector, the only sum that does, and must normalize.
        ("CARRY-DOUBLE", 2, 64, 16777215, 16777215),
        ("CARRY-WIDE", 4, 128, 72057594037927935, 1),
        ("CARRY-HALF", 3, 128, 2199023255551, 2199023255552),
    ]


def carry_rows():
    yield row("case", "positions", "split", "left", "right", "sum", "fired", "difference")
    for name, positions, split, left, right in carry_cases():
        radix = split * split
        modulus = radix**positions - 1
        if not 0 <= left <= modulus or not 0 <= right <= modulus:
            raise ValueError(f"{name}: an operand is outside the digit box")
        left_high, left_low = unpack(split, positions, left)
        right_high, right_low = unpack(split, positions, right)
        got_high, got_low, fired = add_end_around(
            split, positions, left_high, left_low, right_high, right_low)
        total = pack(split, got_high, got_low)
        if total != (left + right) % modulus:
            raise ValueError(f"{name}: the ripple disagrees with integer arithmetic")
        back_high, back_low, _ = subtract_end_around(
            split, positions, got_high, got_low, right_high, right_low)
        difference = pack(split, back_high, back_low)
        if difference != left % modulus:
            raise ValueError(f"{name}: subtraction does not invert the addition")
        yield row(f"REF-B05-{name}", positions, split, left, right, total,
                  int(fired), difference)


def recover_cases():
    """Declared second-pass readings, with the range rejections."""
    return [
        ("READ-01", 2, 64, [8, 13], [60, 49], True),
        ("READ-02", 2, 64, [1, 1], [64, 64], True),
        ("READ-03", 2, 64, [64, 64], [1, 1], True),
        ("READ-04", 3, 128, [33, 65, 97], [96, 64, 32], True),
        # A multiplicity of zero leaves no digit.
        ("READ-ZERO-NU", 2, 64, [0, 5], [10, 10], False),
        ("READ-ZERO-MU", 2, 64, [5, 5], [0, 10], False),
        # Above the split.
        ("READ-BIG-NU", 2, 64, [65, 5], [10, 10], False),
        ("READ-BIG-MU", 2, 64, [5, 5], [10, 65], False),
    ]


def recover_rows():
    yield row("case", "positions", "split", "nu", "mu", "accepted", "high", "low",
              "exponent", "degree_d", "degree_a")
    for name, positions, split, nu, mu, declared in recover_cases():
        read = recover_digits(split, nu, mu)
        if (read is not None) != declared:
            raise ValueError(f"{name}: declared {declared} but the reading says otherwise")
        if read is None:
            yield row(f"REF-B05-{name}", positions, split, serialize(nu), serialize(mu),
                      0, "-", "-", "-", "-", "-")
            continue
        high, low = read
        # The saturation identities: every f_i and g_i is linear, so the degree
        # of each product is the sum of the multiplicities.
        degree_d = sum(value + 1 for value in high)
        degree_a = sum(split - value for value in low)
        if degree_d != sum(nu) or degree_a != sum(mu):
            raise ValueError(f"{name}: the saturation identities do not hold")
        yield row(f"REF-B05-{name}", positions, split, serialize(nu), serialize(mu), 1,
                  serialize(high), serialize(low), pack(split, high, low),
                  degree_d, degree_a)



def window_cases():
    """Digit vectors given directly to the two window predicates.

    The centring shift can never produce a digit outside the central window —
    that is what `Carry.bounds` says — so no case built through the shift can
    exercise a refusal from ``central``. A mutation sweep found exactly that
    gap: a ``central`` that accepts everything survived every other fixture.
    These cases hand it digits on purpose, on both sides of each of its four
    bounds.
    """
    return [
        # Dead centre, and the four corners of the admissible region.
        ("WINDOW-CENTRE", 2, 64, [32, 32], [32, 32], True),
        ("WINDOW-HIGH-FLOOR", 2, 64, [20, 20], [32, 32], True),
        ("WINDOW-HIGH-CEIL", 2, 64, [33, 33], [32, 32], True),
        ("WINDOW-LOW-FLOOR", 2, 64, [32, 32], [32, 32], True),
        ("WINDOW-LOW-CEIL", 2, 64, [32, 32], [45, 45], True),
        # One step outside each bound in turn.
        ("WINDOW-HIGH-UNDER", 2, 64, [19, 32], [32, 32], False),
        ("WINDOW-HIGH-OVER", 2, 64, [32, 34], [32, 32], False),
        ("WINDOW-LOW-UNDER", 2, 64, [32, 32], [31, 32], False),
        ("WINDOW-LOW-OVER", 2, 64, [32, 32], [32, 46], False),
        # The extremes of the digit range, which are far outside.
        ("WINDOW-ZERO", 2, 64, [0, 0], [0, 0], False),
        ("WINDOW-MAX", 2, 64, [63, 63], [63, 63], False),
        # A wider shape, where the margin and therefore the window differ.
        ("WINDOW-WIDE", 4, 128, [44, 64, 65, 44], [64, 84, 85, 64], True),
        ("WINDOW-WIDE-UNDER", 4, 128, [43, 64, 64, 64], [64, 64, 64, 64], False),
        ("WINDOW-WIDE-OVER", 4, 128, [64, 64, 64, 64], [64, 64, 64, 86], False),
    ]


def window_rows():
    yield row("case", "positions", "split", "high", "low", "centred", "position")
    for name, positions, split, high, low, declared in window_cases():
        if len(high) != positions or len(low) != positions:
            raise ValueError(f"{name}: digit vectors do not match the position count")
        if any(value >= split for value in high + low):
            raise ValueError(f"{name}: a half-digit is not below the split")
        failed = central(split, positions, high, low)
        if (failed is None) != declared:
            raise ValueError(
                f"{name}: declared centred={declared} but the predicate says "
                f"{failed is None}")
        yield row(f"REF-B05-{name}", positions, split, serialize(high), serialize(low),
                  int(failed is None), "-" if failed is None else failed)


def wide_cases():
    """Wide shapes, so the linear cost of the skeleton is measurable.

    The narrow fixtures all sit at two to four positions, where a per-position
    cost cannot be separated from the fixed overhead. These shapes sit at the
    admissibility boundary, where the split is exactly thirty-two per position,
    and each is a power of two as `Size` requires.
    """
    return [
        ("WIDE-16", 16, 512, "centred"),
        ("WIDE-64", 64, 2048, "centred"),
        ("WIDE-256", 256, 8192, "centred"),
        # The same shape as WIDE-64 with one position pushed a single step
        # past the window, so the refusal path is measured at width too.
        ("WIDE-REFUSE", 64, 2048, "not-approximate"),
    ]


def wide_digits(positions, split, declared):
    """Digits and multiplicities for one wide case.

    The exponent is far too large to write as one integer, so the fixture
    carries the digits themselves and the replay reads them rather than
    unpacking a value. The choice of digits is this reference's own: a stated
    recurrence, cycling the shortfall and the excess through zero and the full
    margin so both window extremes appear at width.
    """
    allowance = margin(positions)
    state = 0x9E3779B9 ^ (positions * 1000003) ^ split
    high, low, nu, mu = [], [], [], []
    for index in range(positions):
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        high.append(state % split)
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        low.append(state % split)
        shortfall = allowance if index % 3 == 0 else index % allowance
        excess = allowance if index % 4 == 0 else (index * 7) % allowance
        if declared == "not-approximate" and index == positions // 2:
            shortfall = allowance + 1
        nu.append((high[index] + shortfall) % split)
        mu.append((-low[index] - 1 + excess) % split)
    return high, low, nu, mu


def wide_rows():
    yield row("case", "positions", "split", "high", "low", "nu", "mu", "verdict",
              "position", "shifted_high", "shifted_low")
    for name, positions, split, declared in wide_cases():
        if not admissible(positions, split):
            raise ValueError(f"{name}: the shape is not admissible")
        high, low, nu, mu = wide_digits(positions, split, declared)
        failed = approximate(split, positions, high, low, nu, mu)
        if declared == "not-approximate":
            if failed is None:
                raise ValueError(f"{name}: declared refused but the window holds")
            yield row(f"REF-B05-{name}", positions, split, serialize(high), serialize(low),
                      serialize(nu), serialize(mu), "not-approximate", failed, "-", "-")
            continue
        if failed is not None:
            raise ValueError(f"{name}: declared centred but the window fails at {failed}")
        shift_high, shift_low = centre_shift(split, nu, mu)
        moved_high, moved_low, _ = add_end_around(
            split, positions, high, low, shift_high, shift_low)
        escaped = central(split, positions, moved_high, moved_low)
        if escaped is not None:
            raise ValueError(f"{name}: a shifted digit escaped at position {escaped}")
        back_high, back_low, _ = subtract_end_around(
            split, positions, moved_high, moved_low, shift_high, shift_low)
        if (back_high, back_low) != (high, low):
            raise ValueError(f"{name}: undoing the shift did not restore the digits")
        yield row(f"REF-B05-{name}", positions, split, serialize(high), serialize(low),
                  serialize(nu), serialize(mu), "centred", "-",
                  serialize(moved_high), serialize(moved_low))


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B05 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [f"{profile}/src/{name}.rs" for name in ("lib", "valuation_shift")]
    check_profile_snapshot(ROOT, record["code_snapshot"], paths)
    check_profile_anchors(ROOT, record["contracts"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true",
                        help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    choice = parser.parse_args()

    try:
        windows = self_check_windows()
        additions, wraps = self_check_carry()
        shifted, shapes = self_check_shift()
        inside, outside = self_check_box()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"the window algebra holds on {windows} exhaustive combinations at split 64")
    print(f"the end-around ripple agrees with integer arithmetic on {additions} "
          f"exhaustive additions ({wraps} wrapping), and subtraction inverts every one")
    print(f"{shifted} exponents over {shapes} admissible shapes were centred by the "
          f"shift and restored by undoing it, both routes agreeing")
    print(f"the digit box is exhaustive at split 4: {inside} values round trip and the "
          f"{outside} above it are refused, as is one above each admissible box")

    fixtures = []
    for name, build in {
        "digit_shapes.tsv": shape_rows,
        "centre_shift.tsv": shift_rows,
        "end_around.tsv": carry_rows,
        "second_pass.tsv": recover_rows,
        "central_window.tsv": window_rows,
        "wide_shift.tsv": wide_rows,
    }.items():
        path = FIXTURES / name
        try:
            rows = list(build())
        except ValueError as error:
            parser.exit(1, f"{error}\n")
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent B05 fixture differs: {path.relative_to(ROOT)}\n")
        relative = path.relative_to(ROOT).as_posix()
        fixtures.append({
            "path": relative,
            "case_count": len(rows) - 1,
            "sha256": hashlib.sha256(expected).hexdigest(),
        })
        print(f"{relative}: {len(rows) - 1} exact cases")
    if choice.check:
        try:
            check_scope_record(fixtures)
        except (KeyError, OSError, TypeError, ValueError) as error:
            parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
