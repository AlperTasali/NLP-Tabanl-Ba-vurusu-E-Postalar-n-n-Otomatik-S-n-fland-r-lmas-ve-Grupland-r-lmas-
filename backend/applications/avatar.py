"""Gönderen e-postası için avatar URL'i (Gravatar; görsel yoksa 404 döner)."""

import hashlib


def sender_avatar_url(email: str, size: int = 72) -> str:
    value = (email or "").strip().lower()
    if not value or "@" not in value:
        return ""
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()
    return f"https://www.gravatar.com/avatar/{digest}?s={size}&d=404&r=g"
