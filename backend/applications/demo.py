"""Sergi demo hesaplarının yıkıcı işlemlere karşı korunması.

Herkese açık demo hesapları (sergide paylaşılan oturumlar) üzerinden
başvuru silme, toplu işlem, çalışma alanı profili değiştirme ve parola
değiştirme engellenir; stant temizliği (/exhibition) serbest kalır.
Hesaplar DEMO_ACCOUNT_EMAILS ortam değişkeniyle belirlenir.
"""

import os

from rest_framework import status
from rest_framework.response import Response

DEFAULT_DEMO_EMAILS = "demo@basvuru.test,ogrenci@demo.test,atolye@demo.test"


def demo_emails() -> set:
    raw = os.environ.get("DEMO_ACCOUNT_EMAILS", DEFAULT_DEMO_EMAILS)
    return {email.strip() for email in raw.split(",") if email.strip()}


def is_demo_user(user) -> bool:
    return bool(user and getattr(user, "email", "") in demo_emails())


def demo_guard(request):
    """Demo hesabıysa 403 cevabı, değilse None döner."""
    if is_demo_user(getattr(request, "user", None)):
        return Response(
            {
                "detail": (
                    "Demo modunda korumalı: bu işlem sunum hesabında kapalıdır. "
                    "Kendi hesabınızla deneyebilirsiniz."
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return None
