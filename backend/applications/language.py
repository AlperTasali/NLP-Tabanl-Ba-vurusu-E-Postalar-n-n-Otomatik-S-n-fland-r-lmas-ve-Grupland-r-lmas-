"""Basit dil tespiti (TR/EN) — adapter yönlendirmesi için.

Yazılım CV'leri iki dilde de teknik terimler taşıdığı için tespit
Türkçe'ye özgü karakterler + durak kelimeler üzerinden skorlanır.
"""

_TR_CHARS = set("şğışöçİŞĞ")
_TR_STOPWORDS = {
    "ve", "bir", "için", "ile", "deneyim", "deneyimi", "geliştirme", "yazılım",
    "ekip", "çalışma", "yıl", "yıllık", "merhaba", "başvuru", "pozisyonunda",
    "sistemleri", "veritabanı", "kullanıcı", "proje", "projeleri", "üzerinde",
}
_EN_STOPWORDS = {
    "the", "and", "with", "for", "experience", "developer", "development",
    "software", "years", "team", "worked", "strong", "using", "including",
}


def detect_language(text: str) -> str:
    """'tr' veya 'en' döner. Belirsizlikte 'en' (eğitim dili) teknik terim ağırlığı nedeniyle."""
    if not text:
        return "en"
    lowered = (
        text.replace("İ", "i").replace("I", "ı").lower()
    )
    tr_char_count = sum(1 for ch in text if ch in _TR_CHARS)
    tokens = set(lowered.replace(".", " ").replace(",", " ").split())
    tr_hits = len(tokens & _TR_STOPWORDS)
    en_hits = len(tokens & _EN_STOPWORDS)

    tr_score = tr_char_count * 2 + tr_hits * 3
    en_score = en_hits * 3
    return "tr" if tr_score > en_score else "en"
