from django.conf import settings
from django.db import models


class EmailApplication(models.Model):
    """Tek kanonik başvuru modeli.

    İki eksen ayrıdır:
    - ``status``: İK süreç aşaması (Yeni, İncelendi, Mülakat, Kabul, Ret).
    - ``predicted_category`` / ``manual_category``: NLP kategori ekseni.
    IMAP alanları (uid, message_id, clean_text) mailbox modülünden gelir.
    """

    class Status(models.TextChoices):
        NEW = "new", "Yeni"
        REVIEWED = "reviewed", "İncelendi"
        INTERVIEW = "interview", "Mülakata Çağrıldı"
        REJECTED = "rejected", "Reddedildi"
        ACCEPTED = "accepted", "Kabul Edildi"

    class Category(models.TextChoices):
        FRONTEND = "Frontend Developer", "Frontend Developer"
        BACKEND = "Backend Developer", "Backend Developer"
        DATA = "Data Scientist", "Data Scientist"
        NETWORK = "Network Engineer", "Network Engineer"

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="applications",
    )

    # Gönderen / konu / gövde
    sender_name = models.CharField("gönderen adı", max_length=255, blank=True)
    sender_email = models.EmailField("gönderen e-postası", max_length=320, blank=True)
    subject = models.CharField("konu", max_length=998, blank=True)
    sent_at = models.DateTimeField("gönderim tarihi", null=True, blank=True)

    body_text = models.TextField("düz metin gövde", blank=True)
    body_html = models.TextField("HTML gövde", blank=True)
    clean_text = models.TextField("temizlenmiş metin", blank=True)
    # PDF/TXT eklerinden çıkarılan metin (örn. CV); sınıflandırma girdisine dahildir
    attachment_text = models.TextField("ek metni (CV)", blank=True, default="")

    # NLP tahmini + manuel düzeltme
    predicted_category = models.CharField(
        "tahmini kategori",
        max_length=64,
        choices=Category.choices,
        blank=True,
        default="",
    )
    manual_category = models.CharField(
        "manuel kategori",
        max_length=64,
        choices=Category.choices,
        blank=True,
        default="",
    )
    confidence_score = models.FloatField(
        "güven skoru", null=True, blank=True,
    )

    # Süreç durumu (İK aşaması)
    status = models.CharField(
        "durum",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )

    # IMAP kimliği (manuel/test kayıtlarında boş kalabilir)
    mailbox = models.CharField("posta kutusu", max_length=255, default="INBOX")
    uid_validity = models.BigIntegerField("UIDVALIDITY", null=True, blank=True)
    uid = models.BigIntegerField("IMAP UID", null=True, blank=True)
    message_id = models.CharField("Message-ID", max_length=512, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "E-posta Başvurusu"
        verbose_name_plural = "E-posta Başvuruları"
        ordering = ["-sent_at", "-id"]
        constraints = [
            # Aynı e-posta farklı şirketlerde ayrı kayıt olabilir.
            # Boş message_id'ler (manuel kayıtlar) unique'e takılmaz.
            models.UniqueConstraint(
                fields=["company", "message_id"],
                condition=models.Q(message_id__gt=""),
                name="uniq_app_company_message_id",
            ),
            models.UniqueConstraint(
                fields=["company", "mailbox", "uid_validity", "uid"],
                name="uniq_app_company_mailbox_uid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["company", "-sent_at"], name="app_company_sent_idx"
            ),
            models.Index(
                fields=["company", "status"], name="app_company_status_idx"
            ),
            models.Index(
                fields=["company", "predicted_category"],
                name="app_company_category_idx",
            ),
        ]

    def __str__(self):
        return f"{self.subject or '(konusuz)'} - {self.sender_email}"

    @property
    def effective_category(self):
        """Kanban kolonunu belirleyen kategori.

        ``manual_category == "unclassified"`` zorla sınıflandırılmamış demektir
        (örn. kartın Sınıflandırılmamış sütununa sürüklenmesi).
        """
        if self.manual_category == "unclassified":
            return ""
        if self.manual_category:
            return self.manual_category
        return self.predicted_category or ""


class PredictionHistory(models.Model):
    """Tahmin ve manuel düzeltme geçmişi (audit)."""

    class Kind(models.TextChoices):
        AUTO = "auto", "Otomatik tahmin"
        MANUAL = "manual", "Manuel düzeltme"
        STATUS = "status", "Durum değişikliği"

    application = models.ForeignKey(
        EmailApplication, on_delete=models.CASCADE, related_name="history"
    )
    kind = models.CharField("tür", max_length=16, choices=Kind.choices)
    old_category = models.CharField("eski kategori", max_length=64, blank=True)
    new_category = models.CharField("yeni kategori", max_length=64, blank=True)
    old_status = models.CharField("eski durum", max_length=20, blank=True)
    new_status = models.CharField("yeni durum", max_length=20, blank=True)
    confidence_score = models.FloatField("güven skoru", null=True, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="application_history",
        verbose_name="işlemi yapan",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["application", "-created_at"],
                name="history_app_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.application_id} · {self.kind} · {self.created_at:%Y-%m-%d %H:%M}"
