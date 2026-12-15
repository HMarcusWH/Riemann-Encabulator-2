"""Shape and input binding for the caller's lexicographic dense weight file."""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from math import prod
from os import fstat
from pathlib import Path
import re
from stat import S_ISREG

from .common import RAT, bounded_int, fields, number, require

MAX_BYTES = 64 * 1024 * 1024
MAX_LINE = 515  # sign, 256 digits, slash, 256 digits, mandatory LF
MAX_CELLS = 32768


def validate(spec, words):
    fields(spec, ("encoding", "order", "count", "bytes", "sha256"))
    require(spec["encoding"] == "rational-lines-v1" and spec["order"] == "lexicographic",
            "unknown word weight encoding or order")
    bounded_int(spec["count"], words, words, "weight count")
    bounded_int(spec["bytes"], 2*words, min(MAX_BYTES, MAX_LINE*words), "weight byte length")
    require(type(spec["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", spec["sha256"]),
            "invalid weight digest")


def layout(masks, n):
    """Minimize the two table sizes, with a bound on live suffix coordinates."""
    count = prod(map(len, masks))
    choices = []
    p = 1
    for i, mask in enumerate(masks, start=1):
        p *= len(mask)
        s = count // p
        if n*s <= MAX_CELLS:
            choices.append((p+s, s, i))
    _, columns, split = min(choices)
    return split, columns


def integral(q):
    """Use exact native integers when possible inside the dense multiply-add loop."""
    return q.numerator if q.denominator == 1 else q


@contextmanager
def weights(spec, path, meter):
    """Only return from the with block after checking the exact bytes used."""
    require(isinstance(path, (str, Path)), "missing separate weight file")
    path = Path(path)
    require(path.is_file(), "weight source must be a regular file")
    seen = size = 0
    digest = sha256()
    with path.open("rb") as stream:
        info = fstat(stream.fileno())
        require(S_ISREG(info.st_mode) and info.st_size == spec["bytes"], "weight file size mismatch")

        @lru_cache(maxsize=256)
        def parse(line):
            text = line[:-1].decode("ascii")
            # Canonical integers need no Fraction allocation or reduction.
            # Leave fractions and all malformed records to the usual parser.
            if "/" not in text and len(text.lstrip("-")) <= 256 and RAT.fullmatch(text):
                return int(text)
            return integral(number(text))

        def read():
            nonlocal seen, size
            meter.tick()
            line = stream.readline(MAX_LINE + 1)
            require(seen < spec["count"] and len(line) <= MAX_LINE and line.endswith(b"\n"),
                    "missing or overlong canonical weight record")
            if len(line) >= 64:
                meter.tick(len(line) // 64)
            size += len(line)
            require(size <= spec["bytes"], "unexpected weight bytes")
            seen += 1
            digest.update(line)
            return meter.observe(parse(line))

        yield read
        require(seen == spec["count"] and size == spec["bytes"] and not stream.read(1),
                "weight coverage or trailing bytes")
        require(digest.hexdigest() == spec["sha256"], "weight file digest mismatch")
