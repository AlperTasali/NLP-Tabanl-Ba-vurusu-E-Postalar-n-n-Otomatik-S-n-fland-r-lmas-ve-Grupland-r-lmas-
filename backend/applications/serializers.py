from rest_framework import serializers

from .avatar import sender_avatar_url
from .models import (
    ApplicationAttachment,
    ApplicationNote,
    EmailApplication,
    PredictionHistory,
)
from .statuses import status_keys


class ApplicationAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationAttachment
        fields = ["id", "filename", "content_type", "size", "created_at"]
        read_only_fields = fields


class PredictionHistorySerializer(serializers.ModelSerializer):
    actor_email = serializers.SerializerMethodField()

    class Meta:
        model = PredictionHistory
        fields = [
            "id",
            "kind",
            "old_category",
            "new_category",
            "old_status",
            "new_status",
            "confidence_score",
            "actor_email",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_email(self, obj):
        return obj.actor.email if obj.actor else None


class ApplicationNoteSerializer(serializers.ModelSerializer):
    author_email = serializers.SerializerMethodField()

    class Meta:
        model = ApplicationNote
        fields = ["id", "text", "author_email", "created_at"]
        read_only_fields = ["id", "author_email", "created_at"]

    def get_author_email(self, obj):
        return obj.author.email if obj.author else None


class EmailApplicationSerializer(serializers.ModelSerializer):
    """Liste + oluşturma görünümü. Gövde önizlemesi clean_text'ten gelir."""

    preview = serializers.SerializerMethodField()
    has_duplicate = serializers.SerializerMethodField()
    photo_attachment_id = serializers.SerializerMethodField()
    sender_avatar_url = serializers.SerializerMethodField()

    def get_has_duplicate(self, obj):
        return (getattr(obj, "dup_count", 0) or 0) > 1

    def get_sender_avatar_url(self, obj):
        return sender_avatar_url(obj.sender_email)

    def get_photo_attachment_id(self, obj):
        for attachment in obj.attachments.all():
            if (attachment.content_type or "").startswith("image/"):
                return attachment.id
        return None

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
            "prediction_reason",
            "decision_trace",
            "manual_category",
            "confidence_score",
            "extracted_data",
            "attachment_count",
            "source",
            "has_duplicate",
            "photo_attachment_id",
            "sender_avatar_url",
            "status",
            "message_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "predicted_category",
            "prediction_reason",
            "decision_trace",
            "confidence_score",
            "manual_category",
            "status",
            "extracted_data",
            "attachment_count",
            "source",
            "has_duplicate",
            "photo_attachment_id",
            "sender_avatar_url",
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

    # Özel profilde şerit kodları dinamik olduğu için serbest metin;
    # geçerlilik validate_manual_category içinde taksonomiye göre denetlenir.
    manual_category = serializers.CharField(
        allow_blank=True,
        required=False,
        max_length=64,
    )
    status = serializers.CharField(required=False, max_length=32)

    class Meta:
        model = EmailApplication
        fields = ["status", "manual_category"]

    def validate_status(self, value):
        value = (value or "").strip()
        company = getattr(getattr(self.context.get("request"), "user", None), "company", None)
        if not value:
            raise serializers.ValidationError("Durum zorunludur.")
        if company is not None and value not in status_keys(company):
            raise serializers.ValidationError("Bu durum aktif şirket için tanımlı değil.")
        return value

    def validate_manual_category(self, value):
        request = self.context.get("request")
        company = getattr(getattr(request, "user", None), "company", None)
        if company is not None:
            from .taxonomy import is_valid_category, is_valid_company_category

            valid = (
                is_valid_company_category(company, value)
                if company.workspace_profile == "custom"
                else is_valid_category(company.workspace_profile, value)
            )
            if not valid:
                raise serializers.ValidationError(
                    "Bu kategori aktif çalışma alanı profiline ait değil."
                )
        return value


class DiscoverSerializer(serializers.Serializer):
    """Girişsiz alan analizi girdisi: serbest metin ve/veya PDF CV."""

    MAX_TEXT = 15000
    MAX_FILE = 5 * 1024 * 1024

    text = serializers.CharField(required=False, allow_blank=True, max_length=MAX_TEXT)
    file = serializers.FileField(required=False, allow_null=True)

    def validate(self, attrs):
        has_text = bool((attrs.get("text") or "").strip())
        upload = attrs.get("file")
        if not has_text and not upload:
            raise serializers.ValidationError(
                "text veya file alanlarından biri zorunludur."
            )
        if upload:
            if upload.size > self.MAX_FILE:
                raise serializers.ValidationError({"file": "Dosya en fazla 5 MB olabilir."})
            if not (upload.name or "").lower().endswith(".pdf"):
                raise serializers.ValidationError({"file": "Yalnızca PDF kabul edilir."})
        return attrs


class TestEmailSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    position = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    subject = serializers.CharField(max_length=998, required=False, allow_blank=True, default="")
    body = serializers.CharField(required=False, allow_blank=True, default="")
    # Opsiyonel CV eki (PDF/TXT, azami 5 MB)
    attachment = serializers.FileField(required=False, write_only=True)

    def validate_attachment(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Ek dosyası 5 MB sınırını aşıyor.")
        content_type = (value.content_type or "").lower()
        name = (value.name or "").lower()
        if content_type not in ("application/pdf", "text/plain") and not name.endswith(
            (".pdf", ".txt")
        ):
            raise serializers.ValidationError("Yalnızca PDF veya metin dosyası eklenebilir.")
        return value


class EmailApplicationDetailSerializer(serializers.ModelSerializer):
    """Detay görünümü. body_html yalnızca burada döner; arayüz ham HTML render etmez."""

    attachments = ApplicationAttachmentSerializer(many=True, read_only=True)
    has_duplicate = serializers.SerializerMethodField()
    category_feedback_count = serializers.SerializerMethodField()
    photo_attachment_id = serializers.SerializerMethodField()
    sender_avatar_url = serializers.SerializerMethodField()

    def get_category_feedback_count(self, obj):
        code = obj.manual_category or obj.predicted_category
        if not code:
            return 0
        return obj.feedback.filter(category_code=code).count()

    def get_has_duplicate(self, obj):
        return (getattr(obj, "dup_count", 0) or 0) > 1

    def get_photo_attachment_id(self, obj):
        for attachment in obj.attachments.all():
            if (attachment.content_type or "").startswith("image/"):
                return attachment.id
        return None

    def get_sender_avatar_url(self, obj):
        return sender_avatar_url(obj.sender_email)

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
            "prediction_reason",
            "decision_trace",
            "manual_category",
            "confidence_score",
            "extracted_data",
            "attachment_count",
            "attachments",
            "source",
            "has_duplicate",
            "category_feedback_count",
            "photo_attachment_id",
            "sender_avatar_url",
            "status",
            "mailbox",
            "message_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class BulkUpdateSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), min_length=1, max_length=500)
    status = serializers.CharField(required=False, max_length=32)
    manual_category = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=64,
    )

    def validate_status(self, value):
        value = (value or "").strip()
        company = getattr(getattr(self.context.get("request"), "user", None), "company", None)
        if not value:
            raise serializers.ValidationError("Durum zorunludur.")
        if company is not None and value not in status_keys(company):
            raise serializers.ValidationError("Bu durum aktif şirket için tanımlı değil.")
        return value

    def validate(self, attrs):
        if "status" not in attrs and "manual_category" not in attrs:
            raise serializers.ValidationError("status veya manual_category alanlarından biri zorunludur.")
        return attrs
