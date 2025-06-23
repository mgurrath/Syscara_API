import base64
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

_SALT = b"\x9f\x1c\xea\x47\xbb\x2a\x13\x5c\xff\x01\x42\x98\xde\x17\x99\x20"

class Authenticator:
    def __init__(self, master_key):
        self.master_key = master_key

    def authenticate(self, token):
        try:
            decoded_token =  self.decrypt_token(token)
        except Exception as e:
            print(e)
            print('Invalid token or wrong master password')
            sys.exit(1)

        plaintext = decoded_token.decode("windows-1252")
        return plaintext

    def decrypt_token(self, token):
        """
        Reverse of encrypt(): return the original payload or raise if invalid.
        """
        data = base64.urlsafe_b64decode(token)
        nonce = data[:12]
        ct = data[12:]

        key = self._derive_key()
        aesg = AESGCM(key)
        return aesg.decrypt(nonce, ct, associated_data=None)

    def _derive_key(self):
        """
        From master_password + SALT derive a 32-byte AES key via PBKDF2-HMAC-SHA256.
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_SALT,
            iterations=200_000,
        )
        return kdf.derive(self.master_key.encode('windows-1252'))