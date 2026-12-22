"""Adapter-6: Özel çalışma alanı için hibrit sınıflandırıcı.

Akış (her adım gerekçesiyle):
1. Kullanıcı kuralları: kategori anahtar kelimeleri ve gönderen kalıpları.
2. Kural yetmezse TF-IDF benzerliği: kategori açıklamaları + anahtar
   kelimeler + "sürükle, öğrensin" geri bildirim örnekleri.
3. Güven eşiği (WorkspaceSettings.confidence_threshold) altı → sınıflandırılmamış.

Model, geri bildirim sayısı değiştiğinde milisaniyeler içinde yeniden
kurulur (küçük veri, bellek içi önbellek).
"""

from functools import lru_cache

from .models import CategoryFeedback, WorkspaceCategory, WorkspaceSettings

DEFAULT_THRESHOLD = 0.35


def _normalize(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _settings(company):
    if company is None:
        return None
    settings, _ = WorkspaceSettings.objects.get_or_create(company=company)
    return settings


def _categories(company):
    return list(
        WorkspaceCategory.objects.filter(company=company, is_active=True).order_by(
            "position", "id"
        )
    )


def _feedback_rows(company):
    return list(
        CategoryFeedback.objects.filter(company=company).values_list(
            "category_code", "text"
        )
    )


def _build_model(company, categories, feedback_rows):
    """TF-IDF + en yakın merkez (centroid) modelini kurar."""
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer

    documents = []
    labels = []
    for category in categories:
        docs = [
            f"{category.label} {category.description}",
            " ".join(category.keywords or []),
        ]
        for code, text in feedback_rows:
            if code == category.code:
                docs.append(text)
        for doc in docs:
            if doc.strip():
                documents.append(doc)
                labels.append(category.code)

    if len(set(labels)) < 2 or not documents:
        return None

    vectorizer = TfidfVectorizer(
        lowercase=True, ngram_range=(1, 2), sublinear_tf=True, min_df=1
    )
    matrix = vectorizer.fit_transform(documents)

    centroids = {}
    for code in set(labels):
        indices = [i for i, label in enumerate(labels) if label == code]
        # sparse.mean() np.matrix döner; sklearn 1.10 bunu reddeder -> ndarray
        centroid = np.asarray(matrix[indices].mean(axis=0))
        centroids[code] = centroid

    return {"vectorizer": vectorizer, "centroids": centroids, "labels": labels}


_model_cache = {}


def _get_model(company, categories, feedback_rows):
    key = (
        company.id,
        len(categories),
        len(feedback_rows),
        tuple(sorted((c.code, len(c.keywords or [])) for c in categories)),
    )
    if key not in _model_cache:
        _model_cache[key] = _build_model(company, categories, feedback_rows)
        # Önbelleği sınırlı tut (kiracı başına birkaç sürüm yeter)
        if len(_model_cache) > 64:
            _model_cache.pop(next(iter(_model_cache)))
    return _model_cache[key]


def _rule_scores(categories, normalized_text):
    scores = {}
    reasons = {}
    for category in categories:
        keyword_hits = [
            kw for kw in (category.keywords or []) if _normalize(kw) in normalized_text
        ]
        sender_hits = [
            pattern
            for pattern in (category.sender_patterns or [])
            if _normalize(pattern) in normalized_text
        ]
        score = len(keyword_hits) + 2 * len(sender_hits)
        if score:
            scores[category.code] = score
            reasons[category.code] = keyword_hits + sender_hits
    return scores, reasons


def classify_custom(company, text: str):
    """(kategori_kodu, güven, gerekçe[]) döner; eşik altı → ('', güven, [])."""
    if not (text or "").strip():
        return "", 0.0, []

    categories = _categories(company)
    if not categories:
        return "", 0.0, []

    settings = _settings(company)
    threshold = (
        settings.confidence_threshold
        if settings is not None
        else DEFAULT_THRESHOLD
    )
    normalized = _normalize(text)

    # 1) Kullanıcı kuralları
    rule_scores, rule_reasons = _rule_scores(categories, normalized)
    if rule_scores:
        best = max(rule_scores, key=rule_scores.get)
        confidence = round(min(0.95, 0.6 + 0.1 * rule_scores[best]), 3)
        return best, confidence, rule_reasons[best]

    # 2) TF-IDF benzerliği (açıklamalar + geri bildirim)
    model = _get_model(company, categories, _feedback_rows(company))
    if model is None:
        return "", 0.0, []

    from sklearn.metrics.pairwise import cosine_similarity

    vector = model["vectorizer"].transform([text])
    scores = {
        code: float(cosine_similarity(vector, centroid).ravel()[0])
        for code, centroid in model["centroids"].items()
    }
    best = max(scores, key=scores.get)
    confidence = round(min(scores[best], 0.99), 3)
    if confidence < threshold:
        return "", confidence, []

    # Gerekçe: sorguya en çok katkı veren terimler
    reasons = []
    try:
        feature_names = model["vectorizer"].get_feature_names_out()
        row = vector.toarray()[0]
        top = row.argsort()[::-1][:4]
        reasons = [str(feature_names[i]) for i in top if row[i] > 0]
    except Exception:
        reasons = []
    return best, confidence, reasons


def top_matches_custom(company, text: str, count: int = 3):
    """Kural skorları + TF-IDF benzerliğini birleştirip ilk ``count`` adayı döner."""
    categories = _categories(company)
    if not categories or not (text or "").strip():
        return []
    normalized = _normalize(text)
    combined = {}
    rule_scores, _reasons = _rule_scores(categories, normalized)
    if rule_scores:
        total = sum(rule_scores.values()) or 1
        for code, score in rule_scores.items():
            combined[code] = 0.6 + 0.4 * (score / total)
    model = _get_model(company, categories, _feedback_rows(company))
    if model is not None:
        from sklearn.metrics.pairwise import cosine_similarity

        vector = model["vectorizer"].transform([text])
        for code, centroid in model["centroids"].items():
            similarity = float(cosine_similarity(vector, centroid).ravel()[0])
            combined[code] = max(combined.get(code, 0.0), round(similarity, 3))
    pairs = sorted(combined.items(), key=lambda pair: pair[1], reverse=True)[:count]
    return [
        {"category": code, "score": round(float(score), 3)}
        for code, score in pairs
    ]


def classify_custom_with_fallback(company, text: str):
    """Özel model hata verirse kural tabanlı sınıflandırmaya düşer."""
    from .classifier import _classify_rules

    try:
        return classify_custom(company, text)
    except Exception:
        return _classify_rules(text)
