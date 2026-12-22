"""Üniversite gelen kutusu sınıflandırıcısını (Adapter-5) eğitir.

Kullanım:
    python ml/train_student_inbox.py

- 6 kategori (Sınav & Notlar, Ödev & Proje, Staj & Kariyer, Kulüp & Etkinlik,
  İdari Duyuru, Bülten & Gürültü) için Türkçe ağırlıklı, çeşitlendirilmiş
  sentetik üniversite e-postası külliyatı üretir (kategori başına 72 örnek).
- Adapter-3 yaklaşımını izler: TF-IDF word(1-2) + char_wb(3-5) birleşimi
  ve LogisticRegression; %80/%20 stratifiye bölme.
- Artifact: backend/ml_artifacts/student_inbox.joblib
- Metrikler: backend/ml_artifacts/student_inbox_metrics.json
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_PATH = ROOT / "backend" / "ml_artifacts" / "student_inbox.joblib"
METRICS_PATH = ROOT / "backend" / "ml_artifacts" / "student_inbox_metrics.json"

CATEGORIES = [
    "EXAM_GRADES",
    "ASSIGNMENT",
    "CAREER_INTERNSHIP",
    "CLUB_EVENT",
    "ADMIN_NOTICE",
    "NOISE_PROMO",
]

SENDERS = {
    "EXAM_GRADES": [
        "Öğrenci İşleri <ogrenciisleri@uni.edu.tr>",
        "BIL 201 Hocası <ayse.demir@uni.edu.tr>",
        "OBS Sistemi <no-reply@obs.uni.edu.tr>",
        "Sınav Koordinatörlüğü <sinav@uni.edu.tr>",
        "MAT 102 Öğretim Üyesi <mehmet.kaya@uni.edu.tr>",
    ],
    "ASSIGNMENT": [
        "Arş. Gör. Ayşe Demir <ayse.demir@uni.edu.tr>",
        "Ders Paneli <panel@uni.edu.tr>",
        "GitHub Classroom <notifications@classroom.github.com>",
        "Proje Koordinatörü <proje@uni.edu.tr>",
        "LAB Sorumlusu <lab@uni.edu.tr>",
    ],
    "CAREER_INTERNSHIP": [
        "Kariyer Merkezi <kariyer@uni.edu.tr>",
        "Staj Ofisi <staj@uni.edu.tr>",
        "Teknokent <info@teknokent.edu.tr>",
        "TÜBİTAK Burs <burs@tubitak.gov.tr>",
        "Mezunlar Derneği <mezunlar@uni.edu.tr>",
    ],
    "CLUB_EVENT": [
        "Bilişim Kulübü <bilisim@uni.edu.tr>",
        "Yapay Zeka Topluluğu <ai@uni.edu.tr>",
        "Müzik Kulübü <muzik@uni.edu.tr>",
        "Robotik Kulübü <robotik@uni.edu.tr>",
        "Öğrenci Konseyi <konsey@uni.edu.tr>",
    ],
    "ADMIN_NOTICE": [
        "Öğrenci İşleri <ogrenciisleri@uni.edu.tr>",
        "Rektörlük <rektorluk@uni.edu.tr>",
        "Kütüphane <kutuphane@uni.edu.tr>",
        "Yemekhane <yemekhane@uni.edu.tr>",
        "Barınma Daire Başkanlığı <barinma@uni.edu.tr>",
    ],
    "NOISE_PROMO": [
        "Kampanya <kampanya@magaza.com>",
        "Bülten <bulten@haberdar.com>",
        "Marka Ekibi <no-reply@marka.co>",
        "Mağaza Destek <destek@magaza.com>",
        "Etkinlik Pazarlama <pazarlama@etkinlik.com>",
    ],
}

SUBJECTS = {
    "EXAM_GRADES": [
        "BIL 201 Veri Yapıları - Vize Sınavı Hakkında",
        "MAT 102 Final Sınavı Programı ve Salon Bilgisi",
        "OBS Not Girişi Tamamlandı - Dönem Sonu",
        "Bütünleme Sınavı Başvuru Takvimi",
        "Mazeret Sınavı Başvuru Sonuçları",
        "FİZ 101 Quiz 3 Sonuçları Yayında",
        "Dönem Sonu Final Takvimi Güncellendi",
        "Sınav Salonu Değişikliği - 14 Ocak",
        "Harf Notu İtiraz Süreci Başladı",
        "Güz Dönemi Ara Sınav Programı",
        "OBS Üzerinden Not İtirazı Nasıl Yapılır?",
        "Kimya 103 Bütünleme Listesi",
    ],
    "ASSIGNMENT": [
        "COM 210 Ödev 2 Teslim Tarihi Uzatıldı",
        "Yazılım Mühendisliği Proje Raporu Formatı",
        "LAB 3 Rapor Teslimi Cuma 23.59",
        "Veritabanı Dönem Projesi Sunum Planı",
        "GitHub Classroom Davet Linki - Ödev 1",
        "Bitirme Projesi Ara Rapor Değerlendirmesi",
        "Programlama II Homework 4",
        "Makine Öğrenmesi Mini Projesi Veri Seti",
        "Ödev 5 Değerlendirme Kriterleri Yayınlandı",
        "Takım Projesi Ara Teslim Hatırlatması",
    ],
    "CAREER_INTERNSHIP": [
        "Zorunlu Staj Başvuruları Başladı",
        "Teknokent Kariyer Fuarı - 50 Şirket",
        "TÜBİTAK 2209-A Öğrenci Projesi Bursu",
        "Yaz Stajı İlanı: Yazılım Mühendisliği",
        "Kariyer Merkezi CV Atölyesi",
        "Burs Başvurusu Son Hatırlatma",
        "Mezunlar Derneği Mentorluk Programı",
        "Staj Mülakat Hazırlık Semineri",
        "Part-time İş İlanları Panosu",
        "Yurt Dışı Yaz Okulu Bursları",
    ],
    "CLUB_EVENT": [
        "Hackathon 2027 Kayıtları Açıldı",
        "Bilişim Kulübü Açık Mikrofon Gecesi",
        "AI Semineri: Üretken Modeller",
        "Konser: Kampüs Bahçesi",
        "Atölye: Figma ile Prototip",
        "Yapay Zeka Topluluğu Genel Kurulu",
        "Kariyer Sohbeti: Mezunlar Buluşuyor",
        "Robotik Turnuvası Gönüllü Çağrısı",
        "Film Gecesi: Teknoloji Temalı Seçki",
        "Doğa Yürüyüşü ve Kamp Etkinliği",
    ],
    "ADMIN_NOTICE": [
        "Ders Kayıt Yenileme Tarihleri",
        "Bahar Dönemi Harç Ödemeleri",
        "Resmi Tatil Nedeniyle Kampüs Kapalı",
        "Yemekhane Menüsü ve Kart Yenileme",
        "Transkript Talebi İçin Yeni Sistem",
        "Öğrenci Kimlik Kartı Yenileme",
        "Ders Ekle-Bırak Haftası",
        "Barınma Başvurusu Sonuçları",
        "Kütüphane Çalışma Saatleri Güncellendi",
        "Kayıt Dondurma Başvuru Süreci",
    ],
    "NOISE_PROMO": [
        "Bu Hafta Sonu: %40 İndirim!",
        "Kargo Bedava Fırsatını Kaçırma",
        "Yeni Sezon Koleksiyonu Yayında",
        "Abonelik İçerik Bülteni - Aralık",
        "Sosyal Medyada Bizi Takip Et",
        "Kahve Zinciri Kampanyası Öğrencilere Özel",
        "Haftanın En Çok Satan 10 Ürünü",
        "Webinar Kaydınız Hazır - İzleyin",
        "Anket: Deneyimini Değerlendir, Puan Kazan",
        "Uygulama Bildirimi: Yeni Özellikler",
    ],
}

OPENERS = {
    "EXAM_GRADES": [
        "Değerli öğrenciler, BIL 201 dersinin vize sınavı için aşağıdaki bilgilere dikkat etmeniz gerekmektedir.",
        "Öğrenci işleri duyurusudur: MAT 102 final sınavı ile ilgili güncel bilgiler aşağıdadır.",
        "OBS sisteminde not girişleri tamamlanmış olup öğrencilerimizin kontrolüne açılmıştır.",
        "Mazeret sınavı başvuruları değerlendirilmiş ve sonuçlar ilan edilmiştir.",
        "Sınav takviminde yapılan son güncelleme hakkında bilgilendirme yapmak isteriz.",
        "Quiz sonuçları sisteme yüklenmiştir; itirazlar için süre kısıtlıdır.",
        "Bütünleme sınavına girecek öğrencilerin listesi kesinleşmiştir.",
        "Harf notları ilan edilmiş olup itiraz süreci 5 iş günü sürecektir.",
    ],
    "ASSIGNMENT": [
        "Merhaba sınıf, COM 210 ikinci ödevi için teslim planında değişiklik yapılmıştır.",
        "Duyuru: laboratuvar raporu ile ilgili format ve teslim kuralları aşağıdadır.",
        "Dönem projesi kapsamında ara teslim beklentilerimizi paylaşıyoruz.",
        "Ödev değerlendirme kriterleri öğrencilerle paylaşılmıştır.",
        "GitHub Classroom üzerinden yeni ödev repoları açılmıştır.",
        "Takım projeniz için sunum takvimi netleşmiştir.",
        "Mini proje için kullanacağınız veri seti erişime açılmıştır.",
        "Bitirme projesi ara raporunuzla ilgili geri bildirim yazılmıştır.",
    ],
    "CAREER_INTERNSHIP": [
        "Kariyer Merkezi'nden duyuru: yeni staj ve kariyer fırsatları sizi bekliyor.",
        "Yaz stajı için başvurular bu dönem erken tarihte kapanacaktır.",
        "Burs programı kapsamında başvuru koşulları güncellenmiştir.",
        "Şirketlerin staj ilanları portal üzerinden yayınlanmaya başlamıştır.",
        "Mezunlarla mentorluk programına başvurular açılmıştır.",
        "Kariyer fuarına katılacak şirketlerin listesi açıklanmıştır.",
        "CV ve mülakat hazırlığı için ücretsiz atölye düzenliyoruz.",
        "Yurt dışı yaz okulu ve burs fırsatları hakkında bilgilendirme yapıyoruz.",
    ],
    "CLUB_EVENT": [
        "Bilişim Kulübü olarak bu dönemin ilk büyük etkinliğini duyurmaktan mutluyuz.",
        "Yapay Zeka Topluluğu sizi yeni dönem seminerlerine davet ediyor.",
        "Bu hafta kampüste gerçekleşecek etkinliklerin programı aşağıdadır.",
        "Sevgili öğrenci arkadaşlar, kulüp faaliyetlerimize katılımınızı bekliyoruz.",
        "Robotik ekibi olarak turnuvaya gönüllü arıyoruz.",
        "Müzik Kulübü konser sezonunu açıyor.",
        "Genel kurulumuzu duyurmak isteriz; tüm üyeler davetlidir.",
        "Atölye kontenjanı sınırlıdır, kayıt linki aşağıda yer alıyor.",
    ],
    "ADMIN_NOTICE": [
        "Öğrenci İşleri Daire Başkanlığı'ndan duyuru: kayıt işlemlerinizle ilgili önemli bilgiler aşağıdadır.",
        "Rektörlükten yapılan açıklamaya göre kampüs hizmetlerinde düzenleme yapılmıştır.",
        "Kayıt yenileme işlemleri hakkında güncel takvim paylaşılmıştır.",
        "Öğrencilerimizin dikkatine: mali yükümlülükler ve ders seçimi süreciyle ilgili duyuru.",
        "Kütüphane ve çalışma alanlarıyla ilgili yeni uygulama başlatılmıştır.",
        "Yurt ve barınma başvuruları sonuçlanmıştır.",
        "Resmi tatil nedeniyle idari birimlerin çalışma saatleri değişmiştir.",
        "Yemekhane kart yenileme işlemleri için son tarih yaklaşmaktadır.",
    ],
    "NOISE_PROMO": [
        "Merhaba! Bu haftanın fırsatları seni bekliyor.",
        "Kaçırılmayacak fırsat: sezonun en büyük indirimi başladı.",
        "Bu haftanın bülteni: ilgini çekebilecek yeni içerikler.",
        "Sizi özledik, yeni koleksiyonumuzu ilk gören sen ol.",
        "Öğrenci dostu kampanyalarımız devam ediyor.",
        "Webinar kaydın hazır; istediğin zaman izleyebilirsin.",
        "Deneyimini paylaş, puan kazan.",
        "Aboneliğinle ilgili bir güncelleme var.",
    ],
}

MIDDLES = {
    "EXAM_GRADES": [
        "14 Ocak Salı günü saat 10.00'da Mühendislik Fakültesi A-201 salonunda yapılacaktır; sınav süresi 90 dakikadır.",
        "sonuçlar OBS > Notlar ekranından görüntülenebilir; itirazlar 5 iş günü içinde Öğrenci İşleri'ne yapılmalıdır.",
        "bütünleme listesi kesinleşmiş olup sınav programı ekte paylaşılmıştır; listeyi kontrol etmeyi unutmayın.",
        "salon değişikliği nedeniyle sınav B-105'te yapılacaktır; girişler öğrenci kimlik kartıyla olacaktır.",
        "not girişleri tamamlanmış olup transkriptlerde geçici olarak görülebilir; harf notu itirazı için form doldurulmalıdır.",
        "mazeret belgesi olanlar için yeni sınav tarihi 22 Ocak olarak belirlenmiştir.",
        "sınav takvimindeki güncelleme tüm dönem programına yansıtılmıştır; eski takvimi kullanmayınız.",
        "quiz notu final notunun %10'unu etkilemektedir; eksik quizler için telafi sınavı yapılmayacaktır.",
    ],
    "ASSIGNMENT": [
        "teslim tarihi 20 Aralık Cuma 23.59'a kadar uzatılmıştır; geç teslimlerde her gün %10 kesinti uygulanır.",
        "GitHub Classroom üzerinden açılan repoya yüklenecek; README ve test dosyaları zorunludur.",
        "rapor şablonu ekte yer alıyor; en fazla 10 sayfa ve IEEE formatında olmalıdır.",
        "sunumlar 18 Aralık haftası laboratuvar saatinde yapılacak; takvim ekte paylaşılmıştır.",
        "kod tekrarı ve test kapsamı değerlendirmenin %40'ını oluşturur; kopya kabul edilmez.",
        "veri seti ders panosunda; notebook içinde her adımı açıklayan hücreler bekleniyor.",
        "ara rapor geri bildirimi sisteme yazılmıştır; final tesliminde bu notları kapatmanız beklenir.",
        "takım üyeleri için katkı formu da teslim paketine eklenecektir.",
    ],
    "CAREER_INTERNSHIP": [
        "başvurular 2 Şubat'tan itibaren portal üzerinden alınacaktır; sigorta evrakları staj başlangıcından önce tamamlanmalıdır.",
        "fuar 12 Mart'ta Mühendislik fuaye alanında yapılacak; 50 şirket ve CV kliniği yer alıyor.",
        "başvuru formu ve transkript ile 31 Aralık'a kadar Kariyer Merkezi'ne iletilmelidir.",
        "mülakat simülasyonu ve CV değerlendirmesi ücretsiz olarak sunulmaktadır; randevu ile katılım sağlanır.",
        "burs miktarı dönem başına açıklanacak olup bitirme projesi olanlara öncelik verilir.",
        "şirket yetkilileriyle tanışma oturumu etkinlik sonunda yapılacaktır; CV'lerinizi basılı getirin.",
        "staj süresi en az 20 iş günü olmalı ve danışman onayı ile belgelenmelidir.",
        "portal başvuru formunda tercih sıralaması yapılabilir; ilk tercih sonuçları Mart'ta açıklanır.",
    ],
    "CLUB_EVENT": [
        "36 saatlik hackathon 21-22 Aralık'ta Teknokent A Blok'ta yapılacak; takımlar 2-4 kişi olabilir ve kayıt formu bio.link/uni-hack adresindedir.",
        "seminer 18 Aralık Perşembe 17.30'da Konferans Salonu'nda; katılım ücretsiz ve sertifika verilecektir.",
        "atölye için laptop getirmeniz yeterli; kontenjan 30 kişi ile sınırlıdır.",
        "canlı müzik 20.00'de başlayacak; giriş öğrenci kartıyla yapılacaktır.",
        "gönüllü olmak isteyenler 15 Aralık'a kadar formu doldurabilir; katılım belgesi verilir.",
        "yarışma ödülleri sponsorlar tarafından sağlanmaktadır; birinci takım 10.000 TL ödül alacak.",
        "genel kurulda yeni yönetim seçilecek ve dönem planı oylanacaktır.",
        "etkinlik dili Türkçe olup kayıt sırasında yaka kartı verilecektir.",
    ],
    "ADMIN_NOTICE": [
        "13-17 Ocak tarihleri arasında OBS üzerinden yapılacaktır; mali yükümlülükler tamamlanmadan ders seçimi aktif olmayacaktır.",
        "harç ödemeleri banka ATM veya online sistemden 10 Ocak'a kadar gerçekleştirilebilir; gecikenlerde ders kaydı bloke olur.",
        "23 Aralık tarihinde idari birimler kapalı olacak; kütüphane 24 saat açık kalacaktır.",
        "kimlik kartı yenileme için bir fotoğraf ve öğrenci belgesi gerekmektedir; kart ofisi 09.00-16.00 arası hizmet verir.",
        "ders ekle-bırak haftası 20-24 Ocak olup danışman onayı zorunludur.",
        "barınma sonuçları sisteme işlenmiştir; itirazlar 7 gün içinde yapılabilir.",
        "transkript talepleri artık e-Devlet üzerinden alınacaktır; basılı belge talep edilmez.",
        "yemekhane kart bakiyesi yükleme kioskları yeni dönemde yalnızca kredi kartı kabul edecektir.",
    ],
    "NOISE_PROMO": [
        "tüm ürünlerde %40 indirim bu hafta sonu sadece; kod: HAFTA40.",
        "aboneliğinizden çıkmak için bu e-postanın altındaki bağlantıyı kullanabilirsiniz.",
        "yeni koleksiyonumuzu ilk gören siz olun; 150 TL üzeri ücretsiz kargo.",
        "sosyal medya hesaplarımızdan kampanyaları takip edin, sürpriz hediyeler var.",
        "anketi tamamlayanlara 50 puan; puanlar bir sonraki alışverişte geçerlidir.",
        "uygulamamızın yeni sürümüyle bildirimleri kişiselleştirebilirsiniz.",
        "webinar kaydını izlemek için sihirbaz bağlantısına tıklayın.",
        "siparişiniz kargoya verildi; takip numarasıyla durumu görebilirsiniz.",
    ],
}

CLOSERS = {
    "EXAM_GRADES": [
        "Başarılar dileriz. Sınavlar ve Notlar Koordinatörlüğü",
        "Sorularınız için ogrenciisleri@uni.edu.tr adresine yazabilirsiniz.",
        "Mazeret belgesi olmayan öğrenciler sınava alınmayacaktır.",
        "İyi çalışmalar, Öğrenci İşleri Daire Başkanlığı",
    ],
    "ASSIGNMENT": [
        "Kolay gelsin, Arş. Gör. Ayşe Demir",
        "Sorular için ders forumunu kullanabilirsiniz.",
        "Değerlendirme kriterleri ekte; başarılar.",
        "Teslim edenlerin listesi sisteme işlenecektir.",
    ],
    "CAREER_INTERNSHIP": [
        "Kariyer Merkezi",
        "Detaylar kariyer.uni.edu.tr adresinde.",
        "Başvurular sınırlı kontenjanlıdır.",
        "Program tüm öğrencilere açıktır.",
    ],
    "CLUB_EVENT": [
        "Görüşmek üzere!",
        "Kayıt için QR kodu okutabilirsiniz.",
        "Herkes davetlidir.",
        "Sorular için kulüp e-posta adresimize yazın.",
    ],
    "ADMIN_NOTICE": [
        "Bilgilerinize sunulur.",
        "Detaylar için ogrenciisleri.uni.edu.tr adresine bakınız.",
        "Mağduriyet yaşamamanız için son güne bırakmayınız.",
        "Resmi evrak niteliğindedir.",
    ],
    "NOISE_PROMO": [
        "İyi alışverişler!",
        "Bu e-posta pazarlama amaçlı gönderilmiştir; abonelikten çıkabilirsiniz.",
        "Sevgiler, marka ekibi",
        "Fırsatları kaçırmamak için bildirimleri açın.",
    ],
}


# Eğitime hiç girmeyen, elle yazılmış değerlendirme seti (dürüst genelleme ölçümü)
GOLD = [
    ("EXAM_GRADES", "CENG 305 Final Notları Açıklandı", "Final sınav notları sisteme işlendi; harf notlarına itiraz için son gün 26 Ocak. Bütünleme sınavı 30 Ocak'ta yapılacaktır."),
    ("EXAM_GRADES", "Mazeret Sınavı Yer ve Saat Bilgisi", "Mazeret belgenizi onayladık. Sınavınız 19 Ocak saat 14.00, Edebiyat Fakültesi C-12. Kimliğinizi getirin."),
    ("EXAM_GRADES", "Quiz 4 Telafi Duyurusu", "Kaçırdığınız quiz için telafi sınavı yapılmayacak; en düşük quiz notunuz ortalamadan düşülecek."),
    ("ASSIGNMENT", "Dönem Projesi Son Teslim", "Proje teslimi 9 Ocak 17.00'de kapanıyor. Zip dosyası, rapor ve sunum PDF'i tek pakette olsun."),
    ("ASSIGNMENT", "Lab Ödevi Çözümleri", "Üçüncü laboratuvar ödevinin örnek çözümü derste işlenecek; kendi kodunuzla karşılaştırmanız önerilir."),
    ("ASSIGNMENT", "Haftalık Kod İncelemesi", "Bu hafta pull request'lerinizi birlikte inceleyeceğiz. Ödev repo'suna issue açmayı unutmayın."),
    ("CAREER_INTERNSHIP", "Yaz Stajı Mülakat Daveti", "Başvurunuz değerlendirildi; 8 Ocak saat 11.00'de online mülakata davetlisiniz. Link ektedir."),
    ("CAREER_INTERNSHIP", "Kariyer Fuarı Stant Listesi", "Fuar yarın 10.00-17.00 arası Spor Salonu'nda. CV'nizi yazdırın; 50+ şirket ve staj kontenjanı var."),
    ("CAREER_INTERNSHIP", "Burs Sonuçları Sorgulama", "Burs başvurunuzun durumu portalda yayınlandı. Kazananların banka bilgilerini 10 gün içinde girmesi gerekiyor."),
    ("CLUB_EVENT", "Hackathon Takım Eşleştirme", "Hackathon'a tek başına kayıt olanlar için takım eşleştirme oturumu 15 Aralık 18.00'de kulüp odasında."),
    ("CLUB_EVENT", "Seminer: Dil Modellerine Giriş", "Seminer çarşamba 16.00, Konferans Salonu. Katılım belgesi için kayıt formunu doldurun."),
    ("CLUB_EVENT", "Konser Biletleri Tükendi", "Kampüs konserinin biletleri tükendi; iade edilen biletler sosyal medya hesabımızdan duyurulacak."),
    ("ADMIN_NOTICE", "Kayıt Dondurma Son Hatırlatma", "Kayıt dondurma dilekçeleri 16 Ocak'a kadar Öğrenci İşleri'ne verilmeli; harç iadesi için dilekçe şart."),
    ("ADMIN_NOTICE", "Yeni Kütüphane Sistemi", "Kütüphane katalog sistemi yenilendi; eski rezervasyonlar taşınmadı, yeni rezervasyon yapmanız gerekecek."),
    ("ADMIN_NOTICE", "Kampüs Ulaşım Saatleri", "Sömestr tatilinde ring servis saatleri değişti. Yeni tarife ulaşım sayfasında yayınlandı."),
    ("NOISE_PROMO", "Sana Özel %25 Kupon", "Sepetindeki ürünler hâlâ seni bekliyor! Bu e-postaya özel %25 indirim 48 saat geçerli."),
    ("NOISE_PROMO", "Haftalık Bülten: En İyi 10 İçerik", "Bu hafta en çok okunan içerikleri derledik. İlgini çeken başlıklara göz at."),
    ("NOISE_PROMO", "Anket Daveti: 2 Dakikada Görüşünü Al", "Uygulama deneyimini 2 dakikalık anketle değerlendir, 100 puan kazan."),
]


def build_corpus(samples_per_category=72, seed=42):
    rng = random.Random(seed)
    rows = []
    for category in CATEGORIES:
        seen = set()
        attempts = 0
        while len(seen) < samples_per_category and attempts < samples_per_category * 50:
            attempts += 1
            subject = rng.choice(SUBJECTS[category])
            body = " ".join(
                [
                    rng.choice(OPENERS[category]),
                    rng.choice(MIDDLES[category]),
                    rng.choice(CLOSERS[category]),
                ]
            )
            text = (
                f"Konu: {subject}\n"
                f"Gönderen: {rng.choice(SENDERS[category])}\n\n"
                f"{body}"
            )
            if text in seen:
                continue
            seen.add(text)
            rows.append({"text": text, "label": category})
    rng.shuffle(rows)
    return rows


def _logistic_regression():
    from sklearn.linear_model import LogisticRegression

    try:
        return LogisticRegression(max_iter=2000, alpha=0.5)
    except TypeError:  # eski scikit-learn
        return LogisticRegression(max_iter=2000, C=2.0)


def main():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, classification_report, f1_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import FeatureUnion, Pipeline
    import joblib

    rows = build_corpus()
    texts = [r["text"] for r in rows]
    labels = [r["label"] for r in rows]

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42
    )

    pipeline = Pipeline(
        [
            (
                "tfidf",
                FeatureUnion(
                    [
                        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
                            ),
                        ),
                    ]
                ),
            ),
            # sklearn 1.10: alpha = 1/C (C=2 -> alpha=0.5); eski sürümler için C
            ("clf", _logistic_regression()),
        ]
    )
    pipeline.fit(x_train, y_train)
    predictions = pipeline.predict(x_test)

    macro_f1 = f1_score(y_test, predictions, average="macro")
    accuracy = accuracy_score(y_test, predictions)
    per_class = classification_report(y_test, predictions, output_dict=True, zero_division=0)

    # Eğitime girmeyen elle yazılmış sette dürüst genelleme ölçümü
    gold_texts = [f"Konu: {s}\n\n{b}" for _label, s, b in GOLD]
    gold_labels = [label for label, _s, _b in GOLD]
    gold_predictions = pipeline.predict(gold_texts)
    gold_macro_f1 = f1_score(gold_labels, gold_predictions, average="macro")
    gold_accuracy = accuracy_score(gold_labels, gold_predictions)

    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, ARTIFACT_PATH)

    metrics = {
        "dataset": "sentetik üniversite gelen kutusu külliyatı (ml/train_student_inbox.py)",
        "categories": CATEGORIES,
        "total_samples": len(rows),
        "samples_per_category": len(rows) // len(CATEGORIES),
        "train_size": len(x_train),
        "test_size": len(x_test),
        "split": "80/20 stratified, random_state=42",
        "accuracy": round(float(accuracy), 4),
        "macro_f1": round(float(macro_f1), 4),
        "per_class_f1": {
            code: round(float(per_class[code]["f1-score"]), 4) for code in CATEGORIES
        },
        "gold_eval": {
            "description": "Eğitime girmeyen, elle yazılmış 18 e-posta (kategori başına 3)",
            "size": len(GOLD),
            "accuracy": round(float(gold_accuracy), 4),
            "macro_f1": round(float(gold_macro_f1), 4),
        },
        "artifact": str(ARTIFACT_PATH.relative_to(ROOT)),
        "artifact_bytes": ARTIFACT_PATH.stat().st_size,
        "note": (
            "Külliyat sentetiktir; test bölmesi aynı dağılımdan geldiği için skor "
            "iyimserdir. Gerçek üniversite postalarıyla yeniden değerlendirilmelidir."
        ),
    }
    METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Eğitim: {len(x_train)} · Test: {len(x_test)} · Toplam: {len(rows)}")
    print(f"Doğruluk: {accuracy:.4f} · Makro-F1: {macro_f1:.4f}")
    for code in CATEGORIES:
        print(f"  {code:18s} F1={per_class[code]['f1-score']:.3f}")
    print(f"Altın set (elle yazılmış, eğitime girmedi): doğruluk {gold_accuracy:.4f} · Makro-F1 {gold_macro_f1:.4f}")
    print(f"Artifact: {ARTIFACT_PATH} ({metrics['artifact_bytes']} bayt)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
