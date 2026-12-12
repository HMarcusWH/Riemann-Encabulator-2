"""Modern-algorithm known-answer tests, deliberately separate from key recovery.

This module contains small, dependency-free reference computations.  Passing a
case establishes compatibility with one published vector; it is not evidence of
key recovery, cryptanalysis, side-channel resistance, or production suitability.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import base64
import hashlib
import struct
from typing import Callable


@dataclass(frozen=True)
class KatResult:
    algorithm: str
    vector: str
    standard: str
    source_url: str
    expected_hex: str
    actual_hex: str
    passed: bool
    scope: str = "known-answer computation only; not key recovery"

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _rotl8(value: int, count: int) -> int:
    return ((value << count) | (value >> (8 - count))) & 0xFF


def _gf_mul(left: int, right: int) -> int:
    result = 0
    for _ in range(8):
        if right & 1:
            result ^= left
        left = ((left << 1) ^ (0x11B if left & 0x80 else 0)) & 0xFF
        right >>= 1
    return result


def _gf_pow(value: int, exponent: int) -> int:
    result = 1
    while exponent:
        if exponent & 1:
            result = _gf_mul(result, value)
        value = _gf_mul(value, value)
        exponent >>= 1
    return result


def _aes_sbox_byte(value: int) -> int:
    inverse = 0 if value == 0 else _gf_pow(value, 254)
    return (inverse ^ _rotl8(inverse, 1) ^ _rotl8(inverse, 2)
            ^ _rotl8(inverse, 3) ^ _rotl8(inverse, 4) ^ 0x63)


AES_SBOX = tuple(_aes_sbox_byte(value) for value in range(256))


def _aes_rcon(index: int) -> int:
    value = 1
    for _ in range(1, index):
        value = _gf_mul(value, 2)
    return value


def _aes_expand_key(key: bytes) -> list[bytes]:
    if len(key) not in (16, 32):
        raise ValueError("AES reference supports 128- and 256-bit keys")
    nk = len(key) // 4
    rounds = nk + 6
    words = [list(key[offset:offset + 4]) for offset in range(0, len(key), 4)]
    for index in range(nk, 4 * (rounds + 1)):
        temp = words[index - 1][:]
        if index % nk == 0:
            temp = temp[1:] + temp[:1]
            temp = [AES_SBOX[value] for value in temp]
            temp[0] ^= _aes_rcon(index // nk)
        elif nk > 6 and index % nk == 4:
            temp = [AES_SBOX[value] for value in temp]
        words.append([left ^ right for left, right in zip(words[index - nk], temp)])
    return [bytes(sum(words[4 * turn:4 * turn + 4], []))
            for turn in range(rounds + 1)]


def _aes_add_round_key(state: bytearray, key: bytes) -> None:
    for index, value in enumerate(key):
        state[index] ^= value


def _aes_shift_rows(state: bytearray) -> None:
    old = state[:]
    for row in range(4):
        for column in range(4):
            state[4 * column + row] = old[4 * ((column + row) % 4) + row]


def _aes_mix_columns(state: bytearray) -> None:
    for column in range(4):
        offset = 4 * column
        a0, a1, a2, a3 = state[offset:offset + 4]
        state[offset:offset + 4] = bytes((
            _gf_mul(a0, 2) ^ _gf_mul(a1, 3) ^ a2 ^ a3,
            a0 ^ _gf_mul(a1, 2) ^ _gf_mul(a2, 3) ^ a3,
            a0 ^ a1 ^ _gf_mul(a2, 2) ^ _gf_mul(a3, 3),
            _gf_mul(a0, 3) ^ a1 ^ a2 ^ _gf_mul(a3, 2),
        ))


def aes_encrypt_block(key: bytes, plaintext: bytes) -> bytes:
    """Encrypt one block with the FIPS 197 forward cipher."""
    if len(plaintext) != 16:
        raise ValueError("AES plaintext must be one 16-byte block")
    round_keys = _aes_expand_key(key)
    state = bytearray(plaintext)
    _aes_add_round_key(state, round_keys[0])
    for round_key in round_keys[1:-1]:
        state[:] = bytes(AES_SBOX[value] for value in state)
        _aes_shift_rows(state)
        _aes_mix_columns(state)
        _aes_add_round_key(state, round_key)
    state[:] = bytes(AES_SBOX[value] for value in state)
    _aes_shift_rows(state)
    _aes_add_round_key(state, round_keys[-1])
    return bytes(state)


def _rotl32(value: int, count: int) -> int:
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def _quarter_round(state: list[int], a: int, b: int, c: int, d: int) -> None:
    state[a] = (state[a] + state[b]) & 0xFFFFFFFF
    state[d] = _rotl32(state[d] ^ state[a], 16)
    state[c] = (state[c] + state[d]) & 0xFFFFFFFF
    state[b] = _rotl32(state[b] ^ state[c], 12)
    state[a] = (state[a] + state[b]) & 0xFFFFFFFF
    state[d] = _rotl32(state[d] ^ state[a], 8)
    state[c] = (state[c] + state[d]) & 0xFFFFFFFF
    state[b] = _rotl32(state[b] ^ state[c], 7)


def chacha20_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    """Return the RFC 8439 ChaCha20 block for a 256-bit key and 96-bit nonce."""
    if len(key) != 32 or len(nonce) != 12 or not 0 <= counter < 2**32:
        raise ValueError("ChaCha20 requires a 32-byte key, 12-byte nonce and u32 counter")
    initial = list(struct.unpack("<4I", b"expand 32-byte k"))
    initial += list(struct.unpack("<8I", key))
    initial += [counter]
    initial += list(struct.unpack("<3I", nonce))
    state = initial[:]
    for _ in range(10):
        _quarter_round(state, 0, 4, 8, 12)
        _quarter_round(state, 1, 5, 9, 13)
        _quarter_round(state, 2, 6, 10, 14)
        _quarter_round(state, 3, 7, 11, 15)
        _quarter_round(state, 0, 5, 10, 15)
        _quarter_round(state, 1, 6, 11, 12)
        _quarter_round(state, 2, 7, 8, 13)
        _quarter_round(state, 3, 4, 9, 14)
    return struct.pack("<16I", *((value + initial[index]) & 0xFFFFFFFF
                                  for index, value in enumerate(state)))


def poly1305_mac(key: bytes, message: bytes) -> bytes:
    """Compute the one-time authenticator from RFC 8439 section 2.5."""
    if len(key) != 32:
        raise ValueError("Poly1305 one-time key must contain 32 bytes")
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:], "little")
    accumulator = 0
    modulus = (1 << 130) - 5
    for offset in range(0, len(message), 16):
        block = message[offset:offset + 16]
        number = int.from_bytes(block + b"\x01", "little")
        accumulator = ((accumulator + number) * r) % modulus
    tag = (accumulator + s) % (1 << 128)
    return tag.to_bytes(16, "little")


def _read_der_tlv(data: bytes, offset: int) -> tuple[int, bytes, int]:
    if offset + 2 > len(data):
        raise ValueError("truncated DER value")
    tag = data[offset]
    first = data[offset + 1]
    offset += 2
    if first & 0x80:
        count = first & 0x7F
        if count == 0 or count > 4 or offset + count > len(data):
            raise ValueError("invalid DER length")
        length = int.from_bytes(data[offset:offset + count], "big")
        offset += count
    else:
        length = first
    end = offset + length
    if end > len(data):
        raise ValueError("truncated DER content")
    return tag, data[offset:end], end


def _der_children(content: bytes) -> list[tuple[int, bytes]]:
    values = []
    offset = 0
    while offset < len(content):
        tag, value, offset = _read_der_tlv(content, offset)
        values.append((tag, value))
    return values


def _pkcs8_rsa_private_numbers(pem: str) -> tuple[int, int, int]:
    lines = [line.strip() for line in pem.splitlines() if not line.startswith("-----")]
    der = base64.b64decode("".join(lines), validate=True)
    tag, outer, end = _read_der_tlv(der, 0)
    if tag != 0x30 or end != len(der):
        raise ValueError("invalid PKCS#8 sequence")
    fields = _der_children(outer)
    if len(fields) != 3 or fields[2][0] != 0x04:
        raise ValueError("unsupported PKCS#8 key")
    tag, private, end = _read_der_tlv(fields[2][1], 0)
    if tag != 0x30 or end != len(fields[2][1]):
        raise ValueError("invalid PKCS#1 private key")
    integers = [int.from_bytes(value, "big") for item_tag, value in _der_children(private)
                if item_tag == 0x02]
    if len(integers) != 9:
        raise ValueError("expected a two-prime RSA private key")
    _, modulus, public_exponent, private_exponent, *_ = integers
    return modulus, public_exponent, private_exponent


def rsa_pkcs1_v1_5_decrypt_vector(pem: str, ciphertext: bytes) -> bytes:
    """Apply the RSA-2048 private primitive and decode type-2 test padding."""
    modulus, _, private_exponent = _pkcs8_rsa_private_numbers(pem)
    width = (modulus.bit_length() + 7) // 8
    if width != 256 or len(ciphertext) != width:
        raise ValueError("vector is not an RSA-2048 ciphertext")
    encoded = pow(int.from_bytes(ciphertext, "big"), private_exponent, modulus).to_bytes(width, "big")
    if not encoded.startswith(b"\x00\x02"):
        raise ValueError("invalid PKCS#1 v1.5 block type")
    separator = encoded.find(b"\x00", 2)
    if separator < 10 or b"\x00" in encoded[2:separator]:
        raise ValueError("invalid PKCS#1 v1.5 padding string")
    return encoded[separator + 1:]


RSA_2048_PRIVATE_KEY = """-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDIzIOXFAmNpWyq
I2QPk9yJl8FjcpaPwbDG31ETwclOiyHkitIpfmVBkBG05tj15zsbeLJXQAMh0e9r
YC1OyM6NFByUkF60rTBmOaSSBlNLbn8mB0I+l9/9EzyI1yE5ne+8fpbM3L1/Oq4f
6JJxK/tJKYF9URZmRAofrLeiCPXqFlkQrdij8tSXICNgzLYyAk8NBxacGRjzFveU
sUOu9U7IdSKkwCl4+WiZgL/79knDB+gYGb/4hAljjUi9lL4VK1n/ZJ+gvWKdD/oY
E8Or9LVr08LqVGXf+hRYkpKp2KJK0mvn7gUQdBtjgtQ8g9W/pApGYT0GK+RFUX28
rwy04adpAgMBAAECggEAFFUBDg8tWHZjpmam/xzNu/Dt2BAGRtAqAjkikImSxK05
5VZZKXJu9lCMOnEVjvC2/3UdOdB1gLstLwYyEEQtBgP/UNu9ezX+LJuxmkehr4Wk
wkkB4CyotYt5GbIO3zKqz79RrbS8S2G5t+loyqTVcPcO8Y2AYyKIk+R9Q578p5Ml
m88s0Qij2GiM3weOeseZlp8jOdLB9SK5aWhGKakzuq7CaBYl6rhPTlb0RH6diPua
GZz3ECPg4lexREGzPITTvGfKgDHSYSYYEDp6CkCEQmL3XYiQzWFuUfkDVIj9bgmd
6P9tZaT/EYJUgHyfWNL7uouhUdyMaL40nJd6IE4EwQKBgQD49a1rqCiTG+pFm4o/
bcBB0jSCQJwlcelj8x90hgKiVjcbOIPtRZ7PlwUmRZ7dFuBVIvWkXZR1Gy7C2vJy
x/iBalLADRgIAXFjTaiZ15cyIvUbk3YwVIaWqffYwkpZSXwe/NRVz7l+6G0rbTSX
KzMv2jA/BJmbTra1zAuzPndh3QKBgQDOei47SakLljMKEtxoK9+9+66N1twDthR6
771XV0Pw9tpNhiNQYbca/ZytLTQCXlashrD3dD6zXhrLyiN4lUJEZbcG7SIXXlcY
yMcLZwPqj2tRD5Rb5I5aNrs8PJFzK1id/AXXLYCQMZRFK9ohNIZH7HKUPxGoRuYv
rr6OtTaw/QKBgHb+FfGK4jnN8d9rRFykvGu5aNeIwhkzpPXc0oADPWcSBizAim3y
BMH70L5GMHRD5t1KZFY3VCnU4DjKJW+vHJvekcaxe3b4GZX5HEjLvrx78ONJTAg1
nk6M1qWH17ltYiH9fg+1xVdfCC7ld2l5gHGyu7SjIjgVG0cxS7ZUeQMRAoGBAJmI
SLBVSZoQCcvH0pSzax/98gIObnNkBT6U3hoADck0BYf34nJ29ozfYI11O2M3ewO2
9AhNLAJ8SziWCmIzup7Zc4t28Q6nW+RWB4v3AfZ8xrPz/cGG5kM2x2s3LoCRDsgL
CtzCPQL7muEEhqKCSAdbTqflbd/POILkUVYUcaKRAoGAZDv3RkKffYNmegZTAhNH
77/AXmNR+CGp3rtg4OzN5QBa2ensMeVY9+ksKTKOdFadfO98dMq8KzVe1AGhoJFL
Tjy7BkhOWBlgURae0UyqLvpuoETgVNJhRMwWKcVQEFWKBOEz9Et8JE2sJb+RPFe4
kO5J9UglnNY0BP72hZ3Pl1o=
-----END PRIVATE KEY-----"""

RSA_2048_CIPHERTEXT = bytes.fromhex(
    "8bfe264e85d3bdeaa6b8851b8e3b956ee3d226fd3f69063a86880173a273d9f2"
    "83b2eebdd1ed35f7e02d91c571981b6737d5320bd8396b0f3ad5b019daec1b0a"
    "ab3cbbc026395f4fd14f13673f2dfc81f9b660ec26ac381e6db3299b4e460b43"
    "fab9955df2b3cfaa20e900e19c856238fd371899c2bf2ce8c868b76754e5db3b"
    "036533fd603746be13c10d4e3e6022ebc905d20c2a7f32b215a4cd53b3f44ca1"
    "c327d2c2b651145821c08396c89071f665349c25e44d2733cd9305985ceef643"
    "0c3cf57af5fa224089221218fa34737c79c446d28a94c41c96e4e92ac53fbcf3"
    "84dea8419ea089f8784445a492c812eb0d409467f75afd7d4d1078886205a066")


def _result(algorithm: str, vector: str, standard: str, source_url: str,
            expected: bytes, computation: Callable[[], bytes]) -> KatResult:
    actual = computation()
    return KatResult(algorithm, vector, standard, source_url, expected.hex(), actual.hex(),
                     actual == expected)


def run_all() -> list[KatResult]:
    """Run seven independent public known-answer computations."""
    fips197 = "https://doi.org/10.6028/NIST.FIPS.197-upd1"
    rfc8439 = "https://www.rfc-editor.org/rfc/rfc8439"
    rsa_guidance = ("https://www.ietf.org/archive/id/"
                    "draft-irtf-cfrg-rsa-guidance-10.html#appendix-B.1.2")
    nist_hash_vectors = ("https://csrc.nist.gov/projects/"
                         "cryptographic-standards-and-guidelines/example-values")
    plaintext = bytes.fromhex("00112233445566778899aabbccddeeff")
    return [
        _result("AES-128", "FIPS 197 Appendix B", "FIPS 197-upd1", fips197,
                bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a"),
                lambda: aes_encrypt_block(bytes.fromhex("000102030405060708090a0b0c0d0e0f"),
                                          plaintext)),
        _result("AES-256", "FIPS 197 Appendix C.3", "FIPS 197-upd1", fips197,
                bytes.fromhex("8ea2b7ca516745bfeafc49904b496089"),
                lambda: aes_encrypt_block(bytes.fromhex(
                    "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"),
                    plaintext)),
        _result("ChaCha20", "RFC 8439 section 2.3.2 block", "RFC 8439", rfc8439,
                bytes.fromhex(
                    "10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e"
                    "d2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"),
                lambda: chacha20_block(bytes(range(32)), 1,
                                       bytes.fromhex("000000090000004a00000000"))),
        _result("Poly1305", "RFC 8439 section 2.5.2", "RFC 8439", rfc8439,
                bytes.fromhex("a8061dc1305136c6c22b8baf0c0127a9"),
                lambda: poly1305_mac(bytes.fromhex(
                    "85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b"),
                    b"Cryptographic Forum Research Group")),
        _result("RSA-2048", "IRTF RSA guidance Appendix B.1.2", "PKCS #1 v1.5 / RSADP",
                rsa_guidance, b"lorem ipsum dolor sit amet",
                lambda: rsa_pkcs1_v1_5_decrypt_vector(RSA_2048_PRIVATE_KEY,
                                                       RSA_2048_CIPHERTEXT)),
        _result("SHA-256", "NIST byte-oriented empty-message vector", "FIPS 180-4",
                nist_hash_vectors,
                bytes.fromhex("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
                lambda: hashlib.sha256(b"").digest()),
        _result("SHA3-256", "NIST 0-bit message example", "FIPS 202", nist_hash_vectors,
                bytes.fromhex("a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a"),
                lambda: hashlib.sha3_256(b"").digest()),
    ]


def compatibility_report() -> dict[str, object]:
    results = run_all()
    return {
        "format": "encabulator-modern-kat-v1",
        "separation": "No key-recovery solver is invoked by this module.",
        "interpretation": "A pass means only that this reference computation matched the public vector.",
        "passed": sum(result.passed for result in results),
        "total": len(results),
        "results": [result.as_dict() for result in results],
    }
