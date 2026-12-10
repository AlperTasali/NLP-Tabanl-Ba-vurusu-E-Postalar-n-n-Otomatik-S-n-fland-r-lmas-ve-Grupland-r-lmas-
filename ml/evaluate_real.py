"""Gerçek veri seti değerlendirmesi: lang-uk iş ilanları (Hugging Face).

Veri seti: lang-uk/recruitment-dataset-job-descriptions-english (MIT)
- 141.897 İngilizce iş ilanı (Position + Long Description + Primary Keyword)
- Primary Keyword -> ürün taksonomisine (yazılım şirketleri) eşlenir.

Adapter-1 (kural tabanlı) ve Adapter-3 (TF-IDF + LogisticRegression,
bu sette eğitilir) aynı test setinde karşılaştırılır. Sonuçlar
ml/EVALUATION.json dosyasına yazılır; TF-IDF modeli
ml/artifacts/tfidf_adapter3.joblib olarak kaydedilir.

Kullanım:
    python ml/evaluate_real.py
"""

import json
import random
import sys
from collections import Counter
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ML_DIR.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import accuracy_score, classification_report, f1_score  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402

KEYWORD_MAP = {
    "Frontend Developer": ["JavaScript", "React"],
    "Backend Developer": [
        "Java", ".NET", "Node.js", "PHP", "Python", "C++", "Ruby", "Golang", "Scala", "Rust",
    ],
    "Mobile Developer": ["Android", "iOS", "Flutter"],
    "Data Science": ["Data Science", "Data Engineer", "Data Analyst", "SQL"],
    "DevOps Engineer": ["DevOps", "Security"],
    "QA Engineer": ["QA Automation", "QA"],
    "UI/UX Designer": ["Design"],
    "Network/IT": ["Sysadmin"],
}
KEYWORD_TO_CATEGORY = {
    keyword: category
    for category, keywords in KEYWORD_MAP.items()
    for keyword in keywords
}
# Veri seti etiketleri -> ürün taksonomisi adları (classifier ile aynı uzay)
DATASET_TO_OURS = {
    "Data Science": "Data Scientist",
    "Network/IT": "Network Engineer",
}
MAX_PER_CLASS = 1200
SEED = 42


def load_mapped_samples():
    from datasets import load_dataset

    ds = load_dataset(
        "lang-uk/recruitment-dataset-job-descriptions-english", split="train"
    )
    by_category = {category: [] for category in KEYWORD_MAP}
    for row in ds:
        category = KEYWORD_TO_CATEGORY.get(row.get("Primary Keyword") or "")
        if not category:
            continue
        text = f"{row.get('Position') or ''}\n{row.get('Long Description') or ''}".strip()
        if len(text) < 80:
            continue
        by_category[category].append(text)

    rng = random.Random(SEED)
    samples = []
    for category, texts in by_category.items():
        rng.shuffle(texts)
        our_label = DATASET_TO_OURS.get(category, category)
        for text in texts[:MAX_PER_CLASS]:
            samples.append((text, our_label))
    rng.shuffle(samples)
    return samples, {c: len(t) for c, t in by_category.items()}


def evaluate_rules(test_texts, test_labels):
    from applications.classifier import _classify_rules

    preds = [_classify_rules(t)[0] or "Unclassified" for t in test_texts]
    return preds


