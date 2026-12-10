"""Classifier Adapter-1 (kural tabanlı) için sentetik değerlendirme.

Kullanım:
    python ml/evaluate.py

Makine öğrenmesi bağımlılığı yoktur; sınıf bazlı precision/recall/F1
ve makro-F1'i standart kütüphane ile hesaplar. Adapter-2 (Hugging
Face) ml/evaluate_hf.py ile aynı sentetik sette değerlendirilir.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from applications.classifier import classify  # noqa: E402
from dataset import SAMPLES  # noqa: E402


def macro_f1(rows):
    labels = sorted({expected for expected, _ in rows} | {pred for _, pred in rows})
    f1s = []
    for label in labels:
        tp = sum(1 for e, p in rows if e == label and p == label)
        fp = sum(1 for e, p in rows if e != label and p == label)
        fn = sum(1 for e, p in rows if e == label and p != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1s.append(f1)
        print(f"{label or '(sınıflandırılmamış)':24s} P={precision:.2f} R={recall:.2f} F1={f1:.2f}")
    return sum(f1s) / len(f1s) if f1s else 0.0


def main():
    rows = []
    for expected, text in SAMPLES:
        predicted, _confidence, _reasons = classify(text)
        rows.append((expected, predicted))

    correct = sum(1 for e, p in rows if e == p)
    print(f"Doğruluk: {correct}/{len(rows)} = {correct / len(rows):.2f}")
    print(f"Makro-F1: {macro_f1(rows):.3f}")
    return 0 if correct == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
