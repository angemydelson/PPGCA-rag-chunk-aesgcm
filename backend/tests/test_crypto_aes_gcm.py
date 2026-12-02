"""Testes unitários da camada AES-GCM (sem Chroma/LLM)."""

import os
import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

os.environ["RAG_AES_KEY"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="  # 32 bytes em b64


from app.services.crypto_service import AESGCMCipher, generate_aes_key_b64  # noqa: E402


class TestAESGCMCipher(unittest.TestCase):
    def setUp(self):
        self.cipher = AESGCMCipher()

    def test_roundtrip(self):
        text = "Documento institucional sensível — AES-GCM OK."
        blob = self.cipher.encrypt(text, aad="chunk-1")
        self.assertNotEqual(blob, text)
        self.assertEqual(self.cipher.decrypt(blob, aad="chunk-1"), text)

    def test_aad_mismatch_fails(self):
        blob = self.cipher.encrypt("segredo", aad="chunk-a")
        with self.assertRaises(Exception):
            self.cipher.decrypt(blob, aad="chunk-b")

    def test_tamper_fails(self):
        blob = self.cipher.encrypt("segredo", aad="c1")
        raw = bytearray(__import__("base64").b64decode(blob))
        raw[-1] ^= 0x01
        tampered = __import__("base64").b64encode(bytes(raw)).decode("ascii")
        with self.assertRaises(Exception):
            self.cipher.decrypt(tampered, aad="c1")

    def test_generate_key(self):
        k = generate_aes_key_b64()
        self.assertTrue(len(k) > 20)


if __name__ == "__main__":
    unittest.main()
