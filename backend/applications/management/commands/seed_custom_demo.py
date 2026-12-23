"""Özel çalışma alanı (custom) demo hesabı ve verisi.

Kullanım:
    python manage.py seed_custom_demo

Idempotent. Giriş: atolye@demo.test / AtolyeDemo123!
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import Role
from applications.classifier import adapter_label, classify
from applications.extraction import extract_structured
from applications.models import (
    EmailApplication,
    PredictionHistory,
    WorkspaceCategory,
    WorkspaceSettings,
)
from applications.views import _log_pipeline_events
from applications.workspace import TEMPLATES
from companies.models import Company

DEMO_COMPANY = "Atölye Demo"
DEMO_EMAIL = "atolye@demo.test"
DEMO_PASSWORD = "AtolyeDemo123!"

MAILS = [
    ("Müşteri: faturamda hata var", "Merhaba, geçen ayın faturasında iki kalem fazla görünüyor. Kontrol edip dönüş yapar mısınız?"),
    ("Yeni teklif talebi: web sitesi", "Merhaba, küçük bir portföy sitesi için teklifinizi merak ediyorum. Teslim süresi ve fiyat bilgisi rica ederim."),
    ("Teklif revizyonu", "Gönderdiğiniz teklifte tasarım kalemi eksik gibi. Revize edip tekrar paylaşabilir misiniz?"),
    ("Aralık faturası ekte", "Aralık dönemi faturanız ektedir. Ödeme için son tarih 10 Ocak."),
    ("Ödeme yaptım, dekont ektedir", "Dünkü faturayı havale ile ödedim, dekontu ekliyorum. Teşekkürler."),
    ("Sitede hata: form gönderilmiyor", "İletişim formu gönderilince sayfa donuyor. Acil olarak bakabilir misiniz?"),
    ("Hata devam ediyor", "Formdaki sorun hâlâ sürüyor, tarayıcı konsolundaki hatayı ekran görüntüsü olarak koydum."),
    ("Kampanya: Bu hafta %40 indirim", "Tüm hizmetlerde bu hafta sonu %40 indirim! Kaçırmayın. Abonelikten çıkmak için tıklayın."),
    ("Bülten - Aralık sayısı", "Bu ayın bülteni: yeni yazılar, ipuçları ve indirimler. İlgini çeken başlıklara göz at."),
    ("Müşteri memnuniyeti anketi", "Hizmetimizle ilgili kısa bir anket doldurur musunuz? 2 dakika sürüyor."),
]


class Command(BaseCommand):
    help = "Özel çalışma alanı demo hesabı + şablon şeritleri + örnek mailler oluşturur."

    def handle(self, *args, **options):
        company, _created = Company.objects.get_or_create(
            name=DEMO_COMPANY,
            defaults={
                "workspace_profile": Company.WorkspaceProfile.CUSTOM,
                "email": DEMO_EMAIL,
            },
        )
        if company.workspace_profile != Company.WorkspaceProfile.CUSTOM:
            company.workspace_profile = Company.WorkspaceProfile.CUSTOM
            company.save(update_fields=["workspace_profile"])

        role, _ = Role.objects.get_or_create(code=Role.USER, defaults={"name": "User"})
        User = get_user_model()
        user, user_created = User.objects.get_or_create(
            email=DEMO_EMAIL, defaults={"company": company, "role": role}
        )
        if user_created:
            user.set_password(DEMO_PASSWORD)
            user.save()

        if not WorkspaceCategory.objects.filter(company=company).exists():
            template = TEMPLATES["freelancer"]
            base = company.workspace_category_seq or 0
            for index, item in enumerate(template["categories"], start=1):
                WorkspaceCategory.objects.create(
                    company=company,
                    code=f"CUSTOM_{base + index}",
                    label=item["label"],
                    description=item.get("description", ""),
                    color_key=item.get("color_key", "unclassified"),
                    keywords=item.get("keywords", []),
                    sender_patterns=item.get("sender_patterns", []),
                    position=index,
                )
            Company.objects.filter(pk=company.pk).update(
                workspace_category_seq=base + len(template["categories"])
            )
            settings, _ = WorkspaceSettings.objects.get_or_create(company=company)
            for field, value in template["settings"].items():
                setattr(settings, field, value)
            settings.save()

        if EmailApplication.objects.filter(company=company).exists():
            self.stdout.write(
                f"Atölye demo verisi zaten var; atlandı. Giriş: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
            return

        created = 0
        for index, (subject, body) in enumerate(MAILS):
            text = f"{subject}\n{body}"
            category, confidence, reasons = classify(
                text, profile="custom", company=company
            )
            application = EmailApplication.objects.create(
                company=company,
                sender_name=f"Müşteri {index + 1}",
                sender_email=f"musteri{index + 1}@ornek.com",
                subject=subject,
                body_text=body,
                clean_text=body,
                predicted_category=category,
                confidence_score=confidence if category else None,
                prediction_reason=reasons,
                extracted_data=extract_structured(text),
                source=EmailApplication.Source.TEST,
                message_id=f"<atolye-{index + 1}@demo.local>",
            )
            _log_pipeline_events(
                application,
                source_label="test",
                received_detail={"channel": "seed-custom-demo"},
                classified_detail={
                    "adapter": adapter_label(text, "custom"),
                    "category": category or "Sınıflandırılmamış",
                    "confidence": confidence if category else 0,
                    "reasons": reasons,
                },
                extracted=application.extracted_data,
            )
            PredictionHistory.objects.create(
                application=application,
                kind=PredictionHistory.Kind.AUTO,
                new_category=category,
                confidence_score=confidence if category else None,
            )
            created += 1

        distribution = {}
        for app in EmailApplication.objects.filter(company=company):
            key = app.predicted_category or "unclassified"
            distribution[key] = distribution.get(key, 0) + 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{created} e-posta oluşturuldu · dağılım: {distribution} · "
                f"Giriş: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
        )
