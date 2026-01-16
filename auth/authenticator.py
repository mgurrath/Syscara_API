"""
Authentication module for decrypting encrypted tokens.

This module provides functionality to decrypt encrypted tokens using
AES-256-GCM encryption with PBKDF2 key derivation.
"""
import base64
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

# Fixed salt value used for key derivation
_SALT = b"\x9f\x1c\xea\x47\xbb\x2a\x13\x5c\xff\x01\x42\x98\xde\x17\x99\x20"


class Authenticator:
    """
    Handles authentication by decrypting encrypted tokens.

    The class uses AES-256-GCM encryption with a master key and
    PBKDF2-HMAC-SHA256 for key derivation.
    """

    def __init__(self, master_key):
        """
        Initialize the Authenticator with a master key.

        Args:
            master_key: The master password used for key derivation
        """
        self.master_key = master_key

    def authenticate(self, token):
        """
        Authenticate by decrypting the given token.

        Args:
            token: The encrypted token to decrypt

        Returns:
            str: The decrypted plaintext

        Exits:
            If decryption fails (invalid token or wrong master password)
        """
        try:
            decoded_token = self.decrypt_token(token)
        except Exception as e:
            print(e)
            print('Invalid token or wrong master password')
            sys.exit(1)

        plaintext = decoded_token.decode("windows-1252")
        return plaintext

    def decrypt_token(self, token):
        """
        Decrypt an encrypted token using AES-256-GCM.

        Args:
            token: Base64-encoded encrypted token (containing nonce + ciphertext)

        Returns:
            bytes: The decrypted plaintext

        Raises:
            Exception: If decryption fails
        """
        data = base64.urlsafe_b64decode(token)
        nonce = data[:12]  # Extract 12-byte nonce
        ct = data[12:]  # Extract ciphertext

        key = self._derive_key()
        aesg = AESGCM(key)
        return aesg.decrypt(nonce, ct, associated_data=None)

    def _derive_key(self):

        """
        Derive a 32-byte AES key from the master password using PBKDF2-HMAC-SHA256.

        Returns:
            bytes: A 32-byte cryptographic key suitable for AES-256-GCM

        Note:
            Uses 200,000 iterations for key derivation to resist brute force attacks
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_SALT,
            iterations=200_000,
        )
        return kdf.derive(self.master_key.encode('windows-1252'))