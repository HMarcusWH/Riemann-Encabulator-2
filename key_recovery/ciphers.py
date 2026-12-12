"""Deterministic, deliberately weak educational ciphers for key-recovery tests.

Nothing in this module is suitable for protecting data.  The bounded key spaces
and public known-plaintext transcripts exist only for reproducible experiments.
The functions never read accounts, wallets, network services, or third-party
material.
"""

from __future__ import annotations

import hashlib
from itertools import permutations, product
import json
from math import factorial, gcd, isqrt
import random
from typing import Iterable, Iterator, Sequence


LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _require_int(value: int, low: int, high: int, name: str) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")


def _letters(text: str, alphabet: str = LATIN) -> str:
    if type(text) is not str:
        raise TypeError("text must be a string")
    result = "".join(character for character in text.upper() if character in alphabet)
    if not result:
        raise ValueError("text contains no symbols from the alphabet")
    return result


def _inverse(value: int, modulus: int) -> int:
    value %= modulus
    old_r, r = value, modulus
    old_s, s = 1, 0
    while r:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
    if old_r != 1:
        raise ValueError(f"{value} is not invertible modulo {modulus}")
    return old_s % modulus


# ---------------------------------------------------------------------------
# Hill cipher (2 x 2, modulo 26)


def hill_key_valid(key: Sequence[int], modulus: int = 26) -> bool:
    if len(key) != 4 or any(type(item) is not int for item in key):
        return False
    a, b, c, d = (item % modulus for item in key)
    return gcd((a * d - b * c) % modulus, modulus) == 1


def hill_inverse_key(key: Sequence[int], modulus: int = 26) -> tuple[int, int, int, int]:
    if not hill_key_valid(key, modulus):
        raise ValueError("Hill key must be an invertible 2 x 2 matrix")
    a, b, c, d = (item % modulus for item in key)
    scale = _inverse(a * d - b * c, modulus)
    return (scale * d % modulus, -scale * b % modulus,
            -scale * c % modulus, scale * a % modulus)


def hill_encrypt(plaintext: str, key: Sequence[int], *, pad: str = "X") -> str:
    clean = _letters(plaintext)
    if len(pad) != 1 or pad not in LATIN:
        raise ValueError("pad must be one uppercase Latin letter")
    if not hill_key_valid(key):
        raise ValueError("Hill key must be invertible modulo 26")
    if len(clean) % 2:
        clean += pad
    a, b, c, d = (item % 26 for item in key)
    output: list[str] = []
    for offset in range(0, len(clean), 2):
        x, y = (LATIN.index(clean[offset]), LATIN.index(clean[offset + 1]))
        output.extend((LATIN[(a * x + b * y) % 26],
                       LATIN[(c * x + d * y) % 26]))
    return "".join(output)


def hill_decrypt(ciphertext: str, key: Sequence[int]) -> str:
    clean = _letters(ciphertext)
    if len(clean) % 2:
        raise ValueError("Hill ciphertext must contain complete two-symbol blocks")
    return hill_encrypt(clean, hill_inverse_key(key))


def iter_hill_keys(values: Iterable[int] = range(26)) -> Iterator[tuple[int, int, int, int]]:
    domain = tuple(dict.fromkeys(int(item) % 26 for item in values))
    for key in product(domain, repeat=4):
        if hill_key_valid(key):
            yield key


# ---------------------------------------------------------------------------
# Vigenere cipher


def _vigenere_key(key: str | Sequence[int]) -> tuple[int, ...]:
    if isinstance(key, str):
        clean = _letters(key)
        return tuple(LATIN.index(character) for character in clean)
    result = tuple(key)
    if not result or any(type(item) is not int or not 0 <= item < 26 for item in result):
        raise ValueError("Vigenere key entries must be integers in [0, 25]")
    return result


def vigenere_encrypt(plaintext: str, key: str | Sequence[int]) -> str:
    clean, shifts = _letters(plaintext), _vigenere_key(key)
    return "".join(LATIN[(LATIN.index(character) + shifts[index % len(shifts)]) % 26]
                   for index, character in enumerate(clean))


def vigenere_decrypt(ciphertext: str, key: str | Sequence[int]) -> str:
    clean, shifts = _letters(ciphertext), _vigenere_key(key)
    return "".join(LATIN[(LATIN.index(character) - shifts[index % len(shifts)]) % 26]
                   for index, character in enumerate(clean))


