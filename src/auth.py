import base64
import datetime
import urllib.parse
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.backends import default_backend


class Signer:
    def __init__(self, private_key_file: str, key_password: bytes = None):
        self._private_key: rsa.RSAPrivateKey = self._load_private_key_from_file(
            private_key_file, key_password
        )

    def _load_private_key_from_file(self, file_path: str, password: bytes = None):
        with open(file_path, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(),
                password=password,
                backend=default_backend(),
            )
        return private_key

    def sign(self, text: str) -> str:
        message = text.encode("utf-8")
        try:
            signature = self._private_key.sign(
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.DIGEST_LENGTH,
                ),
                hashes.SHA256(),
            )
            return base64.b64encode(signature).decode("utf-8")
        except InvalidSignature as e:
            raise ValueError("RSA sign PSS failed") from e


class Auth:
    def __init__(self, access_key: str, private_key_path: str):
        self.API_PRIVATE_KEY_PATH = private_key_path
        self.API_ACCESS_KEY = access_key
        self.signer = Signer(self.API_PRIVATE_KEY_PATH)

    def request_headers(self, method: str, url: str) -> dict:
        current_time = datetime.datetime.now()
        timestamp = current_time.timestamp()
        current_time_milliseconds = int(timestamp * 1000)
        timestamp_str = str(current_time_milliseconds)
        
        # Parse the path from the URL to ensure we only sign the path
        path = urllib.parse.urlparse(url).path
        if not path:
             # If url is just a path (e.g. /trade-api/ws/v2), use it directly
             path = url
        
        sig = self.signer.sign(timestamp_str + method + path)
        headers = {
            "KALSHI-ACCESS-KEY": self.API_ACCESS_KEY,
            "KALSHI-ACCESS-SIGNATURE": sig,
            "KALSHI-ACCESS-TIMESTAMP": timestamp_str,
        }
        return headers
