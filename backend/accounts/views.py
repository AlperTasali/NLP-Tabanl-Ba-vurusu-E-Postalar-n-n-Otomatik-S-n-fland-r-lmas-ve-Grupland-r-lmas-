from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .authentication import password_version

from .serializers import (
    ChangePasswordSerializer,
    CompanyTokenObtainPairSerializer,
    ProfileSerializer,
    RegisterSerializer,
)


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Yeni kullanıcı kaydı oluşturur ve JWT token döndürür.
    """

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        refresh = RefreshToken.for_user(user)

        refresh["email"] = user.email
        refresh["company_id"] = user.company_id
        refresh["role"] = user.role.code
        refresh["pwd_ts"] = password_version(user)

        data = {
            "user": ProfileSerializer(user).data,
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }

        headers = self.get_success_headers(serializer.data)

        return Response(
            data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/
    E-posta ve şifre ile JWT giriş işlemi.
    """

    serializer_class = CompanyTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"


class ActiveTokenRefreshView(TokenRefreshView):
    """Refresh: pasif şirket ve parola değişimi öncesi token'ları reddeder.

    Eski refresh token rotasyonda blacklist'e yazılır (BLACKLIST_AFTER_ROTATION).
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_refresh"

    def post(self, request, *args, **kwargs):
        raw = request.data.get("refresh")
        if raw:
            try:
                token = RefreshToken(raw)
            except TokenError:
                token = None
            if token is not None:
                from django.contrib.auth import get_user_model

                User = get_user_model()
                user = User.objects.select_related("company").filter(
                    id=token.get("user_id")
                ).first()
                if user is None or not user.is_active:
                    raise AuthenticationFailed(
                        "Kullanıcı hesabı pasif durumda.", code="user_inactive"
                    )
                if not getattr(user.company, "is_active", False):
                    raise AuthenticationFailed(
                        "Şirket hesabı pasif durumda.", code="company_inactive"
                    )
                changed = getattr(user, "password_changed_at", None)
                if changed is not None and token.get("pwd_ts", "") != password_version(user):
                    raise AuthenticationFailed(
                        "Parola değiştirildi; lütfen tekrar giriş yapın.",
                        code="token_revoked",
                    )
        return super().post(request, *args, **kwargs)


class ProfileView(generics.RetrieveUpdateAPIView):
    """
    GET /api/auth/me/
    PATCH /api/auth/me/
    Kullanıcı profilini görüntüler veya günceller.
    """

    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    http_method_names = [
        "get",
        "patch",
        "put",
        "head",
        "options",
    ]

    def get_object(self):
        return self.request.user


class ChangePasswordView(generics.GenericAPIView):
    """
    POST /api/auth/change-password/
    Mevcut parola doğrulanarak parola değiştirir.
    """

    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_password"

    def post(self, request):
        from applications.demo import demo_guard

        denied = demo_guard(request)
        if denied:
            return denied
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if not user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"current_password": ["Mevcut parola yanlış."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password"])
        user.password_changed_at = timezone.now()
        user.save(update_fields=["password", "password_changed_at"])
        try:
            from rest_framework_simplejwt.token_blacklist.models import (
                BlacklistedToken,
                OutstandingToken,
            )

            for outstanding in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(blacklisted_token=outstanding)
        except Exception:
            pass
        return Response({"detail": "Parola güncellendi. Lütfen yeniden giriş yapın."})
