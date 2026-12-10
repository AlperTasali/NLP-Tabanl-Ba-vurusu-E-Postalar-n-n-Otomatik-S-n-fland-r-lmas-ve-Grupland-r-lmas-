"""Adapter-2 (HF zero-shot) gerçek veri seti alt kümesinde değerlendirme.

ml/evaluate_real.py ile aynı eşleme/bölme kullanılır; test setinden
sınıf başına 30 örnek (toplam 240) GPU/CPU üzerinde ölçülür.
Sonuç ml/EVALUATION.json içindeki adapters.adapter2_hf_real alanına işlenir.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from evaluate_real import load_mapped_samples  # noqa: E402

CANDIDATES = [
    "Frontend Developer",
    "Backend Developer",
    "Mobile Developer",
    "Data Scientist",
    "DevOps Engineer",
    "QA Engineer",
    "UI/UX Designer",
    "Network Engineer",
]
PER_CLASS = 30
THRESHOLD = 0.35


def main():
    import torch
    from sklearn.metrics import accuracy_score, classification_report, f1_score
    from sklearn.model_selection import train_test_split
    from transformers import pipeline as hf_pipeline

    samples, _available = load_mapped_samples()
    texts = [t for t, _ in samples]
    labels = [label for _, label in samples]
    _x_train, X_test, _y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    # Test setinden sınıf başına ilk PER_CLASS örnek
    subset_texts, subset_labels = [], []
    counts = {}
    for text, label in zip(X_test, y_test):
        if counts.get(label, 0) >= PER_CLASS:
            continue
        counts[label] = counts.get(label, 0) + 1
        subset_texts.append(text)
        subset_labels.append(label)

    device = 0 if torch.cuda.is_available() else -1
    print(f"Adapter-2 zero-shot | cihaz: {'GPU' if device == 0 else 'CPU'} | örnek: {len(subset_texts)}")
    classifier = hf_pipeline(
        "zero-shot-classification",
        model="MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
        device=device,
    )

    preds = []
    for text in subset_texts:
        result = classifier(
            text[:4000],
            candidate_labels=CANDIDATES,
            hypothesis_template="Bu iş başvurusu şu pozisyon içindir: {}",
            multi_label=False,
        )
        label, score = result["labels"][0], float(result["scores"][0])
        preds.append(label if score >= THRESHOLD else "Unclassified")

    accuracy = accuracy_score(subset_labels, preds)
    macro_f1 = f1_score(subset_labels, preds, average="macro", zero_division=0)
    print(f"Doğruluk: {accuracy:.4f} | Makro-F1: {macro_f1:.4f} (n={len(subset_texts)})")
    print(classification_report(subset_labels, preds, zero_division=0))

    eval_path = Path(__file__).resolve().parent / "EVALUATION.json"
    evaluation = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    evaluation.setdefault("adapters", {})["adapter2_hf_real"] = {
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "subset_size": len(subset_texts),
        "note": "lang-uk gerçek test alt kümesi, sınıf başına 30 örnek (eşik 0.35).",
    }
    eval_path.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    backend_copy = Path(__file__).resolve().parent.parent / "backend" / "ml_artifacts" / "EVALUATION.json"
    backend_copy.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {eval_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
