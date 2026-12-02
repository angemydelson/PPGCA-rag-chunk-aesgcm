"""
Camada AES-256-GCM para proteção em repouso de chunks do RAG.

Fluxo esperado no pipeline:
  1) gerar embedding sobre o texto em claro
  2) cifrar o texto com AES-GCM
  3) persistir ciphertext (+ embedding em claro) no Chroma
  4) na recuperação: decifrar antes de montar o prompt
"""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
from typing import Optional, Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# nonce 96 bits (recomendado para GCM) + ciphertext||tag
_NONCE_SIZE = 12


def _load_key_from_env() -> bytes:
    """
    Carrega chave de 32 bytes a partir de RAG_AES_KEY.

    Formatos aceitos:
      - base64 (44 chars tipicamente para 32 bytes)
      - hex (64 chars)
      - string qualquer: derivada via SHA-256 (apenas para DEV; avisar em logs)
    """
    raw = os.getenv("RAG_AES_KEY", "").strip()
    if not raw:
        # Chave de desenvolvimento determinística (NÃO usar em produção)
        raw = os.getenv("JWT_SECRET", "dev-rag-aes-key-change-me")
        return hashlib.sha256(f"iagent-aes-gcm::{raw}".encode("utf-8")).digest()

    # tenta base64
    try:
        key = base64.b64decode(raw, validate=True)
        if len(key) == 32:
            return key
    except Exception:
        pass

    # tenta hex
    try:
        key = bytes.fromhex(raw)
        if len(key) == 32:
            return key
    except Exception:
        pass

    # fallback DEV: deriva 32 bytes
    return hashlib.sha256(raw.encode("utf-8")).digest()


def generate_aes_key_b64() -> str:
    """Gera uma chave AES-256 aleatória em base64 (para .env)."""
    return base64.b64encode(secrets.token_bytes(32)).decode("ascii")


class AESGCMCipher:
    """Cifrador AES-256-GCM com suporte a Associated Data (AAD)."""

    def __init__(self, key: Optional[bytes] = None):
        self._key = key or _load_key_from_env()
        if len(self._key) != 32:
            raise ValueError("Chave AES-GCM deve ter 32 bytes (AES-256)")
        self._aesgcm = AESGCM(self._key)

    def encrypt(self, plaintext: str, aad: Optional[str] = None) -> str:
        """
        Cifra texto UTF-8 e retorna blob base64: nonce || ciphertext || tag.

        aad: dados associados autenticados (ex.: chunk_id) — não cifrados,
             mas qualquer adulteração invalida a decifragem.
        """
        if plaintext is None:
            plaintext = ""
        nonce = secrets.token_bytes(_NONCE_SIZE)
        associated = (aad or "").encode("utf-8")
        ct = self._aesgcm.encrypt(nonce, plaintext.encode("utf-8"), associated)
        return base64.b64encode(nonce + ct).decode("ascii")

    def decrypt(self, blob_b64: str, aad: Optional[str] = None) -> str:
        """Decifra blob base64 produzido por encrypt(). Levanta InvalidTag se adulterado."""
        data = base64.b64decode(blob_b64)
        if len(data) <= _NONCE_SIZE:
            raise ValueError("Blob cifrado inválido (muito curto)")
        nonce, ct = data[:_NONCE_SIZE], data[_NONCE_SIZE:]
        associated = (aad or "").encode("utf-8")
        pt = self._aesgcm.decrypt(nonce, ct, associated)
        return pt.decode("utf-8")

    def encrypt_timed(self, plaintext: str, aad: Optional[str] = None) -> Tuple[str, float]:
        """Retorna (ciphertext_b64, segundos)."""
        import time

        t0 = time.perf_counter()
        out = self.encrypt(plaintext, aad=aad)
        return out, time.perf_counter() - t0

    def decrypt_timed(self, blob_b64: str, aad: Optional[str] = None) -> Tuple[str, float]:
        """Retorna (plaintext, segundos)."""
        import time

        t0 = time.perf_counter()
        out = self.decrypt(blob_b64, aad=aad)
        return out, time.perf_counter() - t0


_cipher_singleton: Optional[AESGCMCipher] = None


def get_cipher() -> AESGCMCipher:
    """Singleton do cifrador (mesma chave no processo)."""
    global _cipher_singleton
    if _cipher_singleton is None:
        _cipher_singleton = AESGCMCipher()
    return _cipher_singleton
