"""Üniversite gelen kutusu (student) profili için demo şirketi + verisi.

Kullanım:
    python manage.py seed_student_demo

Idempotent: şirket/kullanıcı get_or_create; başvuru verisi bir kez oluşturulur.
Giriş: ogrenci@demo.test / OgrenciDemo123!
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import Role
from applications.classifier import classify
from applications.extraction import extract_structured
from applications.models import EmailApplication, PredictionHistory
from applications.views import _log_pipeline_events
from companies.models import Company

DEMO_COMPANY = "Üniversite Demo"
DEMO_EMAIL = "ogrenci@demo.test"
DEMO_PASSWORD = "OgrenciDemo123!"

MAILS = [
    ("BIL 201 Vize Sınavı Programı",
     "Merhaba, BIL 201 vize sınavı 14 Ocak saat 10.00'da A-201 salonunda yapılacaktır. Sınav süresi 90 dakikadır, kimlik kartınızı getirin."),
    ("MAT 102 Final Notları Açıklandı",
     "Final notları OBS sistemine girilmiştir. Harf notu itirazları 5 iş günü içinde Öğrenci İşleri'ne yapılmalıdır."),
    ("Mazeret Sınavı Başvuru Sonucu",
     "Mazeret sınavı başvurunuz onaylanmıştır. Sınavınız 22 Ocak Çarşamba 14.00'te B-105 salonunda yapılacaktır."),
    ("Ödev 2 Teslim Tarihi Uzatıldı",
     "COM 210 ikinci ödevin teslim tarihi 20 Aralık Cuma 23.59'a uzatılmıştır. GitHub Classroom üzerinden yükleyin, README zorunludur."),
    ("Lab Raporu Formatı",
     "Laboratuvar raporu en fazla 10 sayfa ve IEEE formatında olmalıdır. Teslim paketinde kod ve rapor birlikte yer almalı."),
    ("Dönem Projesi Sunum Takvimi",
     "Proje sunumları 18 Aralık haftası laboratuvar saatinde yapılacaktır. Takvim ekte paylaşılmıştır, takımınızın saatini kontrol edin."),
    ("Yaz Stajı Başvuruları Açıldı",
     "Yaz stajı başvuruları portal üzerinden 2 Şubat'a kadar alınacaktır. Sigorta evrakları staj başlangıcından önce tamamlanmalıdır."),
    ("Teknokent Kariyer Fuarı",
     "12 Mart'ta Mühendislik fuaye alanında 50 şirketin katılacağı kariyer fuarı düzenlenecek. CV kliniği de yer alıyor."),
    ("Burs Başvurusu Son Hatırlatma",
     "Burs başvuru formu ve transkript 31 Aralık'a kadar Kariyer Merkezi'ne iletilmelidir. Sonuçlar dönem başında açıklanacaktır."),
    ("Hackathon Kayıtları Açıldı",
     "36 saatlik hackathon 21-22 Aralık'ta Teknokent A Blok'ta yapılacak. Takımlar 2-4 kişi olabilir; kayıt formu bio.link/uni-hack adresindedir."),
    ("AI Semineri: Üretken Modeller",
     "Yapay Zeka Topluluğu'nun düzenlediği seminer 18 Aralık Perşembe 17.30'da Konferans Salonu'nda. Katılım ücretsiz, sertifika verilecektir."),
    ("Figma Atölyesi",
     "Bilişim Kulübü Figma atölyesi düzenliyor. Laptop getirmeniz yeterli, kontenjan 30 kişi ile sınırlıdır."),
    ("Ders Kayıt Yenileme Tarihleri",
     "Kayıt yenileme 13-17 Ocak tarihleri arasında OBS üzerinden yapılacaktır. Mali yükümlülükler tamamlanmadan ders seçimi aktif olmayacaktır."),
    ("Bahar Dönemi Harç Ödemeleri",
     "Harç ödemeleri banka ATM veya online sistemden 10 Ocak'a kadar gerçekleştirilebilir. Geciken ödemelerde ders kaydı bloke olur."),
    ("Yemekhane Kart Yenileme",
     "Yemekhane kart yenileme işlemleri 20 Ocak'a kadar sürüyor. Kart ofisi 09.00-16.00 arası hizmet vermektedir."),
    ("Bu Hafta Sonu %40 İndirim",
     "Tüm ürünlerde %40 indirim bu hafta sonu sadece! Kod: HAFTA40. Abonelikten çıkmak için alt bağlantıyı kullanabilirsiniz."),
    ("Haftalık Bülten - Aralık",
     "Bu haftanın bülteni: yeni içerikler, etkinlik önerileri ve kampanyalar. İlgini çeken başlıklara göz at, bildirimleri açmayı unutma."),
]


class Command(BaseCommand):
    help = "Üniversite gelen kutusu profili için demo şirketi, kullanıcı ve 17 e-posta oluşturur."

    def handle(self, *args, **options):
        company, _created = Company.objects.get_or_create(
            name=DEMO_COMPANY,
            defaults={"workspace_profile": Company.WorkspaceProfile.STUDENT,
                      "email": DEMO_EMAIL},
        )
        if company.workspace_profile != Company.WorkspaceProfile.STUDENT:
            company.workspace_profile = Company.WorkspaceProfile.STUDENT
            company.save(update_fields=["workspace_profile"])

        role, _ = Role.objects.get_or_create(code=Role.USER, defaults={"name": "User"})
        User = get_user_model()
        user, user_created = User.objects.get_or_create(
            email=DEMO_EMAIL, defaults={"company": company, "role": role}
        )
        if user_created:
            user.set_password(DEMO_PASSWORD)
            user.save()

        if EmailApplication.objects.filter(company=company).exists():
            self.stdout.write(
                "Öğrenci demo verisi zaten var; atlandı. "
                f"Giriş: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
            return

        created = 0
        for subject, body in MAILS:
            category, confidence, reasons = classify(
                f"{subject}\n{body}", profile="student"
            )
            application = EmailApplication.objects.create(
                company=company,
                sender_name="Üniversite",
                sender_email="duyuru@uni.edu.tr",
                subject=subject,
                body_text=body,
                clean_text=body,
                predicted_category=category,
                confidence_score=confidence if category else None,
                prediction_reason=reasons,
                source=EmailApplication.Source.TEST,
            )
            PredictionHistory.objects.create(
                application=application,
                kind=PredictionHistory.Kind.AUTO,
                new_category=category,
                confidence_score=confidence if category else None,
            )
            _log_pipeline_events(
                application,
                source_label="test",
                received_detail={"channel": "seed-student-demo"},
                classified_detail={
                    "adapter": "Adapter-5 (öğrenci TF-IDF)",
                    "category": category or "Sınıflandırılmamış",
                    "confidence": confidence if category else 0,
                    "reasons": reasons,
                },
                extracted=extract_structured(f"{subject}\n{body}"),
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