def iter_vigenere_keys(length: int, alphabet_size: int = 26) -> Iterator[tuple[int, ...]]:
    _require_int(length, 1, 12, "length")
    _require_int(alphabet_size, 2, 26, "alphabet_size")
    yield from product(range(alphabet_size), repeat=length)


# ---------------------------------------------------------------------------
# Small-alphabet monoalphabetic substitution


def substitution_key_valid(key: str, alphabet: str) -> bool:
    return (type(key) is str and type(alphabet) is str and len(alphabet) >= 2
            and len(key) == len(alphabet) and len(set(alphabet)) == len(alphabet)
            and set(key) == set(alphabet))


def substitution_encrypt(plaintext: str, key: str, alphabet: str) -> str:
    if not substitution_key_valid(key, alphabet):
        raise ValueError("substitution key must be a permutation of the alphabet")
    clean = _letters(plaintext, alphabet)
    table = dict(zip(alphabet, key, strict=True))
    return "".join(table[character] for character in clean)


def substitution_decrypt(ciphertext: str, key: str, alphabet: str) -> str:
    if not substitution_key_valid(key, alphabet):
        raise ValueError("substitution key must be a permutation of the alphabet")
    clean = _letters(ciphertext, alphabet)
    table = dict(zip(key, alphabet, strict=True))
    return "".join(table[character] for character in clean)


def iter_substitution_keys(alphabet: str) -> Iterator[str]:
    if type(alphabet) is not str or len(alphabet) < 2 or len(set(alphabet)) != len(alphabet):
        raise ValueError("alphabet must contain at least two distinct symbols")
    for key in permutations(alphabet):
        yield "".join(key)


# ---------------------------------------------------------------------------
# S-DES (the conventional 10-bit teaching construction)


_P10 = (3, 5, 2, 7, 4, 10, 1, 9, 8, 6)
_P8 = (6, 3, 7, 4, 8, 5, 10, 9)
_IP = (2, 6, 3, 1, 4, 8, 5, 7)
_IP_INV = (4, 1, 3, 5, 7, 2, 8, 6)
_EP = (4, 1, 2, 3, 2, 3, 4, 1)
_P4 = (2, 4, 3, 1)
_S0 = ((1, 0, 3, 2), (3, 2, 1, 0), (0, 2, 1, 3), (3, 1, 3, 2))
_S1 = ((0, 1, 2, 3), (2, 0, 1, 3), (3, 0, 1, 0), (2, 1, 0, 3))


def _permute(value: int, width: int, positions: Sequence[int]) -> int:
    result = 0
    for position in positions:
        result = (result << 1) | ((value >> (width - position)) & 1)
    return result


def _rotl5(value: int, count: int) -> int:
    count %= 5
    return ((value << count) | (value >> (5 - count))) & 0x1F


def sdes_subkeys(key: int) -> tuple[int, int]:
    _require_int(key, 0, 0x3FF, "S-DES key")
    permuted = _permute(key, 10, _P10)
    left, right = permuted >> 5, permuted & 0x1F
    left, right = _rotl5(left, 1), _rotl5(right, 1)
    first = _permute((left << 5) | right, 10, _P8)
    left, right = _rotl5(left, 2), _rotl5(right, 2)
    second = _permute((left << 5) | right, 10, _P8)
    return first, second


def _sbox(value: int, box: Sequence[Sequence[int]]) -> int:
    row = ((value & 0b1000) >> 2) | (value & 1)
    column = (value >> 1) & 0b11
    return box[row][column]


def _sdes_round(state: int, subkey: int) -> int:
    left, right = state >> 4, state & 0x0F
    mixed = _permute(right, 4, _EP) ^ subkey
    substituted = (_sbox(mixed >> 4, _S0) << 2) | _sbox(mixed & 0x0F, _S1)
    return ((left ^ _permute(substituted, 4, _P4)) << 4) | right


def sdes_encrypt_block(block: int, key: int) -> int:
    _require_int(block, 0, 0xFF, "S-DES block")
    first, second = sdes_subkeys(key)
    state = _sdes_round(_permute(block, 8, _IP), first)
    state = ((state & 0x0F) << 4) | (state >> 4)
    return _permute(_sdes_round(state, second), 8, _IP_INV)


