"""Profil ve Atölye şablonlarına özel başvuru durumu ön ayarları.

Her ön ayar ``(anahtar, etiket, ton)`` üçlülerinden oluşur. Tüm ön ayarlarda
ilk anahtar ``new`` olduğu için mevcut kartların yeni şablonlara geçişi
kayıpsız eşlenir; kullanıcı sonradan durumları serbestçe düzenleyebilir.
"""

STATUS_PRESETS = {
    "hr": (
        ("new", "Yeni", "info"),
        ("reviewed", "İncelendi", "neutral"),
        ("interview", "Mülakat", "warning"),
        ("accepted", "Kabul", "success"),
        ("rejected", "Ret", "danger"),
    ),
    "student": (
        ("new", "Yeni", "info"),
        ("read", "Okundu", "neutral"),
        ("important", "Önemli", "warning"),
        ("todo", "Yapılacak", "success"),
        ("archived", "Arşiv", "neutral"),
    ),
    "custom": (
        ("new", "Yeni", "info"),
        ("in_progress", "İşlemde", "warning"),
        ("pending", "Beklemede", "neutral"),
        ("done", "Tamamlandı", "success"),
        ("archived", "Arşiv", "neutral"),
    ),
    "freelancer": (
        ("new", "Yeni", "info"),
        ("negotiating", "Görüşülüyor", "warning"),
        ("quoted", "Teklif Verildi", "neutral"),
        ("won", "Onaylandı", "success"),
        ("done", "Tamamlandı", "neutral"),
    ),
    "ecommerce": (
        ("new", "Yeni", "info"),
        ("processing", "İşlemde", "warning"),
        ("shipped", "Kargoda", "neutral"),
        ("resolved", "Çözüldü", "success"),
        ("cancelled", "İptal", "danger"),
    ),
    "club": (
        ("new", "Yeni", "info"),
        ("planning", "Planlanıyor", "warning"),
        ("approved", "Onaylandı", "neutral"),
        ("announced", "Duyuruldu", "info"),
        ("done", "Tamamlandı", "success"),
    ),
    "github": (
        ("new", "Açık", "info"),
        ("triaged", "Etiketlendi", "neutral"),
        ("in_progress", "İnceleniyor", "warning"),
        ("resolved", "Çözüldü", "success"),
        ("closed", "Kapatıldı", "neutral"),
    ),
    "gaming": (
        ("new", "Yeni", "info"),
        ("reviewing", "İnceleniyor", "warning"),
        ("resolved", "Çözüldü", "success"),
        ("refund", "İade", "danger"),
        ("archived", "Arşiv", "neutral"),
    ),
    "campus": (
        ("new", "Yeni", "info"),
        ("read", "Okundu", "neutral"),
        ("important", "Önemli", "warning"),
        ("todo", "Yapılacak", "success"),
        ("archived", "Arşiv", "neutral"),
    ),
}

PROFILE_PRESET = {
    "hr": "hr",
    "student": "student",
    "custom": "custom",
}

LEGACY_HR_SIGNATURE = tuple(STATUS_PRESETS["hr"])
