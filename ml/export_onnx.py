"""Fine-tune edilmiş modeli ONNX'e aktarır (backend ml_artifacts kopyası).

Kullanım:
    python ml/train_finetune.py   # önce PyTorch artifact üretir
    python ml/export_onnx.py      # ml/artifacts/distilbert-jobfit -> backend/ml_artifacts/distilbert-jobfit-onnx

ONNX çıktısı fp32'dir (~520MB, distilbert-base-multilingual). Repo'ya
commit edilmez (backend/ml_artifacts/.gitignore); VDS dağıtımında
rsync ile taşınır, yerel backend `CLASSIFIER_ADAPTER=finetuned` ile kullanır.
"""

import shutil
import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
SRC = ML_DIR / "artifacts" / "distilbert-jobfit"
DST = ML_DIR.parent / "backend" / "ml_artifacts" / "distilbert-jobfit-onnx"


def main():
    if not SRC.exists():
        print(f"Kaynak model yok: {SRC} — önce ml/train_finetune.py koşun.")
        return 1

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    DST.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(str(SRC))
    model = AutoModelForSequenceClassification.from_pretrained(str(SRC))
    model.eval()

    dummy = tokenizer(
        ["test"], padding=True, truncation=True, max_length=32, return_tensors="pt"
    )
    onnx_path = DST / "model.onnx"
    torch.onnx.export(
        model,
        (dummy["input_ids"], dummy["attention_mask"]),
        str(onnx_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "sequence"},
            "attention_mask": {0: "batch", 1: "sequence"},
            "logits": {0: "batch", 1: "labels"},
        },
        opset_version=14,
        dynamo=False,
    )
    tokenizer.save_pretrained(str(DST))
    # Config (id2label/label2id) ONNX ile birlikte taşınır
    for name in ("config.json", "vocab.txt", "tokenizer_config.json", "special_tokens_map.json"):
        src = SRC / name
        if src.exists() and not (DST / name).exists():
            shutil.copy(src, DST / name)
    print(f"ONNX yazıldı: {onnx_path} ({onnx_path.stat().st_size // (1024 * 1024)} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