def sdes_decrypt_block(block: int, key: int) -> int:
    _require_int(block, 0, 0xFF, "S-DES block")
    first, second = sdes_subkeys(key)
    state = _sdes_round(_permute(block, 8, _IP), second)
    state = ((state & 0x0F) << 4) | (state >> 4)
    return _permute(_sdes_round(state, first), 8, _IP_INV)


def sdes_encrypt(data: bytes, key: int) -> bytes:
    if type(data) is not bytes:
        raise TypeError("S-DES input must be bytes")
    return bytes(sdes_encrypt_block(block, key) for block in data)


def sdes_decrypt(data: bytes, key: int) -> bytes:
    if type(data) is not bytes:
        raise TypeError("S-DES input must be bytes")
    return bytes(sdes_decrypt_block(block, key) for block in data)


def iter_sdes_keys(key_bits: int = 10) -> Iterator[int]:
    _require_int(key_bits, 1, 10, "key_bits")
    yield from range(1 << key_bits)


# ---------------------------------------------------------------------------
# Toy RSA


def is_prime(value: int) -> bool:
    if type(value) is not int or value < 2:
        return False
    if value % 2 == 0:
        return value == 2
    return all(value % candidate for candidate in range(3, isqrt(value) + 1, 2))


def toy_rsa_key(p: int, q: int, e: int = 17) -> dict[str, int]:
    if not is_prime(p) or not is_prime(q) or p == q:
        raise ValueError("toy RSA requires two distinct primes")
    phi = (p - 1) * (q - 1)
    if gcd(e, phi) != 1:
        raise ValueError("public exponent is not invertible modulo phi(n)")
    return {"p": min(p, q), "q": max(p, q), "n": p * q, "e": e,
            "d": _inverse(e, phi), "phi": phi}


def toy_rsa_encrypt(message: int, n: int, e: int) -> int:
    _require_int(message, 0, n - 1, "toy RSA message")
    return pow(message, e, n)


def toy_rsa_decrypt(ciphertext: int, n: int, d: int) -> int:
    _require_int(ciphertext, 0, n - 1, "toy RSA ciphertext")
    return pow(ciphertext, d, n)


def iter_toy_rsa_factors(n: int, *, maximum: int | None = None) -> Iterator[tuple[int, int]]:
    _require_int(n, 4, 1 << 63, "toy RSA modulus")
    stop = min(isqrt(n), maximum if maximum is not None else isqrt(n))
    for p in range(2, stop + 1):
        if n % p == 0:
            q = n // p
            if is_prime(p) and is_prime(q):
                yield min(p, q), max(p, q)


# ---------------------------------------------------------------------------
# Tiny substitution-permutation network: 8-bit block, bounded master key.


_SPN_SBOX = (0xE, 0x4, 0xD, 0x1, 0x2, 0xF, 0xB, 0x8,
             0x3, 0xA, 0x6, 0xC, 0x5, 0x9, 0x0, 0x7)
_SPN_INV = tuple(_SPN_SBOX.index(value) for value in range(16))
_SPN_PERM = (0, 4, 1, 5, 2, 6, 3, 7)
_SPN_PERM_INV = tuple(_SPN_PERM.index(index) for index in range(8))


def _spn_substitute(value: int, inverse: bool = False) -> int:
    box = _SPN_INV if inverse else _SPN_SBOX
    return (box[value >> 4] << 4) | box[value & 0x0F]


def _spn_permute(value: int, inverse: bool = False) -> int:
    permutation = _SPN_PERM_INV if inverse else _SPN_PERM
    result = 0
    for source in range(8):
        result |= ((value >> source) & 1) << permutation[source]
    return result


def spn_round_keys(key: int, key_bits: int = 12, rounds: int = 3) -> tuple[int, ...]:
    _require_int(key_bits, 8, 16, "SPN key_bits")
    _require_int(key, 0, (1 << key_bits) - 1, "SPN key")
    _require_int(rounds, 1, 8, "SPN rounds")
    mask = (1 << key_bits) - 1
    keys: list[int] = []
    state = key
    for round_index in range(rounds + 1):
        shift = (3 * round_index) % key_bits
        rotated = ((state << shift) | (state >> ((key_bits - shift) % key_bits))) & mask
        keys.append((rotated ^ (0x5A * round_index)) & 0xFF)
    return tuple(keys)


