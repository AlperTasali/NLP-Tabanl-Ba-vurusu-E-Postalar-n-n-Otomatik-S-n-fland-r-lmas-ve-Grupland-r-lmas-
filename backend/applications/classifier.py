"""Kural tabanlı sınıflandırma adapter'ı (Adapter-1).

Interface: ``classify(text) -> (kategori, guven_skori, gerekce)``

``gerekce``: en yüksek skorlu kategoriye eşleşen anahtar kelimeler
(aciklanabilirlik için; bkz. docs/analiz-ve-plan.md G4).
Kategori bulunamazsa ``("", 0.0, [])`` döner; bu, başvurunun
"Sınıflandırılmamış" kuyruğuna düşmesi demektir.
Adapter-2 (Hugging Face) aynı interface'i korur; ``CLASSIFIER_ADAPTER=hf``
ortam değişkeniyle seçilir, başarısızsa sessizce bu kural tabanlı
adapter'a düşülür (bkz. ml/README.md, ml/ADAPTER2_RAPORU.md).
"""

import os

_TOKEN_MAP = {
    "Frontend Developer": [
        "frontend", "front-end", "react", "angular", "vue", "svelte",
        "javascript", "typescript", "css", "html", "kullanıcı arayüzü",
        "arayüz geliştirme", "ui geliştirme", "web tasarım",
    ],
    "Backend Developer": [
        "backend", "back-end", "sunucu", "api geliştirme", "django",
        "flask", "fastapi", "node.js", "veritabanı geliştirme",
        "microservice", "mikroservis",
    ],
    "Data Scientist": [
        "data scientist", "veri bilimci", "veri bilimi", "machine learning",
        "makine öğrenmesi", "yapay zeka", "nlp", "python ile veri",
        "pandas", "istatistik",
    ],
    "Network Engineer": [
        "network", "ağ mühendisi", "network engineer", "tcp/ip", "routing",
        "switching", "firewall", "sistem ve ağ", "networking",
    ],
}

UNCLASSIFIED = ""

# Model kartı (ml-info ucu ve işlem günlüğü sayfası bunu gösterir)
MODEL_INFO = {
    "adapter": "Adapter-1",
    "name": "Kural tabanlı anahtar-kelime sınıflandırıcı",
    "version": "1.0",
    "type": "Kural tabanlı (anahtar kelime ağırlıkları)",
    "description": (
        "Konu + gövde + CV ek metni, her kategori için tanımlı anahtar "
        "kelimelerle puanlanır; en yüksek puanlı kategori seçilir, güven "
        "skoru en iyi kategorinin toplam eşleşmedeki payıdır (tavan %95). "
        "Eşleşme yoksa başvuru Sınıflandırılmamış kuyruğuna düşer."
    ),
    "categories": list(_TOKEN_MAP.keys()),
}


def _normalize(text: str) -> str:
    # Türkçe-duyarlı küçük harf: İ->i, I->ı (aksi halde 'İ'.lower() bozulur)
    return (
        (text or "")
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )


def classify(text: str):
    """Metni kategoriye sınıflandırır. (kategori, güven, gerekçe) döner.

    ``CLASSIFIER_ADAPTER=hf`` ise HF adapter'ı denenir; herhangi bir
    hata (bağımlılık/model yokluğu dahil) kural tabanlı yola düşürür.
    """
    if os.environ.get("CLASSIFIER_ADAPTER", "").lower() == "hf":
        try:
            from .classifier_hf import classify_hf

            return classify_hf(text)
        except Exception:
            pass
    return _classify_rules(text)


def _classify_rules(text: str):
    """Kural tabanlı sınıflandırma (Adapter-1).

    Güven: en yüksek skorlu kategorinin, eşleşen toplam ağırlıktaki payı.
    Hiç anahtar kelime eşleşmezse ("", 0.0, []).
    """
    normalized = _normalize(text)
    if not normalized.strip():
        return UNCLASSIFIED, 0.0, []

    scores = {}
    matched = {}
    for category, keywords in _TOKEN_MAP.items():
        hits = [kw for kw in keywords if _normalize(kw) in normalized]
        if hits:
            scores[category] = len(hits)
            matched[category] = hits

    if not scores:
        return UNCLASSIFIED, 0.0, []

    total = sum(scores.values())
    best_category = max(scores, key=scores.get)
    confidence = round(scores[best_category] / total, 3) if total else 0.0
    # Tek eşleşmede bile aşırı özgüvenden kaçın: 0.95 tavanı
    confidence = min(confidence, 0.95)
    return best_category, confidence, matched[best_category]
