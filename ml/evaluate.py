"""Classifier Adapter-1 (kural tabanlı) için sentetik değerlendirme.

Kullanım:
    python ml/evaluate.py

Makine öğrenmesi bağımlılığı yoktur; sınıf bazlı precision/recall/F1
ve makro-F1'i standart kütüphane ile hesaplar. Adapter-2 (Hugging
Face) geldiğinde aynı sentetik setle karşılaştırma yapılır.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from applications.classifier import classify  # noqa: E402

SAMPLES = [
    ("Frontend Developer", "React ve TypeScript ile frontend geliştirdim, CSS ve kullanıcı arayüzü deneyimim var."),
    ("Frontend Developer", "Vue.js ve JavaScript ile responsive web arayüzleri yazdım."),
    ("Frontend Developer", "Angular ile SPA geliştirdim, HTML ve modern CSS biliyorum."),
    ("Backend Developer", "Django ve PostgreSQL ile REST API geliştirdim, microservice mimarisi çalıştım."),
    ("Backend Developer", "Node.js backend servisleri ve veritabanı tasarımı yaptım."),
    ("Backend Developer", "FastAPI ile sunucu tarafı API geliştirme deneyimim var."),
    ("Data Scientist", "Python ile veri bilimi yaptım, pandas ve makine öğrenmesi modelleri eğittim."),
    ("Data Scientist", "Yapay zeka ve NLP projelerinde istatistiksel analizler gerçekleştirdim."),
    ("Data Scientist", "Veri bilimci olarak churn tahmini üzerine makine öğrenmesi çalışması yaptım."),
    ("Network Engineer", "TCP/IP ve routing konularında ağ mühendisi olarak çalıştım, firewall yapılandırdım."),
    ("Network Engineer", "Switching ve networking altyapısını kuran network ekibinde yer aldım."),
    ("", "Merhaba, genel başvurumdur. Ekip çalışmasına yatkınım."),
    ("", "Açık pozisyonlarınız için değerlendirilmek isterim, teşekkürler."),
]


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
        predicted, _confidence = classify(text)
        rows.append((expected, predicted))

    correct = sum(1 for e, p in rows if e == p)
    print(f"Doğruluk: {correct}/{len(rows)} = {correct / len(rows):.2f}")
    print(f"Makro-F1: {macro_f1(rows):.3f}")
    return 0 if correct == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
