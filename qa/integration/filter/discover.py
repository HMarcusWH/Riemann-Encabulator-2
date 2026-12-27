"""Optional two-orientation candidate recovery for finite positive-real filters.

Use recover(matrix, allow_bounds=True) to include versioned interval certificates.
Add refine=True to try a narrower independently checked interval.
The input matrix is independent of the numerical optimizer. For a strict square-cell problem use
interval_matrix(height, numerator, denominator). Only discovery loads SciPy.
"""


def _reference():
    if __package__:
        from . import regenerate
    else:
        import regenerate
    return regenerate


def interval_matrix(height, numerator=9, denominator=8):
    """Use open cells k² < v < (numerator/denominator) k².

    Heights 4, 8, ..., 4096 and 1 < ratio <= 5/4 require fewer than
    21 million sieve entries, even at the largest allowed endpoint.
    """
    ref = _reference()
    source = ref.cells(height, numerator, denominator)
    return ref.coefficients(source, height.bit_length() - 1)


def _solver():
    # The fixture module resolves the analytical checkout on explicit use.
    _reference()
    import positive_real_lp
    return positive_real_lp


def recover(matrix, *, allow_bounds=False, refine=False):
    """Report a verified optimum, an opt-in interval, or an open result."""
    if type(refine) is not bool or (refine and not allow_bounds):
        raise ValueError("refinement requires explicit bounds opt-in")
    result = _solver().recover(matrix, allow_bounds=allow_bounds)
    if refine and result["status"] == "bounded":
        from positive_real_refinement import tighten
        return tighten(_reference().problem(matrix), result)
    return result


def propose(matrix):
    """Compatibility API. Returns only an exactly verified witness."""
    return _solver().propose(matrix)


def main():
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new file, never overwritten")
    parser.add_argument("--height", type=int, help="one power of two, 4 through 4096")
    parser.add_argument("--ratio", help="open right endpoint p/q, 1 < p/q <= 5/4 (default 9/8)")
    parser.add_argument("--bounds", action="store_true", help="allow a checked interval for a single height")
    parser.add_argument("--refine", action="store_true", help="try a tighter active-set interval with --bounds")
    args = parser.parse_args()
    if args.refine and not args.bounds:
        parser.error("--refine requires --bounds")
    if args.output.exists():
        parser.error("output already exists")
    ref = _reference()
    if args.height is None:
        if args.bounds:
            parser.error("--bounds requires --height")
        if args.ratio is not None:
            parser.error("--ratio requires --height")
        # Keep the original nine-record file format and canonical bytes.
        table = ref.cells(4096)
        payload = {}
        for exponent in range(4, 13):
            matrix = ref.coefficients(table, exponent)
            proposal = propose(matrix)
            print(exponent, proposal["value"], proposal["boundary"], flush=True)
            payload[str(exponent)] = ref.checked(matrix, proposal)
    else:
        parts = ("9/8" if args.ratio is None else args.ratio).split("/")
        if len(parts) != 2 or any(not (p.isascii() and p.isdecimal() and len(p) <= 10) for p in parts):
            parser.error("expected a ratio p/q of positive integers")
        try:
            ratio = ref.interval_ratio(args.height, *map(int, parts))
        except ValueError as exc:
            parser.error(str(exc))
        matrix = interval_matrix(args.height, ratio.numerator, ratio.denominator)
        payload = dict(recover(matrix, allow_bounds=args.bounds, refine=args.refine),
                       height=args.height, ratio=str(ratio))
        print(args.height, ratio, payload["status"], flush=True)
    with args.output.open("xb") as f:
        f.write(ref.wire(payload))


if __name__ == "__main__":
    main()
