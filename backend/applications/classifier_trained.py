"""Adapter-3: Gerçek veri setiyle eğitilmiş TF-IDF + Logistic Regression.

Model, ``ml/evaluate_real.py`` ile lang-uk iş ilanları veri setinin
eşlenmiş alt kümesinde eğitilir ve ``ml/artifacts/tfidf_adapter3.joblib``
olarak saklanır. Artifact yoksa veya scikit-learn kurulu değilse
ImportError/FileNotFoundError fırlatılır; çağıran kural tabanlı
Adapter-1'e düşer.
"""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_pipeline = None


def artifact_path() -> Path:
    env_path = os.environ.get("CLASSIFIER_ARTIFACT")
    if env_path:
        return Path(env_path)
    backend_dir = Path(__file__).resolve().parents[1]
    candidates = [
        backend_dir / "ml_artifacts" / "tfidf_adapter3.joblib",
        _REPO_ROOT / "backend" / "ml_artifacts" / "tfidf_adapter3.joblib",
        _REPO_ROOT / "ml" / "artifacts" / "tfidf_adapter3.joblib",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def _load_pipeline():
    global _pipeline
    if _pipeline is None:
        import joblib

        path = artifact_path()
        if not path.exists():
            raise FileNotFoundError(f"Model artifact bulunamadı: {path}")
        _pipeline = joblib.load(path)
    return _pipeline


def top_matches_trained(text: str, count: int = 3):
    """En yüksek olasılıklı ``count`` kategori: [{category, score}]."""
    if not (text or "").strip():
        return []
    pipeline = _load_pipeline()
    proba = pipeline.predict_proba([text])[0]
    classes = list(pipeline.classes_)
    pairs = sorted(zip(classes, proba), key=lambda pair: pair[1], reverse=True)
    return [
        {"category": str(label), "score": round(float(score), 3)}
        for label, score in pairs[:count]
    ]


def classify_trained(text: str):
    """(kategori, güven, gerekçe[]) — gerekçe en etkili TF-IDF terimleridir."""
    if not (text or "").strip():
        return "", 0.0, []

    pipeline = _load_pipeline()
    proba = pipeline.predict_proba([text])[0]
    classes = list(pipeline.classes_)
    best_idx = int(proba.argmax())
    label = classes[best_idx]
    confidence = round(min(float(proba[best_idx]), 0.99), 3)

    # Düşük güvende zorlama yok: sınıflandırılmamış kuyruğuna düşer
    threshold = float(os.environ.get("CLASSIFIER_TRAINED_THRESHOLD", "0.35"))
    if confidence < threshold:
        return "", confidence, []

    reasons = []
    try:
        vector = pipeline.named_steps["tfidf"].transform([text])
        coef = pipeline.named_steps["clf"].coef_
        feature_names = pipeline.named_steps["tfidf"].get_feature_names_out()
        contributions = coef[best_idx] * vector.toarray()[0]
        top_idx = contributions.argsort()[::-1][:5]
        reasons = [
            str(feature_names[i]) for i in top_idx if contributions[i] > 0
        ]
    except Exception:
        reasons = []

    return label, confidence, reasons