def spn_encrypt_block(block: int, key: int, *, key_bits: int = 12, rounds: int = 3) -> int:
    _require_int(block, 0, 0xFF, "SPN block")
    round_keys = spn_round_keys(key, key_bits, rounds)
    state = block
    for round_index in range(rounds):
        state = _spn_substitute(state ^ round_keys[round_index])
        if round_index + 1 < rounds:
            state = _spn_permute(state)
    return state ^ round_keys[-1]


def spn_decrypt_block(block: int, key: int, *, key_bits: int = 12, rounds: int = 3) -> int:
    _require_int(block, 0, 0xFF, "SPN block")
    round_keys = spn_round_keys(key, key_bits, rounds)
    state = block ^ round_keys[-1]
    for round_index in reversed(range(rounds)):
        if round_index + 1 < rounds:
            state = _spn_permute(state, inverse=True)
        state = _spn_substitute(state, inverse=True) ^ round_keys[round_index]
    return state


def iter_spn_keys(key_bits: int = 12) -> Iterator[int]:
    _require_int(key_bits, 8, 16, "SPN key_bits")
    yield from range(1 << key_bits)


# ---------------------------------------------------------------------------
# Independently seeded challenge generation


_LEVEL = {"easy": 0, "medium": 1, "hard": 2}


def _canonical_digest(value) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def _rng(seed: int | str, family: str, difficulty: str, control: str) -> random.Random:
    return random.Random(f"encabulator-key-recovery-v1|{seed}|{family}|{difficulty}|{control}")


def _unique_pairs(encrypt, keys: Iterable[int], secret: int, rng: random.Random,
                  *, minimum: int = 2, maximum: int = 16) -> list[dict[str, int]]:
    """Add public pairs until the bounded key space has one surviving key."""
    candidates = list(keys)
    pairs: list[dict[str, int]] = []
    used: set[int] = set()
    while len(candidates) > 1 or len(pairs) < minimum:
        if len(pairs) >= maximum:
            raise RuntimeError("could not make bounded teaching challenge unique")
        plain = rng.randrange(256)
        if plain in used:
            continue
        used.add(plain)
        cipher = encrypt(plain, secret)
        pairs.append({"plaintext": plain, "ciphertext": cipher})
        candidates = [key for key in candidates if encrypt(plain, key) == cipher]
    if candidates != [secret]:
        raise RuntimeError("secret key escaped bounded candidate set")
    return pairs


