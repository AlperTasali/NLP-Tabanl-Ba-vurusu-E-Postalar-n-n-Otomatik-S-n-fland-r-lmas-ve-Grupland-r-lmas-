from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import EmailApplication

from . import crypto
from .imap_service import (
    ImapAuthenticationError,
    ImapConfig,
    ImapConnectionError,
    ImapServiceError,
    connect,
    fetch_new_emails,
)
from .models import ImapCompanyConfig
from .security import InvalidImapHost, validate_imap_host
from .serializers import (
    EmailApplicationDetailSerializer,
    EmailApplicationListSerializer,
    ImapSettingsSerializer,
    ImapTestConnectionSerializer,
)


class EmailApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    """Giriş yapan kullanıcının şirketine ait e-postaları listeler/gösterir.

    Uyumluluk ucu: kanonik liste/detay applications altındadır.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Güvenlik: yalnızca isteği atan kullanıcının şirketi. İstemciden gelen
        # hiçbir parametre şirket filtresini değiştiremez.
        qs = EmailApplication.objects.filter(company=self.request.user.company)

        if self.action == "list":
            qs = qs.defer("body_html", "body_text")  # liste ekranı hafif kalsın
            status_value = self.request.query_params.get("status")
            search = self.request.query_params.get("search")
            if status_value:
                qs = qs.filter(status=status_value)
            if search:
                qs = qs.filter(subject__icontains=search)
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return EmailApplicationListSerializer
        return EmailApplicationDetailSerializer


def _get_config_or_none(request):
    company = getattr(request.user, "company", None)
    if company is None:
        return None
    return ImapCompanyConfig.objects.filter(company=company).first()


def _require_admin(request):
    role_code = getattr(request.user.role, "code", None) if request.user.role else None
    if role_code != "admin":
        return Response(
            {"detail": "IMAP ayarları yalnızca şirket yöneticisine açıktır."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


def _build_imap_config(company_config, overrides=None):
    overrides = overrides or {}
    saved_host = company_config.host if company_config else ""
    saved_username = company_config.username if company_config else ""
    host = (overrides.get("host") or saved_host or "").strip()
    username = (overrides.get("username") or saved_username or "").strip()
    port = overrides.get("port") or (company_config.port if company_config else 993)
    stored_password = crypto.decrypt(
        company_config.password_encrypted if company_config else ""
    )
    # Kayıtlı şifre yalnızca aynı sunucu + kullanıcı + port için yeniden kullanılır.
    # Hedef değişince eski kimlik bilgisi yeni sunucuya gönderilmez.
    same_target = bool(
        company_config
        and saved_host.strip().lower() == host.lower()
        and saved_username.strip().lower() == username.lower()
        and int(company_config.port or 993) == int(port or 993)
    )
    password = overrides.get("password") or (stored_password if same_target else "")
    return ImapConfig(
        host=host,
        username=username,
        password=password,
        port=port,
        mailbox=overrides.get("folder")
        or (company_config.folder if company_config else "INBOX"),
        use_ssl=overrides.get("use_ssl")
        if "use_ssl" in overrides and overrides["use_ssl"] is not None
        else (company_config.use_ssl if company_config else True),
    )


def _validated_host_response(host):
    try:
        return validate_imap_host(host), None
    except InvalidImapHost as exc:
        return None, Response(
            {"host": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST
        )


class ImapSettingsView(APIView):
    """GET: kayıtlı ayarlar (şifresiz). PUT: kaydet; boş password mevcut şifreyi korur."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        config = _get_config_or_none(request)
        if config is None:
            return Response(
                {
                    "host": "",
                    "port": 993,
                    "username": "",
                    "password_set": False,
                    "folder": "INBOX",
                    "use_ssl": True,
                    "last_sync_at": None,
                    "updated_at": None,
                }
            )
        return Response(ImapSettingsSerializer(config).data)

    def put(self, request):
        from applications.demo import demo_guard

        denied = _require_admin(request)
        if denied:
            return denied
        denied = demo_guard(request)
        if denied:
            return denied
        company = getattr(request.user, "company", None)
        if company is None:
            return Response(
                {"detail": "Kullanıcıya şirket atanmamış."},
                status=status.HTTP_403_FORBIDDEN,
            )
        config, _created = ImapCompanyConfig.objects.get_or_create(company=company)
        serializer = ImapSettingsSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        incoming = dict(serializer.validated_data)
        password = incoming.pop("password", "")
        new_host = incoming.get("host")
        new_username = incoming.get("username")
        if new_host is not None:
            validated, error = _validated_host_response(new_host)
            if error:
                return error
            incoming["host"] = validated
        host_changed = (
            new_host is not None
            and (new_host or "").strip().lower()
            != (config.host or "").strip().lower()
        )
        username_changed = (
            new_username is not None
            and (new_username or "").strip().lower()
            != (config.username or "").strip().lower()
        )
        if (
            (host_changed or username_changed)
            and not password
            and config.password_encrypted
        ):
            return Response(
                {
                    "password": [
                        "Sunucu veya kullanıcı adı değişti; güvenlik için yeni şifreyi girin."
                    ]
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance = serializer.save(**incoming)
        if password:
            instance.password_encrypted = crypto.encrypt(password)
            instance.save(update_fields=["password_encrypted", "updated_at"])

        return Response(ImapSettingsSerializer(instance).data)


class ImapTestConnectionView(APIView):
    """POST: IMAP bağlantısını dene (kaydedilmiş ayarlar + payload birleşimi)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from applications.demo import demo_guard

        denied = _require_admin(request)
        if denied:
            return denied
        denied = demo_guard(request)
        if denied:
            return denied
        serializer = ImapTestConnectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        overrides = {
            k: v for k, v in serializer.validated_data.items() if v not in (None, "")
        }

        config_model = _get_config_or_none(request)
        imap_config = _build_imap_config(config_model, overrides)

        if not imap_config.host or not imap_config.username:
            return Response(
                {"detail": "Host ve kullanıcı adı zorunludur."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not imap_config.password:
            return Response(
                {"password": ["IMAP şifresi zorunludur."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        validated_host, error = _validated_host_response(imap_config.host)
        if error:
            return error
        imap_config.host = validated_host

        conn = None
        try:
            conn = connect(imap_config, retries=1)
            return Response(
                {
                    "success": True,
                    "message": f"{imap_config.host}:{imap_config.port} bağlantısı başarılı.",
                }
            )
        except ImapAuthenticationError:
            hint = ""
            if (imap_config.host or "").lower().endswith("gmail.com"):
                hint = (
                    " Gmail, normal hesap şifresini kabul etmez: Google hesabınızda "
                    "2 adımlı doğrulamayı açıp 'uygulama şifresi' (16 haneli) "
                    "oluşturun ve buraya o şifreyi girin."
                )
            return Response(
                {"detail": f"Kimlik doğrulama başarısız. Kullanıcı adı/şifreyi kontrol edin.{hint}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ImapConnectionError as exc:
            return Response(
                {"detail": f"Bağlantı kurulamadı: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ImapServiceError as exc:
            return Response(
                {"detail": f"IMAP hatası: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        finally:
            if conn is not None:
                try:
                    conn.logout()
                except Exception:
                    pass


class ImapSyncView(APIView):
    """POST: kayıtlı ayarlarla senkron çalıştırır (fetch -> sınıflandırma -> kayıt)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from applications.demo import demo_guard

        denied = _require_admin(request)
        if denied:
            return denied
        denied = demo_guard(request)
        if denied:
            return denied
        config_model = _get_config_or_none(request)
        if config_model is None or not config_model.host:
            return Response(
                {"detail": "Önce IMAP ayarlarını kaydedin."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        imap_config = _build_imap_config(config_model)
        if not imap_config.password:
            return Response(
                {"password": ["Kayıtlı IMAP şifresi yok; ayarları yeniden kaydedin."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        validated_host, error = _validated_host_response(imap_config.host)
        if error:
            return error
        imap_config.host = validated_host
        try:
            summary = fetch_new_emails(request.user.company, imap_config)
        except ImapAuthenticationError:
            return Response(
                {"detail": "Kimlik doğrulama başarısız. IMAP şifrenizi kontrol edin."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ImapConnectionError as exc:
            return Response(
                {"detail": f"Bağlantı kurulamadı: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except ImapServiceError as exc:
            return Response(
                {"detail": f"IMAP hatası: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        config_model.last_sync_at = timezone.now()
        config_model.save(update_fields=["last_sync_at", "updated_at"])

        return Response({"success": True, **summary, "last_sync_at": config_model.last_sync_at})
