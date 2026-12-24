"""Şirket bazlı başvuru durumları: varsayılanlar, doğrulama ve anahtar üretimi."""

from django.utils.text import slugify

from .models import ApplicationStatus

DEFAULT_STATUSES = (
    ("new", "Yeni", ApplicationStatus.Tone.INFO),
    ("reviewed", "İncelendi", ApplicationStatus.Tone.NEUTRAL),
    ("interview", "Mülakat", ApplicationStatus.Tone.WARNING),
    ("accepted", "Kabul", ApplicationStatus.Tone.SUCCESS),
    ("rejected", "Ret", ApplicationStatus.Tone.DANGER),
)


def ensure_statuses(company) -> list:
    """Şirketin durumlarını döner; hiç yoksa varsayılanları oluşturur."""
    if company is None:
        return []
    existing = list(
        ApplicationStatus.objects.filter(company=company).order_by("position", "id")
    )
    if existing:
        return existing
    ApplicationStatus.objects.bulk_create(
        [
            ApplicationStatus(
                company=company,
                key=key,
                label=label,
                tone=tone,
                position=index,
            )
            for index, (key, label, tone) in enumerate(DEFAULT_STATUSES, start=1)
        ],
        ignore_conflicts=True,
    )
    return list(
        ApplicationStatus.objects.filter(company=company).order_by("position", "id")
    )


def status_keys(company) -> set:
    return {status.key for status in ensure_statuses(company)}


def default_status_key(company) -> str:
    """Yeni başvurunun başlangıç durumu: ``new`` yoksa ilk kalan durum."""
    statuses = ensure_statuses(company)
    for status in statuses:
        if status.key == "new":
            return status.key
    return statuses[0].key if statuses else "new"


def make_status_key(company, label: str) -> str:
    """Etiketten benzersiz, kısa ve URL-güvenli bir durum kodu üretir."""
    base = (slugify(label) or "durum")[:28].strip("-") or "durum"
    used = set(
        ApplicationStatus.objects.filter(company=company).values_list("key", flat=True)
    )
    candidate = base
    counter = 2
    while candidate in used:
        suffix = f"-{counter}"
        candidate = f"{base[: 32 - len(suffix)].rstrip('-')}{suffix}"
        counter += 1
    return candidate[:32]
