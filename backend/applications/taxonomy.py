"""Merkezi taksonomi: çalışma alanı profili başına kategoriler.

Tek kaynak burasıdır. Profil başına kategori listesi
(code, label, description, color_key) sözlükleriyle döner.
``code`` değerleri EmailApplication.Category alanında saklanır.
"""

PROFILE_HR = "hr"
PROFILE_STUDENT = "student"

PROFILE_CHOICES = [
    (PROFILE_HR, "Yazılım İK"),
    (PROFILE_STUDENT, "Üniversite Gelen Kutusu"),
]

UNCLASSIFIED = {
    "code": "unclassified",
    "label": "Sınıflandırılmamış",
    "description": "Hiçbir kategoriye eşleşmeyen veya güveni düşük başvurular.",
    "color_key": "unclassified",
}


def _cat(code, label, description, color_key):
    return {
        "code": code,
        "label": label,
        "description": description,
        "color_key": color_key,
    }


HR_CATEGORIES = [
    _cat("Frontend Developer", "Frontend", "Arayüz, web önyüzü ve kullanıcı deneyimi ağırlıklı profil.", "frontend"),
    _cat("Backend Developer", "Backend", "API, sunucu tarafı, veritabanı ve iş mantığı ağırlıklı profil.", "backend"),
    _cat("Mobile Developer", "Mobil", "Android/iOS uygulama geliştirme ağırlıklı profil.", "mobile"),
    _cat("Data Scientist", "Data", "Veri analizi, istatistik ve makine öğrenmesi ağırlıklı profil.", "data"),
    _cat("DevOps Engineer", "DevOps", "Altyapı, dağıtım, konteyner ve otomasyon ağırlıklı profil.", "devops"),
    _cat("QA Engineer", "QA", "Test, otomasyon ve kalite güvence ağırlıklı profil.", "qa"),
    _cat("UI/UX Designer", "UI/UX", "Araştırma, prototip ve arayüz tasarımı ağırlıklı profil.", "uiux"),
    _cat("Network Engineer", "Network", "Ağ, sistem ve güvenlik altyapısı ağırlıklı profil.", "network"),
]

STUDENT_CATEGORIES = [
    _cat(
        "EXAM_GRADES",
        "Sınav & Notlar",
        "Vize, final, büt, OBS not girişi ve sınav takvimi bildirimleri.",
        "exam",
    ),
    _cat(
        "ASSIGNMENT",
        "Ödev & Proje",
        "Ödev duyurusu, teslim tarihi, laboratuvar ve proje raporu yazışmaları.",
        "assignment",
    ),
    _cat(
        "CAREER_INTERNSHIP",
        "Staj & Kariyer",
        "Staj ilanı, burs, kariyer fuarı, teknokent ve iş fırsatları.",
        "career",
    ),
    _cat(
        "CLUB_EVENT",
        "Kulüp & Etkinlik",
        "Öğrenci topluluğu, hackathon, seminer, atölye ve konser duyuruları.",
        "club",
    ),
    _cat(
        "ADMIN_NOTICE",
        "İdari Duyuru",
        "Rektörlük, öğrenci işleri, ders kaydı, harç, tatil ve yemekhane.",
        "admin",
    ),
    _cat(
        "NOISE_PROMO",
        "Bülten & Gürültü",
        "Reklam, kampanya, sosyal medya bildirimi ve otomatik bültenler.",
        "noise",
    ),
]

TAXONOMIES = {
    PROFILE_HR: HR_CATEGORIES,
    PROFILE_STUDENT: STUDENT_CATEGORIES,
}


def normalize_profile(profile) -> str:
    return PROFILE_STUDENT if profile == PROFILE_STUDENT else PROFILE_HR


def categories_for(profile) -> list:
    return TAXONOMIES[normalize_profile(profile)]


def category_codes(profile) -> set:
    return {c["code"] for c in categories_for(profile)}


def is_valid_category(profile, code, allow_unclassified=True) -> bool:
    """Kod aktif profilin taksonomisine (veya unclassified'a) ait mi?"""
    if not code:
        return True  # boş = sınıflandırılmamış
    if allow_unclassified and code == UNCLASSIFIED["code"]:
        return True
    return code in category_codes(profile)


def taxonomy_payload(profile) -> dict:
    profile = normalize_profile(profile)
    return {
        "profile": profile,
        "categories": categories_for(profile),
        "unclassified": UNCLASSIFIED,
    }
