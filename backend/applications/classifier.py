"""Kural tabanlı sınıflandırma adapter'ı (Adapter-1).

Interface: ``classify(text) -> (kategori, guven_skori)``

Kategori bulunamazsa ``("", 0.0)`` döner; bu, başvurunun
"Sınıflandırılmamış" kuyruğuna düşmesi demektir.
Adapter-2 (Hugging Face) aynı interface'i koruyarak bu modülün
yerine geçecek şekilde tasarlanmıştır (bkz. ml/README.md).
"""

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


def _normalize(text: str) -> str:
    # Türkçe-duyarlı küçük harf: İ->i, I->ı (aksi halde 'İ'.lower() bozulur)
    return (
        (text or "")
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )


def classify(text: str):
    """Metni kategoriye sınıflandırır. (kategori, güven) döner.

    Güven: en yüksek skorlu kategorinin, eşleşen toplam ağırlıktaki payı.
    Hiç anahtar kelime eşleşmezse ("", 0.0).
    """
    normalized = _normalize(text)
    if not normalized.strip():
        return UNCLASSIFIED, 0.0

    scores = {}
    for category, keywords in _TOKEN_MAP.items():
        score = 0
        for keyword in keywords:
            if _normalize(keyword) in normalized:
                score += 1
        if score:
            scores[category] = score

    if not scores:
        return UNCLASSIFIED, 0.0

    total = sum(scores.values())
    best_category = max(scores, key=scores.get)
    confidence = round(scores[best_category] / total, 3) if total else 0.0
    # Tek eşleşmede bile aşırı özgüvenden kaçın: 0.95 tavanı
    confidence = min(confidence, 0.95)
    return best_category, confidence
