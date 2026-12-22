"""Öğrenciye dönük arketip metinleri ve küratörlü beceri havuzları.

/discover ucu (Görev #2) kullanır: ana kategoriye göre kısa Türkçe unvan +
açıklama ve tespit edilenler hariç "sıradaki 3 beceri" önerisi üretir.
"""

ARCHETYPES = {
    "Frontend Developer": {
        "title": "Arayüz Mimarı",
        "summary": (
            "Görünen her şeyin sahibisin: tasarımı koda çevirirsin. "
            "HTML/CSS/JS ile ekranları kurar, kullanıcının ilk izlenimini sen yazarsın."
        ),
        "mini_project": "Bu hafta: kişisel portföy sayfanı Svelte veya React ile yayınla; bir GitHub Pages linki yeter.",
    },
    "Backend Developer": {
        "title": "Sistemin Motoru",
        "summary": (
            "Uygulamanın arkasındaki mantığı ve veriyi yönetirsin. "
            "API'ler, veritabanı ve iş kuralları senin elinden geçer."
        ),
        "mini_project": "Bu hafta: Django ile küçük bir not API'si yaz (liste/ekle/sil) ve SQLite yerine PostgreSQL'e bağla.",
    },
    "Mobile Developer": {
        "title": "Cebindeki Usta",
        "summary": (
            "İnsanların gün boyu elinde tuttuğu uygulamayı sen yaparsın. "
            "Küçük ekran, büyük sorumluluk: performans ve deneyim senin işin."
        ),
        "mini_project": "Bu hafta: Flutter veya React Native ile tek ekranlık bir yapılacaklar uygulaması yap ve telefonda çalıştır.",
    },
    "Data Scientist": {
        "title": "Veri Dedektifi",
        "summary": (
            "Dağınık veriden anlam çıkarırsın: temizler, incelersin, modele dönüştürürsün. "
            "İstatistik ve kod, senin iki alet çantan."
        ),
        "mini_project": "Bu hafta: açık bir CSV veri setinde pandas ile 5 soruyu cevaplayan kısa bir notebook yaz.",
    },
    "DevOps Engineer": {
        "title": "Altyapı Kumandanı",
        "summary": (
            "Kodun çalıştığı ortamı sen kurar ve ayakta tutarsın: sunucular, konteynerler, "
            "otomatik dağıtım. Kimse fark etmez ama sen yoksan hiçbir şey çalışmaz."
        ),
        "mini_project": "Bu hafta: bir küçük Dockerfile'ı yaz, compose ile ayağa kaldır ve GitHub Actions'ta otomatik test ekle.",
    },
    "QA Engineer": {
        "title": "Kalite Bekçisi",
        "summary": (
            "Her şeyin kırıldığı yeri önce sen bulursun. Test yazar, hataları izler, "
            "ürünün güvenilir çıkmasını sağlarsın."
        ),
        "mini_project": "Bu hafta: mevcut bir açık kaynak projeye Playwright ile 3 uçtan uca test yaz.",
    },
    "UI/UX Designer": {
        "title": "Deneyim Tasarımcısı",
        "summary": (
            "Kullanıcının ne hissettiğini sen tasarlarsın: araştırma, akış, prototip. "
            "Figma senin atölyen, kullanıcı senin öğretmenin."
        ),
        "mini_project": "Bu hafta: bir uygulamanın 3 ekranını Figma'da yeniden tasarla ve tıklanabilir prototip hazırla.",
    },
    "Network Engineer": {
        "title": "Ağ Mimarı",
        "summary": (
            "Makinelerin birbiriyle konuşmasını sağlarsın: yönlendirme, güvenlik duvarları, "
            "bağlantı sorunlarını çözmek senin günlük işin."
        ),
        "mini_project": "Bu hafta: Wireshark ile bir HTTP isteğini yakalayıp TCP el sıkışmasını adım adım anlat.",
    },
    "": {
        "title": "Keşif Modunda",
        "summary": (
            "Henüz net bir alan işareti yok; bu bir eksiklik değil, başlangıç. "
            "Birkaç ders ve küçük proje deneyerek yönünü belirleyebilirsin."
        ),
        "mini_project": "Bu hafta: ilgini çeken 3 alanı seç, her birinde 1 saatlik küçük bir deneme projesi yap ve hangisinin seni çektiğine bak.",
    },
}

SKILL_POOLS = {
    "Frontend Developer": [
        "typescript", "react", "css", "html", "accessibility", "test", "git",
    ],
    "Backend Developer": [
        "python", "django", "postgresql", "rest api", "docker", "test", "git",
    ],
    "Mobile Developer": [
        "rest api", "state management", "kotlin", "swift", "git", "test",
    ],
    "Data Scientist": [
        "pandas", "numpy", "scikit-learn", "sql", "istatistik", "machine learning", "git",
    ],
    "DevOps Engineer": [
        "linux", "docker", "kubernetes", "ci/cd", "terraform", "monitoring", "git",
    ],
    "QA Engineer": [
        "test automation", "playwright", "pytest", "api test", "bug reporting", "git",
    ],
    "UI/UX Designer": [
        "figma", "user research", "wireframe", "prototype", "accessibility", "typography",
    ],
    "Network Engineer": [
        "tcp/ip", "linux", "routing", "firewall", "wireshark", "cloud networking",
    ],
    "": [
        "python", "git", "sql", "problem solving", "ingilizce dokümantasyon", "proje yönetimi",
    ],
}


def archetype_for(category: str) -> dict:
    return ARCHETYPES.get(category or "", ARCHETYPES[""])


def recommended_skills_for(category: str, detected, count: int = 3) -> list:
    """Havuzdan, tespit edilenlerle çakışmayan ilk ``count`` beceriyi döner."""
    detected_norm = {(d or "").strip().lower() for d in (detected or [])}
    pool = SKILL_POOLS.get(category or "", SKILL_POOLS[""])
    recommended = []
    for skill in pool:
        skill_norm = skill.lower()
        # Beceri çok kelimeliyse her parçasını, tek kelimeyse tamamını ele
        if any(d in skill_norm.split() or d == skill_norm for d in detected_norm):
            continue
        if skill_norm in detected_norm:
            continue
        recommended.append(skill)
        if len(recommended) == count:
            break
    return recommended
