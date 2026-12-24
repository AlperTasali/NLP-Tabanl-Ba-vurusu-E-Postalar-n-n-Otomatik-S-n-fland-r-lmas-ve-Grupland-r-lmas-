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
        MOBILE = "Mobile Developer", "Mobile Developer"
        DATA = "Data Scientist", "Data Scientist"
        DEVOPS = "DevOps Engineer", "DevOps Engineer"
        QA = "QA Engineer", "QA Engineer"
        UIUX = "UI/UX Designer", "UI/UX Designer"
        NETWORK = "Network Engineer", "Network Engineer"
        # Üniversite gelen kutusu profili (student) kategorileri
        EXAM_GRADES = "EXAM_GRADES", "Sınav & Notlar"
        ASSIGNMENT = "ASSIGNMENT", "Ödev & Proje"
        CAREER_INTERNSHIP = "CAREER_INTERNSHIP", "Staj & Kariyer"
        CLUB_EVENT = "CLUB_EVENT", "Kulüp & Etkinlik"
        ADMIN_NOTICE = "ADMIN_NOTICE", "İdari Duyuru"
        NOISE_PROMO = "NOISE_PROMO", "Bülten & Gürültü"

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
    # Açıklanabilirlik: sınıflandırmayı tetikleyen anahtar kelimeler (G4)
    prediction_reason = models.JSONField(
        "tahmin gerekçesi", blank=True, default=list
    )
    # Karar Röntgeni: adapter, süre, dil, ilk 3 aday, sinyal kırılımı (Faz B)
    decision_trace = models.JSONField("karar izi", null=True, blank=True)

    # Yapılandırılmış aday çıkarma v1: telefon/beceriler/deneyim (G7)
    extracted_data = models.JSONField(
        "çıkarılan aday alanları", blank=True, default=dict
    )
    # Ek sayısı; metin çıkarılamadıysa UI'da uyarı için (G12)
    attachment_count = models.PositiveIntegerField("ek sayısı", default=0)

    # Başvurunun geldiği kanal (sunum/demo izlenebilirliği)
    class Source(models.TextChoices):
        IMAP = "imap", "E-posta (IMAP)"
        TEST = "test", "Test başvurusu"
        MANUAL = "manual", "Manuel"
        STAND = "stand", "Sergi Ziyaretçisi"

    source = models.CharField(
        "kaynak", max_length=16, choices=Source.choices, default=Source.MANUAL
    )

    # Süreç durumu (varsayılan İK aşaması; şirket bazlı özelleştirilebilir)
    status = models.CharField(
        "durum",
        max_length=32,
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
    old_status = models.CharField("eski durum", max_length=32, blank=True)
    new_status = models.CharField("yeni durum", max_length=32, blank=True)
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


class ProcessingEvent(models.Model):
    """Pipeline adım günlüğü: mail geldi → parse → ek çıkarımı → temizlik →
    sınıflandırma → çıkarma → kayıt; ayrıca manuel düzeltmeler (history ile
    birlikte sorguda birleştirilir).
    """

    class Step(models.TextChoices):
        FETCHED = "fetched", "Posta kutusundan çekildi"
        PARSED = "parsed", "E-posta ayrıştırıldı"
        ATTACHMENT_EXTRACTED = "attachment_extracted", "Ek metni çıkarıldı"
        CLEANED = "cleaned", "Metin temizlendi"
        CLASSIFIED = "classified", "Sınıflandırıldı"
        EXTRACTED = "extracted", "Yapılandırılmış alanlar çıkarıldı"
        SAVED = "saved", "Kaydedildi"
        RECEIVED = "received", "Başvuru alındı"
        FILTERED = "filtered", "Alakasız olduğu için elendi"
        MANUAL_CORRECTED = "manual_corrected", "Manuel düzeltme"
        STATUS_CHANGED = "status_changed", "Durum değişikliği"

    application = models.ForeignKey(
        EmailApplication,
        on_delete=models.CASCADE,
        related_name="processing_events",
        null=True,
        blank=True,
    )
    # Filtrelenen (başvuru kaydı açılmayan) mailler de şirket akışında görünür.
    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="processing_events",
        null=True,
        blank=True,
    )
    subject = models.CharField("konu", max_length=998, blank=True, default="")
    sender_name = models.CharField("gönderen adı", max_length=255, blank=True, default="")
    sender_email = models.EmailField("gönderen e-postası", max_length=320, blank=True, default="")
    step = models.CharField("adım", max_length=32, choices=Step.choices)
    detail = models.JSONField("detay", blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(
                fields=["application", "created_at"],
                name="proc_app_created_idx",
            ),
        ]

    def __str__(self):
        ref = self.application_id or self.subject or self.company_id or "-"
        return f"{ref} · {self.step}"


