import unittest

from key_recovery.kats import (
    AES_SBOX,
    RSA_2048_CIPHERTEXT,
    RSA_2048_PRIVATE_KEY,
    aes_encrypt_block,
    chacha20_block,
    compatibility_report,
    poly1305_mac,
    rsa_pkcs1_v1_5_decrypt_vector,
    run_all,
)


class ModernKnownAnswerTests(unittest.TestCase):
    def test_aes_sbox_and_fips_blocks(self):
        self.assertEqual(AES_SBOX[0x00], 0x63)
        self.assertEqual(AES_SBOX[0x53], 0xED)
        plaintext = bytes.fromhex("00112233445566778899aabbccddeeff")
        self.assertEqual(
            aes_encrypt_block(bytes.fromhex("000102030405060708090a0b0c0d0e0f"), plaintext).hex(),
            "69c4e0d86a7b0430d8cdb78070b4c55a",
        )
        self.assertEqual(
            aes_encrypt_block(bytes(range(32)), plaintext).hex(),
            "8ea2b7ca516745bfeafc49904b496089",
        )

    def test_rfc_8439_chacha20_block(self):
        expected = (
            "10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e"
            "d2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"
        )
        self.assertEqual(
            chacha20_block(bytes(range(32)), 1,
                           bytes.fromhex("000000090000004a00000000")).hex(),
            expected,
        )

    def test_rfc_8439_poly1305(self):
        key = bytes.fromhex(
            "85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b")
        self.assertEqual(poly1305_mac(key, b"Cryptographic Forum Research Group").hex(),
                         "a8061dc1305136c6c22b8baf0c0127a9")

    def test_rsa_2048_public_vector(self):
        self.assertEqual(
            rsa_pkcs1_v1_5_decrypt_vector(RSA_2048_PRIVATE_KEY, RSA_2048_CIPHERTEXT),
            b"lorem ipsum dolor sit amet",
        )

    def test_all_vectors_pass_and_remain_separate(self):
        results = run_all()
        self.assertEqual(len(results), 7)
        self.assertTrue(all(result.passed for result in results))
        report = compatibility_report()
        self.assertEqual(report["passed"], report["total"])
        self.assertIn("No key-recovery solver", report["separation"])
        self.assertTrue(all("key recovery" in item["scope"] for item in report["results"]))

    def test_rejects_wrong_sizes(self):
        with self.assertRaises(ValueError):
            aes_encrypt_block(b"short", bytes(16))
        with self.assertRaises(ValueError):
            chacha20_block(bytes(31), 0, bytes(12))
        with self.assertRaises(ValueError):
            poly1305_mac(bytes(31), b"")


if __name__ == "__main__":
    unittest.main()
