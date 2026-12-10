"""Adapter-2 (Hugging Face zero-shot) — opsiyonel, tembel içe aktarım.

transformers/torch kurulu değilse ImportError fırlatılır; çağıran
(``classifier.classify``) kural tabanlı Adapter-1'e düşer.
Bağımlılıklar ana requirements'a dahil değildir; bkz. ml/requirements-ml.txt.
"""

import os

MODEL_ID = os.environ.get(
    "HF_CLASSIFIER_MODEL", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
)
CONFIDENCE_THRESHOLD = float(os.environ.get("HF_CLASSIFIER_THRESHOLD", "0.40"))

CANDIDATE_LABELS = [
    "Frontend Developer",
    "Backend Developer",
    "Data Scientist",
    "Network Engineer",
]

_pipeline = None


def _get_pipeline():
    global _pipeline
    if _pipeline is None:
        from transformers import pipeline

        _pipeline = pipeline(
            "zero-shot-classification",
            model=MODEL_ID,
            device=-1,
        )
    return _pipeline


def classify_hf(text: str):
    """(kategori, güven, gerekçe[]) — zero-shot'ta gerekçe üretilmez."""
    if not (text or "").strip():
        return "", 0.0, []
    classifier = _get_pipeline()
    result = classifier(
        text,
        candidate_labels=CANDIDATE_LABELS,
        hypothesis_template="Bu iş başvurusu şu pozisyon içindir: {}",
        multi_label=False,
    )
    label = result["labels"][0]
    score = float(result["scores"][0])
    if score < CONFIDENCE_THRESHOLD:
        return "", round(score, 3), []
    return label, round(min(score, 0.95), 3), []
