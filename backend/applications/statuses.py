"""Şirket bazlı başvuru durumları: ön ayarlar, doğrulama ve anahtar üretimi."""

from django.db import transaction
from django.utils.text import slugify

from .models import ApplicationStatus, EmailApplication, PredictionHistory
from .status_presets import LEGACY_HR_SIGNATURE, PROFILE_PRESET, STATUS_PRESETS

DEFAULT_STATUSES = STATUS_PRESETS["hr"]


def preset_key_for_company(company) -> str:
    """Şirketin profili/şablonuna göre durum ön ayarı anahtarını döner."""
    profile = getattr(company, "workspace_profile", "hr")
    if profile == "custom":
        template = getattr(company, "workspace_template", "") or ""
        return template if template in STATUS_PRESETS else "custom"
    return PROFILE_PRESET.get(profile, "hr")


def _preset(key: str):
    return STATUS_PRESETS.get(key, STATUS_PRESETS["custom"])


def _replace_statuses(company, preset_key: str, actor=None) -> list:
    """Durumları ön ayarla değiştirir; geçersiz kart durumlarını ilk duruma taşır."""
    preset = _preset(preset_key)
    valid_keys = [key for key, _label, _tone in preset]
    replacement = "new" if "new" in valid_keys else valid_keys[0]
    with transaction.atomic():
        ApplicationStatus.objects.filter(company=company).delete()
        ApplicationStatus.objects.bulk_create(
            [
                ApplicationStatus(
                    company=company,
                    key=key,
                    label=label,
                    tone=tone,
                    position=index,
                )
                for index, (key, label, tone) in enumerate(preset, start=1)
            ]
        )
        affected = list(
            EmailApplication.objects.filter(company=company)
            .exclude(status__in=valid_keys)
            .only("id", "status")
        )
        if affected:
            EmailApplication.objects.filter(
                id__in=[app.id for app in affected]
            ).update(status=replacement)
            PredictionHistory.objects.bulk_create(
                [
                    PredictionHistory(
                        application_id=app.id,
                        kind=PredictionHistory.Kind.STATUS,
                        old_status=app.status,
                        new_status=replacement,
                        actor=actor,
                    )
                    for app in affected
                ]
            )
    return list(
        ApplicationStatus.objects.filter(company=company).order_by("position", "id")
    )


def apply_status_preset(company, preset_key: str | None = None, actor=None) -> list:
    """Şirketin durumlarını uygun ön ayarla senkronlar.

    Mevcut durumlar zaten aynı ön ayarsa dokunmaz; kullanıcı özelleştirmesi
    yalnızca profil/şablon değişiminde sıfırlanır.
    """
    if company is None:
        return []
    key = preset_key or preset_key_for_company(company)
    preset = _preset(key)
    existing = list(
        ApplicationStatus.objects.filter(company=company).order_by("position", "id")
    )
    if existing and [
        (status.key, status.label, status.tone) for status in existing
    ] == list(preset):
        return existing
    return _replace_statuses(company, key, actor=actor)


def ensure_statuses(company) -> list:
    """Şirketin durumlarını döner; hiç yoksa profil/şablon ön ayarını oluşturur."""
    if company is None:
        return []
    existing = list(
        ApplicationStatus.objects.filter(company=company).order_by("position", "id")
    )
    if existing:
        return existing
    return _replace_statuses(company, preset_key_for_company(company))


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
