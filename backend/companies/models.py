from django.db import models


class Company(models.Model):
    class WorkspaceProfile(models.TextChoices):
        HR = "hr", "Yazılım İK"
        STUDENT = "student", "Üniversite Gelen Kutusu"
        CUSTOM = "custom", "Özel Çalışma Alanı"

    workspace_profile = models.CharField(
        "çalışma alanı profili",
        max_length=16,
        choices=WorkspaceProfile.choices,
        default=WorkspaceProfile.HR,
    )

    # Özel çalışma alanı kategori kodu sayacı: silinen kod asla yeniden kullanılmaz
    workspace_category_seq = models.PositiveSmallIntegerField(
        "kategori kod sayacı", default=0
    )
    # Uygulanan son Atölye şablonu (durum ön ayarları için; boş olabilir)
    workspace_template = models.CharField(
        "çalışma alanı şablonu", max_length=32, blank=True, default=""
    )

    # Sergi standı: ziyaretçi QR köprüsü (admin açar/kapatır, token döndürür)
    stand_enabled = models.BooleanField("stant açık", default=False)
    stand_token = models.CharField(
        "stant token", max_length=32, blank=True, default=""
    )

    name = models.CharField(
        "şirket adı",
        max_length=255,
        unique=True,
    )

    tax_number = models.CharField(
        "vergi no",
        max_length=50,
        unique=True,
        null=True,
        blank=True,
    )

    email = models.EmailField(
        "şirket e-postası",
        blank=True,
    )

    phone = models.CharField(
        "telefon",
        max_length=30,
        blank=True,
    )

    address = models.TextField(
        "adres",
        blank=True,
    )

    is_active = models.BooleanField(
        "aktif",
        default=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "companies"
        verbose_name = "Şirket"
        verbose_name_plural = "Şirketler"
        ordering = ["name"]

    def __str__(self):
        return self.name