def generate_challenge(family: str, seed: int | str, difficulty: str = "easy",
                       control: str = "random") -> tuple[dict, dict]:
    """Return ``(public_challenge, withheld_answer)`` for one bounded experiment.

    ``control`` is either ``random`` or ``structured``.  No secret is included in
    the public dictionary.  The caller is expected to store it separately and
    commit to its digest before invoking a solver.
    """
    # Also accept the harness-friendly positional order
    # ``(family, difficulty, seed, control)`` without weakening the explicit
    # keyword API used by the report scripts.
    if seed in _LEVEL and difficulty not in _LEVEL:
        seed, difficulty = difficulty, str(seed)
    if difficulty not in _LEVEL:
        raise ValueError("difficulty must be easy, medium, or hard")
    if control not in ("random", "structured"):
        raise ValueError("control must be random or structured")
    family = {"rsa": "toy_rsa", "spn": "toy_spn"}.get(family, family)
    level = _LEVEL[difficulty]
    rng = _rng(seed, family, difficulty, control)
    common = {"format": "educational-key-recovery/1", "family": family,
              "difficulty": difficulty, "control": control,
              "scope": "deliberately weakened non-production system"}

    if family == "hill":
        domain_size = (4, 8, 12)[level]
        keys = list(iter_hill_keys(range(domain_size)))
        key = keys[rng.randrange(len(keys))]
        if control == "structured":
            plaintext = "BAAB" + LATIN[: 4 + 2 * level]
        else:
            # Retain two basis blocks so the declared key, rather than merely
            # an equivalent action on the sampled blocks, is identifiable.
            plaintext = "BAAB" + "".join(rng.choice(LATIN) for _ in range(4 + 4 * level))
        public = {**common, "modulus": 26, "dimension": 2,
                  "coefficient_values": list(range(domain_size)),
                  "keyspace_size": len(keys),
                  "keyspace_definition": "invertible 2x2 matrices over the declared coefficient values",
                  "pairs": [{"plaintext": plaintext, "ciphertext": hill_encrypt(plaintext, key)}]}
        secret = {"key": list(key)}

    elif family == "vigenere":
        length = (2, 3, 4)[level]
        key = tuple(rng.randrange(26) for _ in range(length))
        plaintext = ((LATIN[:length] if control == "structured" else
                      "".join(rng.choice(LATIN) for _ in range(length)))
                     + "RECOVERTHISKEY"[: 5 + 2 * level])
        public = {**common, "alphabet_size": 26, "key_length": length,
                  "keyspace_size": 26 ** length,
                  "keyspace_definition": "all fixed-length base-26 shift tuples",
                  "pairs": [{"plaintext": plaintext,
                             "ciphertext": vigenere_encrypt(plaintext, key)}]}
        secret = {"key": list(key)}

    elif family == "substitution":
        size = (6, 7, 8)[level]
        alphabet = LATIN[:size]
        key_list = list(alphabet)
        rng.shuffle(key_list)
        key = "".join(key_list)
        if control == "structured":
            plaintext = alphabet + alphabet[::-1]
        else:
            body = [rng.choice(alphabet) for _ in range(2 * size)]
            plaintext = alphabet + "".join(body)
        public = {**common, "alphabet": alphabet,
                  "keyspace_size": factorial(size),
                  "keyspace_definition": "all permutations of the declared teaching alphabet",
                  "pairs": [{"plaintext": plaintext,
                             "ciphertext": substitution_encrypt(plaintext, key, alphabet)}]}
        secret = {"key": key}

    elif family == "sdes":
        key_bits = (6, 8, 10)[level]
        key = rng.randrange(1 << key_bits)
        if control == "structured":
            fixed = iter((0x00, 0xFF, 0xAA, 0x55, 0x81, 0x18))
            pair_rng = random.Random(rng.random())
            def choose_plain() -> int:
                return next(fixed, pair_rng.randrange(256))
        else:
            choose_plain = lambda: rng.randrange(256)
        candidates = list(iter_sdes_keys(key_bits))
        pairs: list[dict[str, int]] = []
        used: set[int] = set()
        while len(candidates) > 1 or len(pairs) < 2:
            plain = choose_plain()
            if plain in used:
                continue
            used.add(plain)
            cipher = sdes_encrypt_block(plain, key)
            pairs.append({"plaintext": plain, "ciphertext": cipher})
            candidates = [candidate for candidate in candidates
                          if sdes_encrypt_block(plain, candidate) == cipher]
            if len(pairs) > 16:
                raise RuntimeError("S-DES teaching transcript stayed ambiguous")
        public = {**common, "key_bits": key_bits, "keyspace_size": 1 << key_bits,
                  "keyspace_definition": "all unsigned integers representable by key_bits",
                  "pairs": pairs}
        secret = {"key": key}

    elif family == "toy_rsa":
        ranges = ((11, 47), (47, 127), (127, 317))
        low, high = ranges[level]
        primes = [value for value in range(low, high + 1) if is_prime(value)]
        while True:
            p, q = rng.sample(primes, 2)
            for exponent in (17, 5, 3, 257):
                try:
                    key = toy_rsa_key(p, q, exponent)
                    break
                except ValueError:
                    continue
            else:
                continue
            break
        message = 2 if control == "structured" else rng.randrange(2, key["n"] - 1)
        public = {**common, "n": key["n"], "e": key["e"],
                  "factor_min": low, "factor_bound": high,
                  "keyspace_size": len(primes) * (len(primes) - 1) // 2,
                  "keyspace_definition": "unordered distinct prime pairs in [factor_min, factor_bound]",
                  "pairs": [{"plaintext": message,
                             "ciphertext": toy_rsa_encrypt(message, key["n"], key["e"])}]}
        secret = {name: key[name] for name in ("p", "q", "d")}

    elif family == "toy_spn":
        key_bits = (8, 10, 12)[level]
        key = rng.randrange(1 << key_bits)
        keys = list(iter_spn_keys(key_bits))
        if control == "structured":
            fixed = iter((0x00, 0xFF, 0x0F, 0xF0, 0xAA, 0x55))
            pair_rng = random.Random(rng.random())
            def choose_plain() -> int:
                return next(fixed, pair_rng.randrange(256))
        else:
            choose_plain = lambda: rng.randrange(256)
        candidates = keys
        pairs = []
        used = set()
        while len(candidates) > 1 or len(pairs) < 2:
            plain = choose_plain()
            if plain in used:
                continue
            used.add(plain)
            cipher = spn_encrypt_block(plain, key, key_bits=key_bits)
            pairs.append({"plaintext": plain, "ciphertext": cipher})
            candidates = [candidate for candidate in candidates
                          if spn_encrypt_block(plain, candidate, key_bits=key_bits) == cipher]
            if len(pairs) > 16:
                raise RuntimeError("SPN teaching transcript stayed ambiguous")
        public = {**common, "key_bits": key_bits, "rounds": 3,
                  "keyspace_size": 1 << key_bits,
                  "keyspace_definition": "all unsigned integers representable by key_bits",
                  "pairs": pairs}
        secret = {"key": key}

    else:
        raise ValueError("unsupported educational cipher family")

    return public, secret


