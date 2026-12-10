# Adapter-2 (Hugging Face) Değerlendirme Raporu

- Tarih: 2026-12-10
- Model: `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (zero-shot classification, CPU)
- Sentetik set: `ml/dataset.py` (13 örnek, Adapter-1 ile aynı set)
- Doğruluk: 10/13 = 0.77
- Makro-F1: 0.770

| Sınıf | Precision | Recall | F1 |
|---|---:|---:|---:|
| (sınıflandırılmamış) | 0.67 | 1.00 | 0.80 |
| Backend Developer | 0.60 | 1.00 | 0.75 |
| Data Scientist | 1.00 | 0.67 | 0.80 |
| Frontend Developer | 1.00 | 0.33 | 0.50 |
| Network Engineer | 1.00 | 1.00 | 1.00 |

## Örnek bazında sonuçlar

| Beklenen | Tahmin | Güven | Metin |
|---|---|---:|---|
| Frontend Developer | Frontend Developer | 0.95 | React ve TypeScript ile frontend geliştirdim, CSS ve kullanı… |
| Frontend Developer | Backend Developer | 0.48 | Vue.js ve JavaScript ile responsive web arayüzleri yazdım.… |
| Frontend Developer | Backend Developer | 0.54 | Angular ile SPA geliştirdim, HTML ve modern CSS biliyorum.… |
| Backend Developer | Backend Developer | 0.66 | Django ve PostgreSQL ile REST API geliştirdim, microservice … |
| Backend Developer | Backend Developer | 0.76 | Node.js backend servisleri ve veritabanı tasarımı yaptım.… |
| Backend Developer | Backend Developer | 0.78 | FastAPI ile sunucu tarafı API geliştirme deneyimim var.… |
| Data Scientist | Data Scientist | 0.81 | Python ile veri bilimi yaptım, pandas ve makine öğrenmesi mo… |
| Data Scientist | (yok) | 0.38 | Yapay zeka ve NLP projelerinde istatistiksel analizler gerçe… |
| Data Scientist | Data Scientist | 0.92 | Veri bilimci olarak churn tahmini üzerine makine öğrenmesi ç… |
| Network Engineer | Network Engineer | 0.89 | TCP/IP ve routing konularında ağ mühendisi olarak çalıştım, … |
| Network Engineer | Network Engineer | 0.46 | Switching ve networking altyapısını kuran network ekibinde y… |
| (yok) | (yok) | 0.31 | Merhaba, genel başvurumdur. Ekip çalışmasına yatkınım.… |
| (yok) | (yok) | 0.30 | Açık pozisyonlarınız için değerlendirilmek isterim, teşekkür… |

Karar: Adapter-1 (kural tabanlı) ile Macro-F1 karşılaştırması ml/evaluate.py çıktısıyla birlikte değerlendirilir; üretim adapter'i bu rapora göre seçilir.
