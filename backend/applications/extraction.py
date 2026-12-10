"""Yapılandırılmış aday alanları çıkarma v1 (G7).

Telefon, beceriler ve deneyim yılı regex/sözlük ile çıkarılır.
Çıktı: {"phone": str|None, "skills": [str], "experience_years": int|None}
"""

import re

_SKILLS = [
    "react", "angular", "vue", "svelte", "javascript", "typescript", "html", "css",
    "django", "flask", "fastapi", "node.js", "express", "postgresql", "mysql",
    "mongodb", "redis", "docker", "kubernetes", "linux", "git", "rest api",
    "python", "java", "c#", "c++", "php", "laravel", "spring", "microservice",
    "mikroservis", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
    "machine learning", "makine öğrenmesi", "veri bilimi", "data science",
    "sql", "excel", "power bi", "tableau", "tcp/ip", "routing", "firewall",
    "network", "ağ", "sistem yönetimi", "ui", "ux", "figma", "agile", "scrum",
]

_PHONE_PATTERNS = [
    # +90 / 0 ile başlayan TR cep/hat numaraları (boşluklu/parantezli olabilir)
    r"(?:\+?90|0)?[\s(]*5\d{2}[\s)]*\d{3}[\s-]*\d{2}[\s-]*\d{2}",
    # Uluslararası genel biçim
    r"\+\d{1,3}[\s-]?\(?\d{3}\)?[\s-]*\d{3}[\s-]*\d{2,4}[\s-]*\d{2,4}",
]

_EXPERIENCE_PATTERN = re.compile(
    r"(\d{1,2})\s*(?:yıl|yil|yıllık|years?)\s*(?:deneyim|tecrübe|experience)?",
    re.IGNORECASE,
)


def _find_phone(text: str):
    for pattern in _PHONE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            digits = re.sub(r"\D", "", match.group(0))
            if len(digits) >= 10:
                return match.group(0).strip()
    return None


def _find_skills(normalized_text: str):
    found = []
    for skill in _SKILLS:
        if re.search(r"(?<![\w#])" + re.escape(skill) + r"(?![\w])", normalized_text):
            found.append(skill)
    return found[:20]


def _find_experience(text: str):
    match = _EXPERIENCE_PATTERN.search(text)
    if match:
        years = int(match.group(1))
        if 0 < years <= 60:
            return years
    return None


def extract_structured(text: str) -> dict:
    combined = text or ""
    normalized = (
        combined.replace("İ", "i").replace("I", "ı").lower()
    )
    return {
        "phone": _find_phone(combined),
        "skills": _find_skills(normalized),
        "experience_years": _find_experience(combined),
    }
