"""Adapter-2: Hugging Face zero-shot sınıflandırma (opsiyonel bağımlılık).

Interface, Adapter-1 (backend/applications/classifier.py) ile aynıdır:
``classify(text) -> (kategori, guven_skori, gerekce)``

Model varsayılanı: MoritzLaurer/mDeBERTa-v3-base-mnli-xnli
(çok dilli; Türkçe destekli — model kartı:
https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli)
``HF_CLASSIFIER_MODEL`` ortam değişkeniyle değiştirilebilir.

transformers/torch kurulu değilse ImportError fırlatılır; çağıran
(Adapter-1 seam'i) kural tabanlıya düşer.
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
            device=-1,  # CPU
        )
    return _pipeline


def classify_hf(text: str):
    """(kategori, güven) döner; tavan güvenin altındaysa sınıflandırılmamış."""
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
