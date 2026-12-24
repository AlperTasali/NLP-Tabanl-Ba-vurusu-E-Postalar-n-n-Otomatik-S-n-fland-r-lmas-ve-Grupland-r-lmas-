// Hazır test e-postası şablonları — Test E-postası ekranı ve sergi vitrini ortak kullanır.
// Her şablon, ilgili taksonomi kategorisini net tetikleyecek konu + gövde içerir.

export const MAIL_TEMPLATES = {
  hr: [
    {
      label: 'Frontend Developer',
      name: 'Zeynep Kaya',
      email: 'zeynep.kaya@ornek.com',
      position: 'Frontend Developer',
      subject: 'Frontend Developer başvurusu',
      body: 'Merhaba, SvelteKit, React, TypeScript, HTML ve CSS ile kullanıcı arayüzü geliştirme deneyimim var. Erişilebilir arayüz ve tasarım sistemi kurmak istiyorum.',
    },
    {
      label: 'Backend Developer',
      name: 'Mert Demir',
      email: 'mert.demir@ornek.com',
      position: 'Backend Developer',
      subject: 'Backend Developer başvurusu',
      body: 'Merhaba, Django ve PostgreSQL ile REST API, sunucu tarafı iş mantığı ve veritabanı geliştirdim. Mikroservis mimarisi deneyimim bulunuyor.',
    },
    {
      label: 'Data Scientist',
      name: 'Elif Şahin',
      email: 'elif.sahin@ornek.com',
      position: 'Data Scientist',
      subject: 'Data Scientist başvurusu',
      body: 'Python, pandas, numpy ve makine öğrenmesi ile veri analizi ve model eğitimi yaptım. NLP ve istatistik alanında veri bilimi projeleri geliştirdim.',
    },
    {
      label: 'DevOps Engineer',
      name: 'Can Aydın',
      email: 'can.aydin@ornek.com',
      position: 'DevOps Engineer',
      subject: 'DevOps Engineer başvurusu',
      body: 'Docker, Kubernetes, Terraform ve CI/CD süreçleriyle altyapı otomasyonu kurdum. Cloud dağıtım ve site reliability deneyimim var.',
    },
    {
      label: 'Mobile Developer',
      name: 'Deniz Arslan',
      email: 'deniz.arslan@ornek.com',
      position: 'Mobile Developer',
      subject: 'Mobile Developer başvurusu',
      body: 'Flutter ve React Native ile mobil uygulama geliştirdim; Android ve Kotlin tarafında yayınlanmış uygulamalarım var.',
    },
    {
      label: 'QA Engineer',
      name: 'Selin Koç',
      email: 'selin.koc@ornek.com',
      position: 'QA Engineer',
      subject: 'QA Engineer başvurusu',
      body: 'Selenium ve Cypress ile test otomasyonu yazdım, yazılım testi ve kalite güvence süreçlerini yönettim.',
    },
    {
      label: 'UI/UX Designer',
      name: 'Burak Yılmaz',
      email: 'burak.yilmaz@ornek.com',
      position: 'UI/UX Designer',
      subject: 'UI/UX Designer başvurusu',
      body: 'Figma ile prototip, wireframe ve kullanıcı deneyimi araştırması yaptım; arayüz tasarımı ve tasarım sistemi kurdum.',
    },
    {
      label: 'Network Engineer',
      name: 'Ayşe Çelik',
      email: 'ayse.celik@ornek.com',
      position: 'Network Engineer',
      subject: 'Network Engineer başvurusu',
      body: 'TCP/IP, routing, switching ve firewall yapılandırması deneyimim var. Sistem ve ağ altyapısı yönettim.',
    },
  ],
  student: [
    {
      label: 'Sınav / Not',
      name: 'Öğrenci İşleri',
      email: 'ogrenciisleri@uni.edu.tr',
      subject: 'BIL 201 Vize Sınavı Programı',
      body: "BIL 201 vize sınavı 14 Ocak saat 10.00'da A-201 salonunda yapılacaktır. Sınav süresi 90 dakikadır, kimlik kartınızı getirin.",
    },
    {
      label: 'Ödev / Proje',
      name: 'Arş. Gör. Ayşe Demir',
      email: 'ayse.demir@uni.edu.tr',
      subject: 'COM 210 Ödev 2 Teslim Tarihi Uzatıldı',
      body: "İkinci ödevin teslim tarihi 20 Aralık Cuma 23.59'a uzatılmıştır. GitHub Classroom üzerinden yükleyin, README ve test dosyaları zorunludur.",
    },
    {
      label: 'Staj / Kariyer',
      name: 'Kariyer Merkezi',
      email: 'kariyer@uni.edu.tr',
      subject: 'Yaz Stajı Başvuruları Açıldı',
      body: "Yaz stajı başvuruları portal üzerinden 2 Şubat'a kadar alınacaktır. Sigorta evrakları staj başlangıcından önce tamamlanmalıdır.",
    },
    {
      label: 'Kulüp / Etkinlik',
      name: 'Bilişim Kulübü',
      email: 'bilisim@uni.edu.tr',
      subject: 'Hackathon Kayıtları Açıldı',
      body: "36 saatlik hackathon 21-22 Aralık'ta Teknokent A Blok'ta yapılacak. Takımlar 2-4 kişi olabilir; kayıt formu bio.link/uni-hack adresindedir.",
    },
    {
      label: 'İdari Duyuru',
      name: 'Öğrenci İşleri',
      email: 'ogrenciisleri@uni.edu.tr',
      subject: 'Ders Kayıt Yenileme Tarihleri',
      body: 'Kayıt yenileme 13-17 Ocak tarihleri arasında OBS üzerinden yapılacaktır. Mali yükümlülükler tamamlanmadan ders seçimi aktif olmayacaktır.',
    },
    {
      label: 'Bülten / Reklam',
      name: 'Kampanya',
      email: 'kampanya@magaza.com',
      subject: 'Bu Hafta Sonu %40 İndirim',
      body: 'Tüm ürünlerde %40 indirim bu hafta sonu sadece! Kod: HAFTA40. Abonelikten çıkmak için alt bağlantıyı kullanabilirsiniz.',
    },
    {
      label: 'Oyun · Steam',
      name: 'Steam',
      email: 'noreply@steampowered.com',
      subject: 'Steam Hafta Sonu İndirimi: Seçili Oyunlarda %75 Fırsat',
      body: "Bu hafta sonu seçili oyunlarda %75'e varan indirim! Kampanya pazar günü 23.59'a kadar geçerli. E-posta tercihlerinizi yönetmek veya aboneliğinizden çıkmak için bağlantıyı kullanın.",
    },
    {
      label: 'Oyun · Epic Games',
      name: 'Epic Games Store',
      email: 'news@epicgames.com',
      subject: 'Epic Games Store: Haftanın Ücretsiz Oyunu',
      body: "Bu hafta Epic Games Store'da belirli bir oyun ücretsiz! Kütüphanenize eklemek için kampanya süresi dolmadan hesabınıza giriş yapın. Bülten aboneliğinizi istediğiniz zaman yönetebilirsiniz.",
    },
    {
      label: 'Burs / Proje',
      name: 'TÜBİTAK Burs',
      email: 'burs@tubitak.gov.tr',
      subject: 'TÜBİTAK 2209-A Öğrenci Proje Desteği Başvuruları',
      body: 'Lisans öğrencileri için araştırma projesi bursu başvuruları başladı. Danışman onayı ve başvuru için son tarih 28 Şubat. Kariyer merkezi bilgilendirme oturumu düzenliyor.',
    },
    {
      label: 'Kütüphane',
      name: 'Kütüphane',
      email: 'kutuphane@uni.edu.tr',
      subject: 'Kütüphane Çalışma Saatleri Güncellendi',
      body: 'Öğrenci İşleri duyurusu: Kütüphane hafta sonu 08.00-23.00 arasında açık olacaktır. Sessiz çalışma salonları için öğrenci kimlik kartınızı yanınızda bulundurun.',
    },
    {
      label: 'Spor / Turnuva',
      name: 'Spor Kulübü',
      email: 'spor@uni.edu.tr',
      subject: 'Kampüsler Arası Futbol Turnuvası Kayıtları',
      body: 'Spor Kulübü futbol turnuvası kayıtları açıldı. Etkinlik 12 Mart haftası başlıyor; takım listelerinizi kulüp panosuna ekleyin ve açılış seminerine katılın.',
    },
    {
      label: 'Erasmus / Değişim',
      name: 'Kariyer Merkezi',
      email: 'erasmus@uni.edu.tr',
      subject: 'Erasmus+ Öğrenim Hareketliliği Başvuruları',
      body: '2026-2027 Erasmus+ öğrenim hareketliliği başvuruları başladı. Yabancı dil puanı ve not ortalaması şartlarını sağlayan öğrenciler kariyer merkezi portalından başvurabilir.',
    },
  ],
};

export function templatesForProfile(profile) {
  return MAIL_TEMPLATES[profile === 'student' ? 'student' : 'hr'];
}

// Şerit/kategori listesinden örnek mail üretir (custom şablonlar için ortak).
export function templatesForCategories(categories = []) {
  return (categories ?? []).map((category) => ({
    label: category.label,
    name: 'Örnek Gönderen',
    email: 'ornek@ornek.com',
    position: '',
    subject: `${category.label} bildirimi`,
    body: [category.description, ...(category.keywords ?? []), category.label]
      .filter(Boolean)
      .join('. '),
  }));
}

// Aktif taksonomiye göre örnekler: özel atölyede şeritlerden dinamik üretir.
export function templatesForTaxonomy(taxonomy) {
  if (taxonomy?.profile === 'custom') {
    return templatesForCategories(taxonomy.categories ?? []);
  }
  return templatesForProfile(taxonomy?.profile === 'student' ? 'student' : 'hr');
}
