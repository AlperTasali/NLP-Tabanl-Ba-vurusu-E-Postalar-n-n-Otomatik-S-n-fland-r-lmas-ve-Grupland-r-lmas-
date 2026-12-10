from rest_framework import serializers

from .models import EmailApplication


class EmailApplicationSerializer(serializers.ModelSerializer):
    """Liste + oluşturma görünümü. Gövde önizlemesi clean_text'ten gelir."""

    preview = serializers.SerializerMethodField()

    class Meta:
        model = EmailApplication
        fields = [
            "id",
            "company",
            "sender_name",
            "sender_email",
            "subject",
            "sent_at",
            "preview",
            "predicted_category",
            "manual_category",
            "confidence_score",
            "status",
            "message_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "predicted_category",
            "confidence_score",
            "message_id",
            "created_at",
            "updated_at",
        ]

    def get_preview(self, obj):
        return (obj.clean_text or obj.body_text or "")[:200]


class EmailApplicationDetailSerializer(serializers.ModelSerializer):
    """Detay görünümü. body_html yalnızca burada döner; arayüz ham HTML render etmez."""

    class Meta:
        model = EmailApplication
        fields = [
            "id",
            "company",
            "sender_name",
            "sender_email",
            "subject",
            "sent_at",
            "body_text",
            "body_html",
            "clean_text",
            "predicted_category",
            "manual_category",
            "confidence_score",
            "status",
            "mailbox",
            "message_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