def public_key_matches(challenge: dict, recovered: dict) -> bool:
    """Check a recovered key only from the public transcript (not the answer)."""
    family = {"rsa": "toy_rsa", "spn": "toy_spn"}.get(
        challenge.get("family"), challenge.get("family"))
    try:
        if family == "hill":
            key = tuple(recovered["key"])
            return (all(value in challenge["coefficient_values"] for value in key)
                    and all(hill_encrypt(pair["plaintext"], key) == pair["ciphertext"]
                            for pair in challenge["pairs"]))
        if family == "vigenere":
            key = tuple(recovered["key"])
            return (len(key) == challenge["key_length"]
                    and all(vigenere_encrypt(pair["plaintext"], key) == pair["ciphertext"]
                            for pair in challenge["pairs"]))
        if family == "substitution":
            key, alphabet = recovered["key"], challenge["alphabet"]
            return all(substitution_encrypt(pair["plaintext"], key, alphabet) == pair["ciphertext"]
                       for pair in challenge["pairs"])
        if family == "sdes":
            key = recovered["key"]
            return (0 <= key < 1 << challenge["key_bits"]
                    and all(sdes_encrypt_block(pair["plaintext"], key) == pair["ciphertext"]
                            for pair in challenge["pairs"]))
        if family == "toy_rsa":
            p, q, d = recovered["p"], recovered["q"], recovered["d"]
            candidate = toy_rsa_key(p, q, challenge["e"])
            return (candidate["n"] == challenge["n"] and candidate["d"] == d
                    and all(toy_rsa_decrypt(pair["ciphertext"], candidate["n"], d)
                            == pair["plaintext"] for pair in challenge["pairs"]))
        if family == "toy_spn":
            key = recovered["key"]
            return (0 <= key < 1 << challenge["key_bits"]
                    and all(spn_encrypt_block(pair["plaintext"], key,
                                              key_bits=challenge["key_bits"],
                                              rounds=challenge["rounds"]) == pair["ciphertext"]
                            for pair in challenge["pairs"]))
    except (KeyError, TypeError, ValueError):
        return False
    return False


def verify_key(challenge: dict, recovered: dict) -> bool:
    """Alias used by the benchmark harness."""
    return public_key_matches(challenge, recovered)


class _Counts:
    def __init__(self, meter=None):
        self.meter = meter
        self.operations = 0
        self.candidate_trials = 0

    def tick(self, count: int = 1, category: str = "math", *, trial: bool = False) -> None:
        self.operations += count
        if trial:
            self.candidate_trials += count
        if self.meter is not None:
            try:
                self.meter.tick(count=count, category=category)
            except TypeError:
                self.meter.tick(count)

    def result(self, challenge: dict, method: str, matches: list[dict]) -> dict:
        family = challenge["family"]
        candidate = matches[0] if len(matches) == 1 else None
        return {"candidate": candidate,
                "status": "recovered" if candidate is not None else
                          ("ambiguous" if matches else "not_found"),
                "metrics": {"operations": self.operations,
                            "candidate_trials": self.candidate_trials},
                "certificate": {"format": "educational-key-recovery-certificate/1",
                                "family": family, "method": method,
                                "equivalent_candidates": len(matches),
                                "public_sha256": _canonical_digest(challenge),
                                "transcript_sha256": _canonical_digest(challenge["pairs"]),
                                "candidate_sha256": (_canonical_digest(candidate)
                                                     if candidate is not None else None)}}


