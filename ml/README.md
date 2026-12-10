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

## Adapter-2 planı (Hugging Face)

1. Eşleştirilmiş bir model seç (örn. Türkçe çok dilli bir sınıflandırma modeli),
   model kartı + lisansını burada belgeleyin.
2. `backend/applications/classifier.py` içindeki `classify` gövdesini
   model çıkarımıyla değiştirin; interface (imza + dönüş biçimi) aynı kalır,
   çağıran kod (imap_service.save_email, test-email ucu) etkilenmez.
3. Aynı sentetik setle `ml/evaluate.py` çıktısını karşılaştırın; Macro-F1
   Adapter-1'i geçerse üretimde Adapter-2 kullanılır.
4. `transformers` gibi ağır bağımlılıklar requirements'a ayrıca eklenir ve
   model dosyaları repo'ya değil model indirme adımına bağlanır.
