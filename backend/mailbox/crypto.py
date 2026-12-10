"""IMAP şifrelerini şifreli saklamak için Fernet yardımcıları.

Anahtar, Django SECRET_KEY'inden türetilir. SECRET_KEY döndürülürse
kayıtlı IMAP şifreleri çözülemez; bu yüzden üretimde anahtar
rotasyonu ayrıca planlanmalıdır.
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt(plain: str) -> str:
    if not plain:
        return ""
    return _fernet().encrypt(plain.encode()).decode()


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return ""
