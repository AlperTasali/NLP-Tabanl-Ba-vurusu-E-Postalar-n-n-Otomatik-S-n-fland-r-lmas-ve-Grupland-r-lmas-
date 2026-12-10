"""Adapter-4: distilbert-base-multilingual-cased fine-tune (gerçek veri seti).

Eğitim: ml/evaluate_real.py ile aynı eşleme/bölme; sınıf başına azami
600 örnek, 2 epoch, seq 256. Model ml/artifacts/distilbert-jobfit/
altına kaydedilir (gitignore'lı; bu scriptle yeniden üretilebilir).
Sonuçlar ml/EVALUATION.json adapters.adapter4_finetuned alanına işlenir.

Kullanım (GPU önerilir):
    python ml/train_finetune.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from evaluate_real import load_mapped_samples  # noqa: E402

MODEL_ID = "distilbert-base-multilingual-cased"
MAX_PER_CLASS_TRAIN = 600
EPOCHS = 2
SEQ_LEN = 256


def main():
    import torch
    from sklearn.metrics import accuracy_score, f1_score
    from sklearn.model_selection import train_test_split
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
    )
    from datasets import Dataset

    samples, _available = load_mapped_samples()
    texts = [t[:4000] for t, _ in samples]
    labels = [label for _, label in samples]
    label_names = sorted(set(labels))
    label2id = {name: i for i, name in enumerate(label_names)}
    id2label = {i: name for name, i in label2id.items()}

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    # Sınıf başına eğitim üst sınırı (hızlı GPU eğitimi için dengeli alt küme)
    train_by_class = {name: [] for name in label_names}
    for text, label in zip(X_train, y_train):
        train_by_class[label].append(text)
    train_texts, train_labels = [], []
    for label, items in train_by_class.items():
        for text in items[:MAX_PER_CLASS_TRAIN]:
            train_texts.append(text)
            train_labels.append(label2id[label])

    device_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"Cihaz: {device_name} | train={len(train_texts)} test={len(X_test)} sinif={len(label_names)}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=SEQ_LEN)

    train_ds = Dataset.from_dict({"text": train_texts, "label": train_labels}).map(tokenize, batched=True)
    test_texts_all = X_test
    test_labels_all = [label2id[y] for y in y_test]
    test_ds = Dataset.from_dict({"text": test_texts_all, "label": test_labels_all}).map(tokenize, batched=True)

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_ID,
        num_labels=len(label_names),
        label2id=label2id,
        id2label=id2label,
    )

    args = TrainingArguments(
        output_dir=str(Path(__file__).resolve().parent / "artifacts" / "finetune-run"),
        per_device_train_batch_size=16,
        per_device_eval_batch_size=32,
        num_train_epochs=EPOCHS,
        learning_rate=2e-5,
        warmup_steps=20,
        weight_decay=0.01,
        bf16=torch.cuda.is_available(),
        eval_strategy="epoch",
        save_strategy="no",
        logging_steps=25,
        report_to=[],
        seed=42,
    )
    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=test_ds,
        data_collator=DataCollatorWithPadding(tokenizer),
    )
    trainer.train()

    # Tam test seti değerlendirmesi (eğitim alt kümesi dışında kalanlar dahil testin tamamı)
    import numpy as np

    preds = trainer.predict(test_ds)
    pred_ids = preds.predictions.argmax(axis=-1)
    pred_labels = [id2label[int(i)] for i in pred_ids]
    accuracy = accuracy_score(y_test, pred_labels)
    macro_f1 = f1_score(y_test, pred_labels, average="macro")
    print(f"Fine-tune test: doğruluk={accuracy:.4f} makro-F1={macro_f1:.4f}")

    # TR prob (Türkçe ağırlıklı sentetik 13 örnek)
    from dataset import SAMPLES as TR_PROBE

    tr_texts = [t for _, t in TR_PROBE]
    tr_expected = [e if e else "Unclassified" for e, _ in TR_PROBE]
    inputs = tokenizer(tr_texts, padding=True, truncation=True, max_length=SEQ_LEN, return_tensors="pt").to(model.device)
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).cpu().numpy()
    tr_preds = []
    for row in probs:
        best = int(row.argmax())
        tr_preds.append(id2label[best] if float(row[best]) >= 0.35 else "Unclassified")
    tr_accuracy = sum(1 for a, b in zip(tr_expected, tr_preds) if a == b) / len(tr_expected)
    print(f"TR prob doğruluğu: {tr_accuracy:.2f} (tahminler: {tr_preds})")

    out_dir = Path(__file__).resolve().parent / "artifacts" / "distilbert-jobfit"
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    print(f"Model kaydedildi: {out_dir}")

    eval_path = Path(__file__).resolve().parent / "EVALUATION.json"
    evaluation = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    evaluation.setdefault("adapters", {})["adapter4_finetuned"] = {
        "accuracy": round(float(accuracy), 4),
        "macro_f1": round(float(macro_f1), 4),
        "tr_probe_accuracy": round(float(tr_accuracy), 4),
        "model": MODEL_ID,
        "train_size": len(train_texts),
        "epochs": EPOCHS,
        "seq_len": SEQ_LEN,
        "device": device_name,
        "artifact": "ml/artifacts/distilbert-jobfit (gitignore'lı; ml/train_finetune.py ile yeniden üretilir)",
    }
    eval_path.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    backend_copy = Path(__file__).resolve().parent.parent / "backend" / "ml_artifacts" / "EVALUATION.json"
    backend_copy.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {eval_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
