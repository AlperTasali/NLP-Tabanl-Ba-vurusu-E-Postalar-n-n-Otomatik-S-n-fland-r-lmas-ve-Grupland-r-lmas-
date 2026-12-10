"""Kayıtlı IMAP ayarlarıyla tüm şirketleri (veya tek şirketi) senkronlar.

Kullanım:
    python manage.py sync_imap
    python manage.py sync_imap --company 3
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from mailbox import crypto
from mailbox.imap_service import ImapConfig, fetch_new_emails
from mailbox.models import ImapCompanyConfig


class Command(BaseCommand):
    help = "Şirket IMAP kutularını senkronlar (çek -> sınıflandır -> kaydet)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--company",
            type=int,
            default=None,
            help="Yalnızca bu şirket kimliğini senkronla.",
        )

    def handle(self, *args, **options):
        configs = ImapCompanyConfig.objects.select_related("company")
        if options["company"]:
            configs = configs.filter(company_id=options["company"])
        configs = [c for c in configs if c.host]

        if not configs:
            self.stdout.write("Senkronlanacak IMAP ayarı bulunamadı.")
            return

        for config in configs:
            imap_config = ImapConfig(
                host=config.host,
                username=config.username,
                password=crypto.decrypt(config.password_encrypted),
                port=config.port,
                mailbox=config.folder,
                use_ssl=config.use_ssl,
            )
            try:
                summary = fetch_new_emails(config.company, imap_config)
            except Exception as exc:  # bir şirketin hatası diğerlerini durdurmasın
                self.stderr.write(f"{config.company.name}: HATA {exc}")
                continue

            config.last_sync_at = timezone.now()
            config.save(update_fields=["last_sync_at", "updated_at"])
            self.stdout.write(
                f"{config.company.name}: fetched={summary['fetched']} "
                f"saved={summary['saved']} duplicates={summary['duplicates']} "
                f"failed={summary['failed']}"
            )
