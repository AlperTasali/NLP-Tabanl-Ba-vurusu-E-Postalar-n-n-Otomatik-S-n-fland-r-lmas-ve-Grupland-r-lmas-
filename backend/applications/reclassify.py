"""Şablon/profil değişiminde mevcut başvuruları yeni taksonomiyle yeniden değerlendirir."""

from types import SimpleNamespace

from django.db import transaction
from django.utils import timezone

from .models import CategoryFeedback, EmailApplication, WorkspaceCategory
from .taxonomy import category_codes, is_valid_category, is_valid_company_category


def reclassify_company_applications(company) -> int:
    """Şirketin tüm başvurularının tahminini güncel profile göre yeniler.

    - Eski tahmin yeni profilde geçersizse önce boşaltılır, sonra metin yeniden
      sınıflandırılır. Geçerli sonuç yoksa kart Sınıflandırılmamış'a düşer.
    - Yeni profilde geçersiz kalan manuel kategoriler temizlenir.
    - Yeni taksonomide karşılığı olmayan öğrenme örnekleri silinir.
    """
    if company is None:
        return 0
    profile = getattr(company, "workspace_profile", "hr")
    applications = list(
        EmailApplication.objects.filter(company=company).prefetch_related("attachments")
    )
    if not applications:
        return 0

    from mailbox.filters import build_message_filter

    from .decision import build_decision

    message_filter = build_message_filter(company)
    now = timezone.now()
    updated = []
    for application in applications:
        classification_text = "\n".join(
            part
            for part in (
                application.subject,
                application.clean_text or application.body_text,
                application.attachment_text,
            )
            if part
        )
        skipped = False
        if application.source != EmailApplication.Source.MANUAL:
            parsed = SimpleNamespace(
                sender_email=application.sender_email or "",
                subject=application.subject or "",
                clean_text=application.clean_text or "",
                body_text=application.body_text or "",
                attachment_text=application.attachment_text or "",
                attachments=[
                    {"filename": item.filename, "content_type": item.content_type}
                    for item in application.attachments.all()
                ],
            )
            skipped, _reason = message_filter.evaluate(parsed)
        if classification_text.strip() and not skipped:
            category, confidence, reasons, decision_trace = build_decision(
                classification_text,
                profile=profile,
                company=company,
                sender=application.sender_email,
            )
        else:
            category, confidence, reasons, decision_trace = "", 0.0, [], None
        valid = (
            is_valid_company_category(company, category)
            if profile == "custom"
            else is_valid_category(profile, category)
        )
        if not valid:
            category, confidence, reasons = "", 0.0, []
        manual = application.manual_category
        if manual and manual != "unclassified":
            manual_valid = (
                is_valid_company_category(company, manual)
                if profile == "custom"
                else is_valid_category(profile, manual)
            )
            if not manual_valid:
                manual = ""
        application.predicted_category = category
        application.confidence_score = confidence if category else None
        application.prediction_reason = reasons
        application.decision_trace = decision_trace
        application.manual_category = manual
        application.updated_at = now
        updated.append(application)

    valid_codes = (
        set(
            WorkspaceCategory.objects.filter(company=company, is_active=True).values_list(
                "code", flat=True
            )
        )
        if profile == "custom"
        else set(category_codes(profile))
    )
    with transaction.atomic():
        EmailApplication.objects.bulk_update(
            updated,
            [
                "predicted_category",
                "confidence_score",
                "prediction_reason",
                "decision_trace",
                "manual_category",
                "updated_at",
            ],
        )
        if valid_codes:
            CategoryFeedback.objects.filter(company=company).exclude(
                category_code__in=valid_codes
            ).delete()
        else:
            CategoryFeedback.objects.filter(company=company).delete()
    return len(updated)