def _bounded_candidates(challenge: dict) -> Iterable[dict]:
    family = {"rsa": "toy_rsa", "spn": "toy_spn"}.get(
        challenge["family"], challenge["family"])
    if family == "hill":
        return ({"key": list(key)} for key in iter_hill_keys(challenge["coefficient_values"]))
    if family == "vigenere":
        return ({"key": list(key)} for key in iter_vigenere_keys(challenge["key_length"],
                                                                  challenge["alphabet_size"]))
    if family == "substitution":
        return ({"key": key} for key in iter_substitution_keys(challenge["alphabet"]))
    if family == "sdes":
        return ({"key": key} for key in iter_sdes_keys(challenge["key_bits"]))
    if family == "toy_spn":
        return ({"key": key} for key in iter_spn_keys(challenge["key_bits"]))
    raise ValueError("unsupported educational cipher family")


def recover_exhaustive(challenge: dict, meter=None) -> dict:
    """Search the complete declared teaching keyspace and retain all matches."""
    counts = _Counts(meter)
    matches: list[dict] = []
    family = {"rsa": "toy_rsa", "spn": "toy_spn"}.get(
        challenge["family"], challenge["family"])
    if family == "toy_rsa":
        primes = [value for value in range(challenge["factor_min"],
                                            challenge["factor_bound"] + 1)
                  if is_prime(value)]
        for index, p in enumerate(primes):
            for q in primes[index + 1:]:
                counts.tick(category="candidate_prime_pair", trial=True)
                counts.tick(category="product_check")
                if p * q != challenge["n"]:
                    continue
                try:
                    key = toy_rsa_key(p, q, challenge["e"])
                except ValueError:
                    continue
                candidate = {name: key[name] for name in ("p", "q", "d")}
                counts.tick(len(challenge["pairs"]), category="transcript_check")
                if public_key_matches(challenge, candidate):
                    matches.append(candidate)
        return counts.result(challenge, "exhaustive", matches)
    for candidate in _bounded_candidates(challenge):
        counts.tick(category="candidate", trial=True)
        counts.tick(len(challenge["pairs"]), category="transcript_check")
        if public_key_matches(challenge, candidate):
            matches.append(candidate)
    return counts.result(challenge, "exhaustive", matches)


def _hill_blocks(challenge: dict) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    plaintext: list[tuple[int, int]] = []
    ciphertext: list[tuple[int, int]] = []
    for pair in challenge["pairs"]:
        left, right = _letters(pair["plaintext"]), _letters(pair["ciphertext"])
        if len(left) % 2:
            left += "X"
        for offset in range(0, len(left), 2):
            plaintext.append((LATIN.index(left[offset]), LATIN.index(left[offset + 1])))
            ciphertext.append((LATIN.index(right[offset]), LATIN.index(right[offset + 1])))
    return plaintext, ciphertext


