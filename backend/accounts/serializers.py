from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Company, Role

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    company = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(), required=False, allow_null=True
    )
    # Yeni şirketle kayıt: company yerine şirket adı verilebilir.
    company_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=255
    )
    role = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = User
        fields = (
            'id', 'email', 'password', 'first_name', 'last_name',
            'company', 'company_name', 'role',
        )
        read_only_fields = ('id',)

    def validate(self, attrs):
        company = attrs.get('company')
        company_name = (attrs.get('company_name') or '').strip()
        if company is None and not company_name:
            raise serializers.ValidationError(
                'company (id) veya company_name (yeni şirket adı) alanlarından biri zorunludur.'
            )
        return attrs

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Bu e-posta zaten kayıtlı.')
        return email

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        company = validated_data.get('company')
        company_name = (validated_data.pop('company_name', '') or '').strip()
        if company is None and company_name:
            company, _created = Company.objects.get_or_create(name=company_name)

        role = validated_data.get('role')
        if role is None:
            role, _created = Role.objects.get_or_create(
                code=Role.USER, defaults={'name': 'User'}
            )

        return User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            company=company,
            role=role,
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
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
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = ProfileSerializer(self.user).data
        return data
