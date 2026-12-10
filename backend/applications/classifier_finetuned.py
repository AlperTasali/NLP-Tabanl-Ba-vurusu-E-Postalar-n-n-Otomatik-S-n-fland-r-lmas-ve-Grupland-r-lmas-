"""Adapter-4: Fine-tune edilmiş çok dilli transformer (opsiyonel).

Model ``ml/train_finetune.py`` ile eğitilir; artifact varsayılanı
``ml/artifacts/distilbert-jobfit`` (repo kökü) altındadır ve
``CLASSIFIER_FINETUNED_PATH`` ile değiştirilebilir. transformers/torch
veya artifact yoksa FileNotFoundError/ImportError fırlatılır; çağıran
kural tabanlı Adapter-1'e düşer.

Üretim kararı ml/EVALUATION.json'daki adapter4_finetuned metriğine göre
verilir (bkz. ml/README.md); bu modül yalnızca env ile seçilirse çalışır.
"""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_pipeline = None


def model_path() -> Path:
    env_path = os.environ.get("CLASSIFIER_FINETUNED_PATH")
    if env_path:
        return Path(env_path)
    return _REPO_ROOT / "ml" / "artifacts" / "distilbert-jobfit"


def _load_pipeline():
    global _pipeline
    if _pipeline is None:
        import torch
        from transformers import pipeline

        path = model_path()
        if not path.exists():
            raise FileNotFoundError(f"Fine-tune artifact bulunamadı: {path}")
        device = 0 if torch.cuda.is_available() else -1
        _pipeline = pipeline(
            "text-classification",
            model=str(path),
            tokenizer=str(path),
            device=device,
        )
    return _pipeline


def classify_finetuned(text: str):
    """(kategori, güven, gerekçe[]) — transformer gerekçe üretmez."""
    if not (text or "").strip():
        return "", 0.0, []
    classifier = _load_pipeline()
    result = classifier(text[:4000])[0]
    threshold = float(os.environ.get("CLASSIFIER_FINETUNED_THRESHOLD", "0.35"))
    score = float(result["score"])
    if score < threshold:
        return "", round(score, 3), []
    return result["label"], round(min(score, 0.99), 3), []