class ApplicationAttachment(models.Model):
    """Başvurunun orijinal eki (örn. CV PDF'i). Yetki: yalnızca sahip şirket."""

    application = models.ForeignKey(
        EmailApplication, on_delete=models.CASCADE, related_name="attachments"
    )
    filename = models.CharField("dosya adı", max_length=255)
    content_type = models.CharField("içerik tipi", max_length=128, blank=True)
    size = models.PositiveIntegerField("boyut (bayt)", default=0)
    file = models.FileField("dosya", upload_to="attachments/%Y/%m/")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


class ApplicationStatus(models.Model):
    """Şirket bazlı özelleştirilebilir başvuru durumu.

    Varsayılanlar ilk kullanımda ``applications.statuses.ensure_statuses`` ile
    oluşturulur; kullanıcı yeni durum ekleyebilir, adını/tonunu değiştirebilir
    veya silebilir. Silinen durumdaki başvurular kalan ilk duruma taşınır.
    """

    class Tone(models.TextChoices):
        NEUTRAL = "neutral", "Nötr"
        INFO = "info", "Bilgi"
        WARNING = "warning", "Uyarı"
        SUCCESS = "success", "Olumlu"
        DANGER = "danger", "Olumsuz"

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="application_statuses",
    )
    key = models.CharField("durum kodu", max_length=32)
    label = models.CharField("durum adı", max_length=60)
    tone = models.CharField(
        "ton",
        max_length=16,
        choices=Tone.choices,
        default=Tone.NEUTRAL,
    )
    position = models.PositiveSmallIntegerField("sıra", default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "Başvuru durumu"
        verbose_name_plural = "Başvuru durumları"
        constraints = [
            models.UniqueConstraint(
                fields=["company", "key"],
                name="uniq_application_status_company_key",
            ),
        ]

    def __str__(self):
        return f"{self.company_id} · {self.key} · {self.label}"


class WorkspaceCategory(models.Model):
    """Özel (custom) çalışma alanının kullanıcı tanımlı şeridi."""

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="workspace_categories",
    )
    code = models.CharField("kod", max_length=32)  # CUSTOM_1..8, sabit kalır
    label = models.CharField("ad", max_length=60)
    description = models.TextField("açıklama", blank=True, default="")
    color_key = models.CharField("renk anahtarı", max_length=20, default="unclassified")
    keywords = models.JSONField("anahtar kelimeler", default=list, blank=True)
    sender_patterns = models.JSONField("gönderen kalıpları", default=list, blank=True)
    position = models.PositiveSmallIntegerField("sıra", default=0)
    is_active = models.BooleanField("aktif", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "Çalışma alanı kategorisi"
        verbose_name_plural = "Çalışma alanı kategorileri"
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"], name="uniq_workspace_category_code"
            ),
        ]

    def __str__(self):
        return f"{self.company_id} · {self.code} · {self.label}"


class WorkspaceSettings(models.Model):
    """Özel profil giriş kapısı ve sınıflandırma eşiği."""

    company = models.OneToOneField(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="workspace_settings",
    )
    allowed_domains = models.JSONField("izinli domainler", default=list, blank=True)
    blocked_patterns = models.JSONField("engellenen kalıplar", default=list, blank=True)
    require_attachment = models.BooleanField("ek zorunlu", default=False)
    confidence_threshold = models.FloatField("güven eşiği", default=0.35)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company_id} workspace settings"


class WorkspaceTemplate(models.Model):
    """Şirketin kendi kaydettiği Atölye şablonu (şeritler, ayarlar, durumlar)."""

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="workspace_templates",
    )
    name = models.CharField("şablon adı", max_length=60)
    description = models.TextField("açıklama", blank=True, default="")
    config = models.JSONField("şablon içeriği", default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="workspace_templates",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Çalışma alanı şablonu"
        verbose_name_plural = "Çalışma alanı şablonları"

    def __str__(self):
        return f"{self.company_id} · {self.name}"


class CategoryFeedback(models.Model):
    """"Sürükle, öğrensin" örneği: kullanıcının düzelttiği kartın etiketli metni."""

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="category_feedback",
    )
    application = models.ForeignKey(
        EmailApplication,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback",
    )
    text = models.TextField("metin")
    category_code = models.CharField("kategori kodu", max_length=32)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="category_feedback",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company", "category_code"], name="feedback_company_cat_idx"),
        ]

    def __str__(self):
        return f"{self.company_id} · {self.category_code} · {self.created_at:%Y-%m-%d %H:%M}"


class ApplicationNote(models.Model):
    """Başvuru üzerine kısa ekip notu (G9)."""

    application = models.ForeignKey(
        EmailApplication, on_delete=models.CASCADE, related_name="notes"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="application_notes",
        verbose_name="yazar",
    )
    text = models.TextField("not")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Not {self.id} ({self.application_id})"
