"""
Guvenlik ve Encoding Modulu

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Application Protocol Module (Security)

Ders notlari:
- En az bir simetrik sifreleme (AES)
- Ekstra kredi: XOR ve Base64

Pipeline: plaintext -> encrypt -> (XOR) -> (Base64) -> transport
"""

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
import os
import base64

class SimpleAES:
    """AES-GCM sifreleme. Pre-shared key kullaniyoruz."""
    def __init__(self, key=None):
        if key:
            if len(key) != 32:
                raise ValueError("Key 32 byte olmali!")
            self.key = key
        else:
            self.key = b"0123456789abcdef0123456789abcdef"
        self.aesgcm = AESGCM(self.key)
    
    def encrypt(self, plaintext: bytes) -> bytes:
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, plaintext, None)
        return nonce + ciphertext
    
    def decrypt(self, data: bytes) -> bytes:
        if len(data) < 12:
            raise ValueError("Veri cok kisa")
        nonce = data[:12]
        ciphertext = data[12:]
        try:
            return self.aesgcm.decrypt(nonce, ciphertext, None)
        except InvalidTag:
            raise ValueError("Sifre cozulemedi")

def xor_encode(data: bytes, key: int = 0x42) -> bytes:
    """Basit XOR encoding."""
    return bytes([b ^ key for b in data])

def xor_decode(data: bytes, key: int = 0x42) -> bytes:
    """XOR decode (ayni fonksiyon)."""
    return xor_encode(data, key)

def base64_encode(data: bytes) -> bytes:
    """Base64 encode."""
    return base64.b64encode(data)

def base64_decode(data: bytes) -> bytes:
    """Base64 decode."""
    return base64.b64decode(data)

class SecurityPipeline:
    """Tum encoding adimlarini birlestir: AES -> XOR -> Base64"""
    def __init__(self, use_aes=True, use_xor=False, use_base64=False, aes_key=None, xor_key=0x42):
        self.use_aes = use_aes
        self.use_xor = use_xor
        self.use_base64 = use_base64
        self.xor_key = xor_key
        self.aes = SimpleAES(aes_key) if use_aes else None
    
    def encode(self, plaintext: bytes) -> bytes:
        data = plaintext
        if self.use_aes:
            data = self.aes.encrypt(data)
        if self.use_xor:
            data = xor_encode(data, self.xor_key)
        if self.use_base64:
            data = base64_encode(data)
        return data
    
    def decode(self, data: bytes) -> bytes:
        if self.use_base64:
            data = base64_decode(data)
        if self.use_xor:
            data = xor_decode(data, self.xor_key)
        if self.use_aes:
            data = self.aes.decrypt(data)
        return data
