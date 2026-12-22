# ML / NLP

## Mevcut durum: Adapter-1 (kural tabanlı)

Sınıflandırma, `backend/applications/classifier.py` içindeki kural
tabanlı adapter ile yapılır:

- Interface: `classify(text) -> (kategori, guven_skori)`
- Kategoriler: Frontend Developer, Backend Developer, Data Scientist,
  Network Engineer (+ eşleşme yoksa sınıflandırılmamış)
- Güven: en iyi kategorinin eşleşen anahtar kelime ağırlığındaki payı (tavan 0.95)

Değerlendirme (sentetik etiketli set, sınıf bazlı precision/recall/F1 ve makro-F1):

```bash
python3 ml/evaluate.py
```

## Adapter-5 (Öğrenci Gelen Kutusu) — üniversite profili

- 6 kategori: Sınav & Notlar, Ödev & Proje, Staj & Kariyer, Kulüp & Etkinlik,
  İdari Duyuru, Bülten & Gürültü (`backend/applications/taxonomy.py`).
- Eğitim: 432 sentetik Türkçe üniversite maili (kategori başına 72),
  TF-IDF (word 1-2 + char_wb 3-5) + LogisticRegression, %80/20 stratifiye.
- Değerlendirme: rastgele bölmede Macro-F1 1.000 (iyimser), **eğitime girmeyen
  18 elle yazılmış altın sette Macro-F1 0.943**.
- Artifact: `backend/ml_artifacts/student_inbox.joblib` (~734 KB);
  metrikler: `student_inbox_metrics.json`. Eşik 0.35; model yoksa kural
  fallback'i (`classifier_student.py`).
- Yeniden eğitim: `python ml/train_student_inbox.py`.

## Adapter-2 (Hugging Face) — değerlendirildi, üretimde Adapter-1 kalıyor

Adapter-2, aynı interface ile (`backend/applications/classifier_hf.py`,
`CLASSIFIER_ADAPTER=hf` ile seçilir; hata anında Adapter-1'e düşer)
uygulandı ve aynı sentetik sette değerlendirildi
(`ml/evaluate_hf.py` → `ml/ADAPTER2_RAPORU.md`):

- Model: `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (zero-shot, CPU)
- Sonuç: Doğruluk 10/13 = 0.77, **Makro-F1 0.770** (Frontend F1 0.50)
- Adapter-1 (kural tabanlı): **Makro-F1 1.000** (aynı set)

**Karar:** Üretim adapter'ı Adapter-1 olarak kalıyor. HF yolu opsiyonel
bağımlılıklarla (`ml/requirements-ml.txt`) hazır; daha büyük ve gerçek
etiketli bir doğrulama setinde Adapter-1'i geçerse prod'a alınır.

Yeniden koşmak için:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r ml/requirements-ml.txt
python ml/evaluate_hf.py
```

## Gerçek veri seti değerlendirmesi (lang-uk, 9.600 örnek)

`ml/evaluate_real.py` (Adapter-1 + Adapter-3), `ml/evaluate_hf_real.py`
(Adapter-2 zero-shot, 240 örneklik test alt kümesi) ve
`ml/train_finetune.py` (Adapter-4) aynı eşlenmiş test setinde ölçülür.
Sonuçlar `ml/EVALUATION.json`:

| Adapter | Yaklaşım | Makro-F1 | TR prob (13 örnek) |
|---|---|---:|---:|
| Adapter-1 | Kural tabanlı anahtar kelime | 0.229 | 1.00 (kendi kurduğu set) |
| Adapter-2 | HF zero-shot mDeBERTa (240 örnek alt küme) | 0.304 | — |
| **Adapter-3** | **TF-IDF + LR (bu sette eğitildi) — üretimde** | **0.917** | **0.77** |
| Adapter-4 | Fine-tune DistilBERT (çok dilli, GPU'da ~2 dk eğitim) | 0.943 | 0.54 |

**Üretim kararı:** Adapter-4 test F1'de önde ama Türkçe probda belirgin
geride (0.54 < 0.77) ve 520MB artifact + torch bağımlılığı getiriyor;
Adapter-3 hafif (3MB), açıklanabilir (gerekçe terimleri) ve iki dilde de
daha dengeli olduğu için üretimde kalıyor. Adapter-4, `CLASSIFIER_ADAPTER=finetuned`
ile artifact yeniden üretilip seçilebilir.
