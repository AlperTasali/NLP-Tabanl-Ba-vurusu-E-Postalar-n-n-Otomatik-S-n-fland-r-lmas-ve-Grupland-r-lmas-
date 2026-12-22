"""Adapter-5: Üniversite gelen kutusu sınıflandırıcısı (TF-IDF + Logistic Regression).

Model, ``ml/train_student_inbox.py`` ile 6 kategori üzerinde eğitilir ve
``backend/ml_artifacts/student_inbox.joblib`` olarak saklanır.
Artifact yoksa veya scikit-learn kurulu değilse kural tabanlı öğrenci
fallback'ine düşülür (classify_student_with_fallback).
"""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_pipeline = None

STUDENT_ADAPTER_NAME = "Adapter-5 (öğrenci TF-IDF)"

THRESHOLD = float(os.environ.get("CLASSIFIER_STUDENT_THRESHOLD", "0.35"))

STUDENT_RULES = {
    "EXAM_GRADES": [
        "vize", "final", "büt", "butunleme", "not girişi", "obs", "sınav takvimi",
        "sınav programı", "sınav sonucu", "harf notu", "mazeret sınavı", "quiz",
    ],
    "ASSIGNMENT": [
        "ödev", "odev", "teslim", "proje raporu", "laboratuvar", "lab raporu",
        "github", "assignment", "homework", "deadline", "submit",
    ],
    "CAREER_INTERNSHIP": [
        "staj", "burs", "kariyer fuarı", "teknokent", "iş ilanı", "internship",
        "career", "mülakat", "workshop başvuru", "scholarship",
    ],
    "CLUB_EVENT": [
        "kulüp", "kulup", "topluluk", "etkinlik", "hackathon", "seminer",
        "atölye", "konser", "club", "event", "meetup",
    ],
    "ADMIN_NOTICE": [
        "rektörlük", "rektör", "öğrenci işleri", "ders kayıt", "harç", "tatil",
        "yemekhane", "duyuru", "resmi tatil", "kayıt yenileme", "transkript",
    ],
    "NOISE_PROMO": [
        "kampanya", "indirim", "bülten", "newsletter", "reklam", "unsubscribe",
        "aboneliğinizden", "sosyal medya", "fırsat", "promo",
    ],
}


def artifact_path() -> Path:
    env_path = os.environ.get("CLASSIFIER_STUDENT_ARTIFACT")
    if env_path:
        return Path(env_path)
    backend_dir = Path(__file__).resolve().parents[1]
    candidates = [
        backend_dir / "ml_artifacts" / "student_inbox.joblib",
        _REPO_ROOT / "backend" / "ml_artifacts" / "student_inbox.joblib",
        _REPO_ROOT / "ml" / "artifacts" / "student_inbox.joblib",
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
            raise FileNotFoundError(f"Öğrenci model artifact bulunamadı: {path}")
        _pipeline = joblib.load(path)
    return _pipeline


def _normalize(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _rules(text: str):
    normalized = _normalize(text)
    scores = {}
    matched = {}
    for code, keywords in STUDENT_RULES.items():
        hits = [kw for kw in keywords if kw in normalized]
        if hits:
            scores[code] = len(hits)
            matched[code] = hits
    if not scores:
        return "", 0.0, []
    total = sum(scores.values())
    best = max(scores, key=scores.get)
    confidence = round(min(scores[best] / total, 0.95), 3)
    return best, confidence, matched[best]


def classify_student(text: str):
    """(kategori_kodu, güven, gerekçe[]) — eşik altı sınıflandırılmamış."""
    if not (text or "").strip():
        return "", 0.0, []

    pipeline = _load_pipeline()
    proba = pipeline.predict_proba([text])[0]
    classes = list(pipeline.classes_)
    best_idx = int(proba.argmax())
    label = classes[best_idx]
    confidence = round(min(float(proba[best_idx]), 0.99), 3)

    if confidence < THRESHOLD:
        return "", confidence, []

    reasons = []
    try:
        vector = pipeline.named_steps["tfidf"].transform([text])
        coef = pipeline.named_steps["clf"].coef_
        feature_names = pipeline.named_steps["tfidf"].get_feature_names_out()
        contributions = coef[best_idx] * vector.toarray()[0]
        top_idx = contributions.argsort()[::-1][:5]
        reasons = [
            str(feature_names[i]).split('__')[-1]
            for i in top_idx
            if contributions[i] > 0
        ]
    except Exception:
        reasons = []
    return str(label), confidence, reasons


def top_matches_student(text: str, count: int = 3):
    """En yüksek olasılıklı ilk ``count`` aday: [{category, score}]."""
    if not (text or "").strip():
        return []
    try:
        pipeline = _load_pipeline()
        proba = pipeline.predict_proba([text])[0]
        classes = list(pipeline.classes_)
        pairs = sorted(zip(classes, proba), key=lambda pair: pair[1], reverse=True)
        return [
            {"category": str(label), "score": round(float(score), 3)}
            for label, score in pairs[:count]
        ]
    except Exception:
        return []


def classify_student_with_fallback(text: str):
    """Model varsa onu, yoksa kural tabanlı öğrenci sınıflandırmasını dener."""
    try:
        return classify_student(text)
    except Exception:
        return _rules(text)
