from rest_framework import serializers

from applications.models import EmailApplication

from .models import ImapCompanyConfig
from .security import InvalidMailboxName, validate_mailbox_name


class EmailApplicationListSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()

    class Meta:
        model = EmailApplication
        fields = [
            "id", "sender_name", "sender_email", "subject",
            "sent_at", "status", "predicted_category",
            "manual_category", "confidence_score", "preview",
        ]
        read_only_fields = fields

    def get_preview(self, obj):
        return (obj.clean_text or obj.body_text or "")[:200]


class EmailApplicationDetailSerializer(serializers.ModelSerializer):
    # company bilerek dışarı verilmiyor; istemci şirket kimliği gönderemez/değiştiremez

    class Meta:
        model = EmailApplication
        fields = [
            "id", "message_id", "sender_name", "sender_email", "subject",
            "sent_at", "status", "predicted_category", "manual_category",
            "confidence_score", "prediction_reason", "extracted_data",
            "clean_text", "body_text", "body_html",
            "attachment_text",
            "created_at",
        ]
        read_only_fields = fields


class ImapSettingsSerializer(serializers.ModelSerializer):
    """IMAP ayarları: şifre yazılır, asla okunmaz (yalnızca password_set)."""

    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password_set = serializers.SerializerMethodField()

    class Meta:
        model = ImapCompanyConfig
        fields = [
            "host",
            "port",
            "username",
            "password",
            "password_set",
            "folder",
            "use_ssl",
            "last_sync_at",
            "updated_at",
        ]
        read_only_fields = ["last_sync_at", "updated_at"]

    def get_password_set(self, obj):
        return bool(getattr(obj, "password_encrypted", ""))

    def validate_folder(self, value):
        try:
            return validate_mailbox_name(value)
        except InvalidMailboxName as exc:
            raise serializers.ValidationError(str(exc)) from exc


class ImapTestConnectionSerializer(serializers.Serializer):
    host = serializers.CharField(max_length=255, required=False, allow_blank=True)
    port = serializers.IntegerField(required=False, min_value=1, max_value=65535)
    username = serializers.CharField(max_length=255, required=False, allow_blank=True)
    password = serializers.CharField(required=False, allow_blank=True)
    folder = serializers.CharField(max_length=255, required=False, allow_blank=True)
    use_ssl = serializers.BooleanField(required=False)

    def validate_folder(self, value):
        try:
            return validate_mailbox_name(value)
        except InvalidMailboxName as exc:
            raise serializers.ValidationError(str(exc)) from exc
