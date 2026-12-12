import pathlib
from math import factorial, isqrt
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from key_recovery import ciphers as c


class HillTests(unittest.TestCase):
    def test_round_trip_and_known_vector(self):
        key = (3, 3, 2, 5)
        self.assertEqual(c.hill_encrypt("HELP", key), "HIAT")
        self.assertEqual(c.hill_decrypt("HIAT", key), "HELP")
        self.assertEqual(c.hill_decrypt(c.hill_encrypt("ODD", key), key), "ODDX")

    def test_enumerator_only_emits_valid_keys(self):
        keys = list(c.iter_hill_keys(range(3)))
        self.assertTrue(keys)
        self.assertTrue(all(c.hill_key_valid(key) for key in keys))
        self.assertEqual(len(keys), len(set(keys)))
        with self.assertRaises(ValueError):
            c.hill_encrypt("TEST", (2, 0, 0, 2))


class ClassicalCipherTests(unittest.TestCase):
    def test_vigenere_known_vector_and_enumeration(self):
        self.assertEqual(c.vigenere_encrypt("ATTACKATDAWN", "LEMON"), "LXFOPVEFRNHR")
        self.assertEqual(c.vigenere_decrypt("LXFOPVEFRNHR", "LEMON"), "ATTACKATDAWN")
        self.assertEqual(len(list(c.iter_vigenere_keys(2, 3))), 9)

    def test_substitution_round_trip_and_enumeration(self):
        alphabet, key = "ABCDEF", "FABCDE"
        ciphertext = c.substitution_encrypt("A BAD FACE", key, alphabet)
        self.assertEqual(c.substitution_decrypt(ciphertext, key, alphabet), "ABADFACE")
        self.assertEqual(len(list(c.iter_substitution_keys("ABCD"))), 24)


class SDESTests(unittest.TestCase):
    def test_textbook_vector_and_all_blocks_round_trip(self):
        # Common S-DES teaching vector: key 1010000010, plaintext 11010111.
        key, plain = 0b1010000010, 0b11010111
        self.assertEqual(c.sdes_encrypt_block(plain, key), 0b10101000)
        for value in range(256):
            self.assertEqual(c.sdes_decrypt_block(c.sdes_encrypt_block(value, key), key), value)

    def test_bytes_and_keyspace(self):
        data, key = bytes(range(32)), 37
        self.assertEqual(c.sdes_decrypt(c.sdes_encrypt(data, key), key), data)
        self.assertEqual(list(c.iter_sdes_keys(3)), list(range(8)))


class RSATests(unittest.TestCase):
    def test_round_trip_and_factor_iterator(self):
        key = c.toy_rsa_key(61, 53, 17)
        self.assertEqual(key["d"], 2753)
        ciphertext = c.toy_rsa_encrypt(65, key["n"], key["e"])
        self.assertEqual(ciphertext, 2790)
        self.assertEqual(c.toy_rsa_decrypt(ciphertext, key["n"], key["d"]), 65)
        self.assertEqual(list(c.iter_toy_rsa_factors(key["n"])), [(53, 61)])

    def test_rejects_nonprime_or_equal_factors(self):
        for args in ((4, 5), (11, 11)):
            with self.assertRaises(ValueError):
                c.toy_rsa_key(*args)


class SPNTests(unittest.TestCase):
    def test_round_trip_for_multiple_key_widths(self):
        for bits, key in ((8, 0xA5), (10, 0x2A5), (12, 0xAA5)):
            for value in range(256):
                encrypted = c.spn_encrypt_block(value, key, key_bits=bits)
                self.assertEqual(c.spn_decrypt_block(encrypted, key, key_bits=bits), value)

    def test_keyspace(self):
        self.assertEqual(len(list(c.iter_spn_keys(8))), 256)


