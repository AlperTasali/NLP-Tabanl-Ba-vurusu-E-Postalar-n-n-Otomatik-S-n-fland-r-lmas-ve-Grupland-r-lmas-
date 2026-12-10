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
            "body_text",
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


class EmailApplicationUpdateSerializer(serializers.ModelSerializer):
    """PATCH: yalnızca süreç durumu ve manuel kategori değiştirilebilir.

    ``manual_category="unclassified"`` zorla sınıflandırılmamış anlamına gelir.
    """

    manual_category = serializers.ChoiceField(
        choices=[*(c for c, _ in EmailApplication.Category.choices), "unclassified"],
        allow_blank=True,
        required=False,
    )

    class Meta:
        model = EmailApplication
        fields = ["status", "manual_category"]


class TestEmailSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    position = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    subject = serializers.CharField(max_length=998, required=False, allow_blank=True, default="")
    body = serializers.CharField(required=False, allow_blank=True, default="")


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
            "attachment_text",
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
