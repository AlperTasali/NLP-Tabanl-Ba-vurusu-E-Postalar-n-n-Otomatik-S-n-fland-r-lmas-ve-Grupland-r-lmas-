"""Adapter-1 ve Adapter-2'nin aynı sentetik sette karşılaştırılması için ortak veri.

Her örnek: (beklenen_kategori, metin). Boş kategori = sınıflandırılmamış.
"""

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