class ChallengeTests(unittest.TestCase):
    FAMILIES = ("hill", "vigenere", "substitution", "sdes", "toy_rsa", "toy_spn")

    def test_generation_is_deterministic_and_secret_is_withheld(self):
        for family in self.FAMILIES:
            for control in ("structured", "random"):
                with self.subTest(family=family, control=control):
                    first = c.generate_challenge(family, 1234, "easy", control)
                    second = c.generate_challenge(family, 1234, "easy", control)
                    self.assertEqual(first, second)
                    public, secret = first
                    self.assertNotEqual(public, secret)
                    self.assertNotIn("key", public)
                    self.assertTrue(c.public_key_matches(public, secret))

    def test_sdes_and_spn_transcripts_have_one_bounded_key(self):
        for family in ("sdes", "toy_spn"):
            challenge, secret = c.generate_challenge(family, "unique", "medium")
            if family == "sdes":
                matches = [key for key in c.iter_sdes_keys(challenge["key_bits"])
                           if c.public_key_matches(challenge, {"key": key})]
            else:
                matches = [key for key in c.iter_spn_keys(challenge["key_bits"])
                           if c.public_key_matches(challenge, {"key": key})]
            self.assertEqual(matches, [secret["key"]])

    def test_difficulty_changes_bounded_keyspace(self):
        easy, _ = c.generate_challenge("vigenere", 7, "easy")
        hard, _ = c.generate_challenge("vigenere", 7, "hard")
        self.assertEqual((easy["key_length"], hard["key_length"]), (2, 4))

    def test_declared_keyspaces_are_exact_and_aliases_are_canonical(self):
        cases = {family: c.generate_challenge(family, "spaces", "easy")[0]
                 for family in self.FAMILIES}
        self.assertEqual(cases["hill"]["keyspace_size"],
                         len(list(c.iter_hill_keys(cases["hill"]["coefficient_values"]))))
        self.assertEqual(cases["vigenere"]["keyspace_size"], 26 ** 2)
        self.assertEqual(cases["substitution"]["keyspace_size"],
                         factorial(len(cases["substitution"]["alphabet"])))
        self.assertEqual(cases["sdes"]["keyspace_size"], 1 << cases["sdes"]["key_bits"])
        self.assertEqual(cases["toy_spn"]["keyspace_size"],
                         1 << cases["toy_spn"]["key_bits"])
        rsa = cases["toy_rsa"]
        primes = [value for value in range(rsa["factor_min"], rsa["factor_bound"] + 1)
                  if c.is_prime(value)]
        self.assertEqual(rsa["keyspace_size"], len(primes) * (len(primes) - 1) // 2)
        self.assertEqual(c.generate_challenge("rsa", "alias")[0]["family"], "toy_rsa")
        self.assertEqual(c.generate_challenge("spn", "alias")[0]["family"], "toy_spn")

    def test_hill_uses_direct_modular_inverse_and_rsa_charges_declared_spaces(self):
        hill, _ = c.generate_challenge("hill", "direct", "hard")
        hill_result = c.recover_conventional(hill)
        self.assertEqual(hill_result["status"], "recovered")
        self.assertEqual(hill_result["metrics"]["candidate_trials"], 0)
        rsa, _ = c.generate_challenge("toy_rsa", "fair", "medium")
        exhaustive = c.recover_exhaustive(rsa)
        conventional = c.recover_conventional(rsa)
        self.assertEqual(exhaustive["metrics"]["candidate_trials"], rsa["keyspace_size"])
        self.assertEqual(conventional["metrics"]["candidate_trials"],
                         min(isqrt(rsa["n"]), rsa["factor_bound"]) - 1)

    def test_certificate_replay_binds_problem_candidate_and_uniqueness(self):
        challenge, secret = c.generate_challenge("vigenere", "certificate", "easy")
        result = c.recover_conventional(challenge)
        self.assertEqual(result["candidate"], secret)
        self.assertTrue(c.verify_certificate(challenge, secret, result["certificate"]))
        changed = dict(result["certificate"])
        changed["equivalent_candidates"] = 2
        self.assertFalse(c.verify_certificate(challenge, secret, changed))
        changed = dict(result["certificate"])
        changed["candidate_sha256"] = "0" * 64
        self.assertFalse(c.verify_certificate(challenge, secret, changed))

    def test_conventional_hill_certificate_replay_stays_sub_keyspace(self):
        class Meter:
            def __init__(self):
                self.total = 0
                self.categories = {}

            def tick(self, count=1, category="math"):
                self.total += count
                self.categories[category] = self.categories.get(category, 0) + count

        challenge, secret = c.generate_challenge("hill", "certificate-cost", "hard")
        result = c.recover_conventional(challenge)
        meter = Meter()
        self.assertTrue(c.verify_certificate(challenge, secret, result["certificate"], meter))
        self.assertEqual(meter.categories.get("candidate", 0), 0)
        self.assertLess(meter.total, challenge["keyspace_size"])

    def test_both_solver_classes_recover_every_easy_family(self):
        for family in self.FAMILIES:
            challenge, secret = c.generate_challenge(family, "recover", "easy", "random")
            with self.subTest(family=family, method="conventional"):
                result = c.recover_conventional(challenge)
                self.assertEqual(result["status"], "recovered")
                self.assertEqual(result["candidate"], secret)
                self.assertTrue(c.verify_key(challenge, result["candidate"]))
            with self.subTest(family=family, method="exhaustive"):
                result = c.recover_exhaustive(challenge)
                self.assertEqual(result["status"], "recovered")
                self.assertEqual(result["candidate"], secret)
                self.assertGreater(result["metrics"]["candidate_trials"], 0)


if __name__ == "__main__":
    unittest.main()