def main():
    from applications.classifier import _TOKEN_MAP

    samples, available = load_mapped_samples()
    labels = sorted({label for _, label in samples})
    texts = [t for t, _ in samples]
    y = [label for _, label in samples]
    X_train, X_test, y_train, y_test = train_test_split(
        texts, y, test_size=0.2, random_state=SEED, stratify=y
    )
    print(f"Eşlenen örnek: {len(samples)} | train={len(X_train)} test={len(X_test)}")
    print("Denge (sınıf başına örneklem):", Counter(y))

    results = {}

    # Adapter-1: kural tabanlı
    rule_preds = evaluate_rules(X_test, y_test)
    results["adapter1_rules"] = {
        "accuracy": round(accuracy_score(y_test, rule_preds), 4),
        "macro_f1": round(
            f1_score(y_test, rule_preds, labels=labels, average="macro", zero_division=0), 4
        ),
    }
    print("\nAdapter-1 (kural tabanlı):", results["adapter1_rules"])
    print(classification_report(y_test, rule_preds, labels=labels, zero_division=0))

    # Adapter-3: TF-IDF + LogisticRegression (bu sette eğitilir)
    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    max_features=30000,
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    min_df=2,
                ),
            ),
            (
                "clf",
                LogisticRegression(max_iter=1000, C=10),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)
    tfidf_preds = pipeline.predict(X_test)
    results["adapter3_tfidf"] = {
        "accuracy": round(accuracy_score(y_test, tfidf_preds), 4),
        "macro_f1": round(f1_score(y_test, tfidf_preds, average="macro"), 4),
    }
    print("\nAdapter-3 (TF-IDF + LR):", results["adapter3_tfidf"])
    print(classification_report(y_test, tfidf_preds, zero_division=0))

    # Kanonik konum: backend image'ına girsin diye backend/ml_artifacts/
    artifacts_dir = ML_DIR.parent / "backend" / "ml_artifacts"
    artifacts_dir.mkdir(exist_ok=True)
    artifact_path = artifacts_dir / "tfidf_adapter3.joblib"
    import joblib

    joblib.dump(pipeline, artifact_path)
    print(f"Model kaydedildi: {artifact_path} ({artifact_path.stat().st_size // 1024} KB)")

    # TR prob seti: mevcut sentetik 13 örnek (Adapter-1 için tasarlandı)
    sys.path.insert(0, str(ML_DIR))
    from dataset import SAMPLES as TR_PROBE

    # TR prob beklenenleri ürün taksonomisi adlarıyla (pipeline da bu uzayda çıktı verir)
    tr_labels_map = {
        "Frontend Developer": "Frontend Developer",
        "Backend Developer": "Backend Developer",
        "Data Scientist": "Data Scientist",
        "Network Engineer": "Network Engineer",
    }
    tr_texts = [t for _, t in TR_PROBE]
    tr_expected = [tr_labels_map.get(expected, "Unclassified") for expected, _ in TR_PROBE]
    tr_preds_tfidf = list(pipeline.predict(tr_texts))
    # TF-IDF sınıfları eşlenen kategorilerdir; beklenen de aynı uzayda
    tr_accuracy = sum(1 for a, b in zip(tr_expected, tr_preds_tfidf) if a == b) / len(tr_expected)
    results["adapter3_tfidf"]["tr_probe_accuracy"] = round(tr_accuracy, 4)
    print(f"Adapter-3 TR prob doğruluğu: {tr_accuracy:.2f}")

    evaluation = {
        "dataset": {
            "name": "lang-uk/recruitment-dataset-job-descriptions-english",
            "source_url": "https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english",
            "license": "MIT",
            "total_rows": 141897,
            "mapped_samples": len(samples),
            "available_per_keyword_class": available,
            "train_size": len(X_train),
            "test_size": len(X_test),
            "mapped_counts": dict(Counter(y)),
            "note": (
                "İş ilanı metinleri (ilan dili); CV metinlerine transfer "
                "sınırı rapora not edilmiştir. Eşleme KEYWORD_MAP ile belgelenmiştir."
            ),
        },
        "adapters": results,
    }
    out_path = ML_DIR / "EVALUATION.json"
    out_path.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {out_path}")
    # Backend image'ı içinde de okunabilmesi için kopyası artifact'ların yanında durur
    backend_copy = ML_DIR.parent / "backend" / "ml_artifacts" / "EVALUATION.json"
    backend_copy.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {backend_copy}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
