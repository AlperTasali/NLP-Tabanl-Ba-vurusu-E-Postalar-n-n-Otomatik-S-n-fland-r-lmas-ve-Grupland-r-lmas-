"""Adapter-2 (Hugging Face zero-shot) için sentetik değerlendirme.

Kullanım:
    python ml/evaluate_hf.py

Aynı sentetik set (ml/dataset.py) üzerinde sınıf bazlı
precision/recall/F1 ve makro-F1 hesaplar; sonucu
ml/ADAPTER2_RAPORU.md dosyasına yazar.
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from classifier_hf import MODEL_ID, classify_hf  # noqa: E402
from dataset import SAMPLES  # noqa: E402


def metrics(rows):
    labels = sorted({e for e, _ in rows} | {p for _, p in rows})
    table = []
    f1s = []
    for label in labels:
        tp = sum(1 for e, p in rows if e == label and p == label)
        fp = sum(1 for e, p in rows if e != label and p == label)
        fn = sum(1 for e, p in rows if e == label and p != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1s.append(f1)
        table.append((label or "(sınıflandırılmamış)", precision, recall, f1))
    macro = sum(f1s) / len(f1s) if f1s else 0.0
    return table, macro


def main():
    rows = []
    details = []
    for expected, text in SAMPLES:
        predicted, confidence, _reasons = classify_hf(text)
        rows.append((expected, predicted))
        details.append((expected, predicted, confidence, text[:60]))

    correct = sum(1 for e, p in rows if e == p)
    accuracy = correct / len(rows)
    table, macro = metrics(rows)

    print(f"Model: {MODEL_ID}")
    print(f"Doğruluk: {correct}/{len(rows)} = {accuracy:.2f}")
    for label, p, r, f1 in table:
        print(f"{label:24s} P={p:.2f} R={r:.2f} F1={f1:.2f}")
    print(f"Makro-F1: {macro:.3f}")

    lines = [
        "# Adapter-2 (Hugging Face) Değerlendirme Raporu",
        "",
        f"- Tarih: {date.today().isoformat()}",
        f"- Model: `{MODEL_ID}` (zero-shot classification, CPU)",
        f"- Sentetik set: `ml/dataset.py` ({len(rows)} örnek, Adapter-1 ile aynı set)",
        f"- Doğruluk: {correct}/{len(rows)} = {accuracy:.2f}",
        f"- Makro-F1: {macro:.3f}",
        "",
        "| Sınıf | Precision | Recall | F1 |",
        "|---|---:|---:|---:|",
    ]
    for label, p, r, f1 in table:
        lines.append(f"| {label} | {p:.2f} | {r:.2f} | {f1:.2f} |")
    lines += ["", "## Örnek bazında sonuçlar", "", "| Beklenen | Tahmin | Güven | Metin |", "|---|---|---:|---|"]
    for expected, predicted, confidence, text in details:
        lines.append(f"| {expected or '(yok)'} | {predicted or '(yok)'} | {confidence:.2f} | {text}… |")
    lines.append("")
    lines.append("Karar: Adapter-1 (kural tabanlı) ile Macro-F1 karşılaştırması ml/evaluate.py çıktısıyla birlikte değerlendirilir; üretim adapter'i bu rapora göre seçilir.")
    lines.append("")

    report_path = Path(__file__).resolve().parent / "ADAPTER2_RAPORU.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapor yazıldı: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