def recover_conventional(challenge: dict, meter=None) -> dict:
    """Use the best simple educational solver applicable to the family."""
    family = {"rsa": "toy_rsa", "spn": "toy_spn"}.get(
        challenge["family"], challenge["family"])
    counts = _Counts(meter)
    matches: list[dict] = []

    if family == "hill":
        plain, cipher = _hill_blocks(challenge)
        recovered = None
        for first in range(len(plain)):
            for second in range(first + 1, len(plain)):
                x1, y1 = plain[first]
                x2, y2 = plain[second]
                determinant = (x1 * y2 - x2 * y1) % 26
                counts.tick(3, category="plaintext_determinant")
                if gcd(determinant, 26) != 1:
                    continue
                scale = _inverse(determinant, 26)
                u1, v1 = cipher[first]
                u2, v2 = cipher[second]
                recovered = ((u1 * y2 - u2 * y1) * scale % 26,
                             (-u1 * x2 + u2 * x1) * scale % 26,
                             (v1 * y2 - v2 * y1) * scale % 26,
                             (-v1 * x2 + v2 * x1) * scale % 26)
                counts.tick(17, category="modular_matrix_inverse")
                break
            if recovered is not None:
                break
        if (recovered is not None
                and all(value in challenge["coefficient_values"] for value in recovered)):
            candidate = {"key": list(recovered)}
            if public_key_matches(challenge, candidate):
                matches.append(candidate)

    elif family == "vigenere":
        length = challenge["key_length"]
        shifts: list[int | None] = [None] * length
        valid = True
        for pair in challenge["pairs"]:
            plain, cipher = _letters(pair["plaintext"]), _letters(pair["ciphertext"])
            for index, (left, right) in enumerate(zip(plain, cipher, strict=True)):
                counts.tick(category="modular_difference")
                shift = (LATIN.index(right) - LATIN.index(left)) % 26
                slot = index % length
                if shifts[slot] is not None and shifts[slot] != shift:
                    valid = False
                shifts[slot] = shift
        if valid and all(shift is not None for shift in shifts):
            matches = [{"key": [int(shift) for shift in shifts]}]

    elif family == "substitution":
        alphabet = challenge["alphabet"]
        mapping: dict[str, str] = {}
        reverse: dict[str, str] = {}
        valid = True
        for pair in challenge["pairs"]:
            plain = _letters(pair["plaintext"], alphabet)
            cipher = _letters(pair["ciphertext"], alphabet)
            for left, right in zip(plain, cipher, strict=True):
                counts.tick(category="mapping_constraint")
                if ((left in mapping and mapping[left] != right)
                        or (right in reverse and reverse[right] != left)):
                    valid = False
                mapping[left], reverse[right] = right, left
        if valid and set(mapping) == set(alphabet):
            matches = [{"key": "".join(mapping[symbol] for symbol in alphabet)}]

    elif family == "toy_rsa":
        n, bound = challenge["n"], challenge["factor_bound"]
        for p in range(2, min(isqrt(n), bound) + 1):
            counts.tick(category="trial_division", trial=True)
            if n % p == 0 and is_prime(p) and is_prime(n // p):
                key = toy_rsa_key(p, n // p, challenge["e"])
                matches.append({name: key[name] for name in ("p", "q", "d")})

    else:
        # There is no stronger general classroom solver in this controlled
        # implementation for S-DES or the tiny SPN; use their bounded keyspace.
        return recover_exhaustive(challenge, meter)

    matches = [candidate for candidate in matches if public_key_matches(challenge, candidate)]
    return counts.result(challenge, "conventional", matches)


def verify_certificate(challenge: dict, candidate: dict | None, certificate: dict,
                       meter=None, solver=None) -> bool:
    """Replay the certificate with the same independently selected method.

    A conventional certificate is replayed by the applicable direct algebra or
    bounded trial-division solver.  An exhaustive certificate is replayed by
    complete declared-keyspace enumeration.  This prevents certificate checking
    from silently charging an exhaustive uniqueness proof to a direct solver.
    ``solver`` is accepted as harness metadata; the bound method comes from the
    certificate itself.
    """
    fields = {"format", "family", "method", "equivalent_candidates",
              "public_sha256", "transcript_sha256", "candidate_sha256"}
    if (type(challenge) is not dict or type(candidate) is not dict
            or type(certificate) is not dict or set(certificate) != fields
            or certificate.get("format") != "educational-key-recovery-certificate/1"
            or certificate.get("family") != challenge.get("family")
            or type(certificate.get("method")) is not str
            or type(certificate.get("equivalent_candidates")) is not int
            or certificate.get("public_sha256") != _canonical_digest(challenge)
            or certificate.get("transcript_sha256") != _canonical_digest(challenge.get("pairs"))
            or certificate.get("candidate_sha256") != _canonical_digest(candidate)
            or not public_key_matches(challenge, candidate)):
        return False

    try:
        if certificate["method"] == "conventional":
            replay = recover_conventional(challenge, meter)
        elif certificate["method"] == "exhaustive":
            replay = recover_exhaustive(challenge, meter)
        else:
            return False
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return False
    return (replay.get("status") == "recovered"
            and replay.get("candidate") == candidate
            and replay.get("certificate") == certificate
            and certificate["equivalent_candidates"] == 1)
