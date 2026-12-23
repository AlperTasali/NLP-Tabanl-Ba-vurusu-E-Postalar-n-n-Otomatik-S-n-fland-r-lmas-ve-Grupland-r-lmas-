"""Şirket aktifliği ve parola değişimini JWT'de denetleyen kimlik doğrulama."""

from django.utils import timezone
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.settings import api_settings


def password_version(user) -> str:
    changed = getattr(user, "password_changed_at", None)
    return changed.isoformat() if changed else ""


class CompanyActiveJWTAuthentication(JWTAuthentication):
    """Pasif şirket kullanıcısını ve parola değişimi öncesi token'ları reddeder."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        company = getattr(user, "company", None)
        if company is None or not getattr(company, "is_active", False):
            raise AuthenticationFailed(
                "Şirket hesabı pasif durumda.", code="company_inactive"
            )
        changed = getattr(user, "password_changed_at", None)
        if changed is not None and validated_token.get("pwd_ts", "") != password_version(user):
            raise AuthenticationFailed(
                "Parola değiştirildi; lütfen tekrar giriş yapın.", code="token_revoked"
            )
        return user
