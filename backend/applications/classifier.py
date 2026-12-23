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
    "Mobile Developer": [
        "android", "ios", "swift", "kotlin", "flutter", "react native",
        "mobil uygulama", "mobil geliştirme", "mobile developer",
    ],
    "DevOps Engineer": [
        "devops", "kubernetes", "docker", "aws", "azure", "ci/cd",
        "terraform", "ansible", "infrastructure", "site reliability",
    ],
    "QA Engineer": [
        "qa", "quality assurance", "test automation", "selenium", "cypress",
        "yazılım testi", "test mühendisi", "kalite güvence",
    ],
    "UI/UX Designer": [
        "ui/ux", "ux designer", "ui designer", "figma", "kullanıcı deneyimi",
        "arayüz tasarımı", "user experience", "prototyping", "wireframe",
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


def resolve_default_adapter() -> str:
    """Env ile açık seçim yoksa 'auto' (dil bazlı yönlendirme)."""
    env_value = os.environ.get("CLASSIFIER_ADAPTER", "").lower()
    if env_value in ("rules", "hf", "trained", "finetuned", "auto"):
        return env_value
    return "auto"


def _trained_available() -> bool:
    try:
        from .classifier_trained import artifact_path

        return artifact_path().exists()
    except Exception:
        return False


def _finetuned_available() -> bool:
    try:
        from .classifier_finetuned import finetuned_artifacts

        onnx_path, pytorch_path = finetuned_artifacts()
        return onnx_path.exists() or pytorch_path.exists()
    except Exception:
        return False


def routing_adapter_for(text: str) -> str:
    """Metin dili + artifact durumuna göre adapter seçer."""
    env_value = os.environ.get("CLASSIFIER_ADAPTER", "").lower()
    if env_value in ("rules", "hf", "trained", "finetuned"):
        return env_value
    from .language import detect_language

    if detect_language(text) == "en" and _finetuned_available():
        return "finetuned"
    if _trained_available():
        return "trained"
    return "rules"


ADAPTER_DISPLAY_NAMES = {
    "rules": "Adapter-1 (kural tabanlı)",
    "hf": "Adapter-2 (HF zero-shot)",
    "trained": "Adapter-3 (TF-IDF eğitilmiş)",
    "finetuned": "Adapter-4 (fine-tune DistilBERT)",
}


def adapter_name_for(text: str) -> str:
    return ADAPTER_DISPLAY_NAMES[routing_adapter_for(text)]


def adapter_label(text: str, profile: str = "hr") -> str:
    """Günlükte gösterilecek adapter adı (profile duyarlı)."""
    if profile == "student":
        from .classifier_student import STUDENT_ADAPTER_NAME

        return STUDENT_ADAPTER_NAME
    if profile == "custom":
        return "Adapter-6 (özel hibrit)"
    return adapter_name_for(text)


def classify(text: str, profile: str = "hr", company=None, sender: str = ""):
    """Metni kategoriye sınıflandırır. (kategori, güven, gerekçe) döner.

    ``profile="student"`` ise üniversite gelen kutusu modeli kullanılır
    (classifier_student); ``profile="hr"`` mevcut davranışı korur:
    yönlendirme env'e göre ya da dil bazlı otomatiktir
    (EN→finetuned (varsa), TR→trained, yoksa rules). Her adapter
    hatasında bir sonrakine, en sonda kurallara düşülür.
    """
    if profile == "student":
        from .classifier_student import classify_student_with_fallback

        return classify_student_with_fallback(text)

    if profile == "custom":
        from .classifier_custom import classify_custom_with_fallback

        return classify_custom_with_fallback(company, text, sender=sender)

    adapter = routing_adapter_for(text)
    if adapter == "hf":
        try:
            from .classifier_hf import classify_hf

            return classify_hf(text)
        except Exception:
            pass
    elif adapter == "trained":
        try:
            from .classifier_trained import classify_trained

            return classify_trained(text)
        except Exception:
            pass
    elif adapter == "finetuned":
        try:
            from .classifier_finetuned import classify_finetuned

            return classify_finetuned(text)
        except Exception:
            pass
        # Fine-tune düşerse eğitilmiş TF-IDF, o da yoksa kurallar
        try:
            from .classifier_trained import classify_trained

            return classify_trained(text)
        except Exception:
            pass
    return _classify_rules(text)


def top_matches(text: str, count: int = 3):
    """Yönlendirilen adapter'ın olasılık dağılımından en yakın ``count`` kategori.

    Kural tabanlı yolda normalize edilmiş anahtar-kelime skorları kullanılır.
    """
    adapter = routing_adapter_for(text)
    try:
        if adapter == "finetuned":
            from .classifier_finetuned import top_matches_finetuned

            matches = top_matches_finetuned(text, count)
            if matches:
                return matches
        if adapter in ("finetuned", "trained"):
            from .classifier_trained import top_matches_trained

            matches = top_matches_trained(text, count)
            if matches:
                return matches
    except Exception:
        pass
    return _top_matches_rules(text, count)


def _top_matches_rules(text: str, count: int = 3):
    normalized = _normalize(text)
    if not normalized.strip():
        return []
    scores = {}
    for category, keywords in _TOKEN_MAP.items():
        hits = sum(1 for kw in keywords if _normalize(kw) in normalized)
        if hits:
            scores[category] = hits
    if not scores:
        return []
    total = sum(scores.values())
    pairs = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
    return [
        {"category": category, "score": round(score / total, 3)}
        for category, score in pairs[:count]
    ]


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
