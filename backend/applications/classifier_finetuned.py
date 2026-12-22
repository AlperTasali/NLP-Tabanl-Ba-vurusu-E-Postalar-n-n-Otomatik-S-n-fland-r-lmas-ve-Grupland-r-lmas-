"""Adapter-4: Fine-tune edilmiş çok dilli transformer (opsiyonel).

Önce ONNX artifact'ı (``distilbert-jobfit-onnx/model.onnx``) denenir;
yoksa transformers pipeline ile PyTorch artifact'ı yüklenir.
Artifact yoksa FileNotFoundError fırlatılır; çağıran TF-IDF/kurallara düşer.

Artifact üretimi: ``ml/train_finetune.py`` + ``ml/export_onnx.py``
"""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = Path(__file__).resolve().parents[1]


def finetuned_artifacts():
    """(onnx_model_path, pytorch_dir) döner."""
    env_path = os.environ.get("CLASSIFIER_FINETUNED_PATH")
    candidates = []
    if env_path:
        candidates.append(Path(env_path))
    candidates += [
        _BACKEND_DIR / "ml_artifacts" / "distilbert-jobfit-onnx",
        _REPO_ROOT / "ml" / "artifacts" / "distilbert-jobfit-onnx",
        _BACKEND_DIR / "ml_artifacts" / "distilbert-jobfit",
        _REPO_ROOT / "ml" / "artifacts" / "distilbert-jobfit",
    ]
    for base in candidates:
        onnx = base / "model.onnx"
        if onnx.exists():
            return onnx, base
    for base in candidates:
        if base.exists():
            return base / "model.onnx", base
    return candidates[0] / "model.onnx", candidates[0]


_threshold_cache = None


def _threshold() -> float:
    global _threshold_cache
    if _threshold_cache is None:
        _threshold_cache = float(os.environ.get("CLASSIFIER_FINETUNED_THRESHOLD", "0.35"))
    return _threshold_cache


def _onnx_probabilities(text: str, onnx_path: Path, tokenizer_dir: Path):
    """Tüm sınıflar için [(label, prob)] döner (en yüksek önce)."""
    import numpy as np
    import onnxruntime as ort
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir))
    inputs = tokenizer(
        [text[:4000]], padding=True, truncation=True, max_length=512, return_tensors="np"
    )
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    feed = {
        name: inputs[name]
        for name in ("input_ids", "attention_mask")
        if name in inputs
    }
    logits = session.run(None, feed)[0][0]
    exp = np.exp(logits - logits.max())
    probs = exp / exp.sum()
    import json as _json

    config_path = Path(tokenizer_dir) / "config.json"
    labels = {}
    if config_path.exists():
        labels = _json.loads(config_path.read_text(encoding="utf-8")).get("id2label", {})
    pairs = [
        (labels.get(i, labels.get(str(i), str(i))), float(p))
        for i, p in enumerate(probs)
    ]
    return sorted(pairs, key=lambda pair: pair[1], reverse=True)


def _classify_onnx(text: str, onnx_path: Path, tokenizer_dir: Path):
    pairs = _onnx_probabilities(text, onnx_path, tokenizer_dir)
    label, prob = pairs[0]
    return label, float(prob)


def _classify_pytorch(text: str, model_dir: Path):
    from transformers import pipeline

    classifier = pipeline(
        "text-classification",
        model=str(model_dir),
        tokenizer=str(model_dir),
        device=-1,
    )
    result = classifier(text[:4000])[0]
    return result["label"], float(result["score"])


def top_matches_finetuned(text: str, count: int = 3):
    """En yüksek olasılıklı ``count`` kategori: [{category, score}]."""
    if not (text or "").strip():
        return []
    onnx_path, model_dir = finetuned_artifacts()
    if onnx_path.exists():
        pairs = _onnx_probabilities(text, onnx_path, model_dir)
    elif model_dir.exists():
        from transformers import pipeline

        classifier = pipeline(
            "text-classification",
            model=str(model_dir),
            tokenizer=str(model_dir),
            device=-1,
            top_k=count,
        )
        pairs = [(r["label"], float(r["score"])) for r in classifier(text[:4000])]
    else:
        return []
    return [
        {"category": str(label), "score": round(float(score), 3)}
        for label, score in pairs[:count]
    ]


def classify_finetuned(text: str):
    """(kategori, güven, gerekçe[]) — transformer gerekçe üretmez."""
    if not (text or "").strip():
        return "", 0.0, []

    onnx_path, model_dir = finetuned_artifacts()
    if onnx_path.exists():
        label, score = _classify_onnx(text, onnx_path, model_dir)
    elif model_dir.exists():
        label, score = _classify_pytorch(text, model_dir)
    else:
        raise FileNotFoundError(f"Fine-tune artifact bulunamadı: {model_dir}")

    if score < _threshold():
        return "", round(score, 3), []
    return label, round(min(score, 0.99), 3), []
