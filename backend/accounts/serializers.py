from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .authentication import password_version

from .models import Company, Role

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """Herkese açık kayıt: yeni kullanıcı kendi çalışma alanını açar.

    İlk kullanıcı kendi alanının yöneticisidir (admin) ve alan Atölye profiliyle
    başlar; company/role istemciden atanamaz, mevcut şirkete katılım yoktur.
    """

    password = serializers.CharField(write_only=True, min_length=8)
    company_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=255, default=""
    )

    class Meta:
        model = User
        fields = (
            'id', 'email', 'password', 'first_name', 'last_name',
            'company', 'company_name', 'role',
        )
        read_only_fields = ('id', 'company', 'role')

    def validate_company_name(self, value):
        name = (value or '').strip()
        if not name:
            return ""
        if Company.objects.filter(name__iexact=name).exists():
            raise serializers.ValidationError(
                'Bu şirket adıyla zaten bir çalışma alanı var. Yöneticinizden davet isteyin.'
            )
        return name

    @staticmethod
    def _default_company_name(validated_data) -> str:
        """Şirket adı istenmezse kişinin adından/e-postasından benzersiz alan adı üretir."""
        first = (validated_data.get("first_name") or "").strip()
        last = (validated_data.get("last_name") or "").strip()
        full_name = " ".join(part for part in (first, last) if part)
        if not full_name:
            full_name = (validated_data.get("email") or "kişisel").split("@")[0]
        base = f"{full_name[:220]} Çalışma Alanı".strip()
        candidate = base
        counter = 2
        while Company.objects.filter(name__iexact=candidate).exists():
            suffix = f" {counter}"
            candidate = f"{base[: 255 - len(suffix)]}{suffix}"
            counter += 1
        return candidate

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Bu e-posta zaten kayıtlı.')
        return email

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        company_name = (validated_data.pop('company_name', '') or '').strip()
        if not company_name:
            company_name = self._default_company_name(validated_data)
        try:
            with transaction.atomic():
                company = Company.objects.create(
                    name=company_name,
                    workspace_profile=Company.WorkspaceProfile.CUSTOM,
                )

                role, _created = Role.objects.get_or_create(
                    code=Role.ADMIN, defaults={'name': 'Admin'}
                )

                return User.objects.create_user(
                    email=validated_data['email'],
                    password=validated_data['password'],
                    company=company,
                    role=role,
                    first_name=validated_data.get('first_name', ''),
                    last_name=validated_data.get('last_name', ''),
                )
        except IntegrityError:
            raise serializers.ValidationError(
                'Bu e-posta veya şirket adıyla zaten kayıt var.'
            )


class ProfileSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    role_code = serializers.CharField(source='role.code', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'email', 'first_name', 'last_name',
            'company', 'company_name', 'role', 'role_code', 'role_name',
            'date_joined', 'last_login',
        )
        read_only_fields = ('id', 'email', 'company', 'role', 'date_joined', 'last_login')


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class CompanyTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login: access/refresh + şirket/rol claim'leri."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['company_id'] = user.company_id
        token['role'] = user.role.code if hasattr(user, 'role') else None
        token['pwd_ts'] = password_version(user)
        return token

    def validate(self, attrs):
        email = attrs.get('email')
        if isinstance(email, str):
            attrs['email'] = email.strip().lower()
        data = super().validate(attrs)
        company = getattr(self.user, 'company', None)
        if company is None or not company.is_active:
            raise AuthenticationFailed(
                'Şirket hesabı pasif durumda.', code='company_inactive'
            )
        data['user'] = ProfileSerializer(self.user).data
        return data
