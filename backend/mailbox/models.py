# Başvuru modeli kanonik olarak applications uygulamasındadır
# (applications.EmailApplication). Bu uygulama IMAP servis katmanını
# ve şirket IMAP ayarlarını barındırır.

from django.db import models


class ImapCompanyConfig(models.Model):
    """Şirket başına dinamik IMAP bağlantı ayarı (Hafta 9 vaadi).

    Şifre düz metin saklanmaz; bkz. mailbox.crypto.
    """

    company = models.OneToOneField(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="imap_config",
    )
    host = models.CharField("IMAP sunucusu", max_length=255, blank=True, default="")
    port = models.PositiveIntegerField("port", default=993)
    username = models.CharField("kullanıcı adı", max_length=255, blank=True, default="")
    password_encrypted = models.TextField("şifreli şifre", blank=True, default="")
    folder = models.CharField("klasör", max_length=255, default="INBOX")
    use_ssl = models.BooleanField("TLS kullan", default=True)
    last_sync_at = models.DateTimeField("son senkron", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company.name} IMAP ({self.host or '-'})"


class ImapCursor(models.Model):
    """Posta kutusu başına IMAP UID imleci.

    Filtrelenen/atlanan postalar da imleci ilerletir; böylece aynı postalar
    her senkronda yeniden çekilmez. UIDVALIDITY değişince yeni satır açılır.
    """

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="imap_cursors",
    )
    mailbox = models.CharField("posta kutusu", max_length=255, default="INBOX")
    uid_validity = models.BigIntegerField("UIDVALIDITY")
    last_uid = models.BigIntegerField("son işlenen UID", default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "mailbox", "uid_validity"],
                name="uniq_imap_cursor_company_mailbox_validity",
            ),
        ]

    def __str__(self):
        return f"{self.company_id} · {self.mailbox} · {self.uid_validity} · {self.last_uid}"
