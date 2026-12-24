import csv
import json
import logging
import platform
import uuid
from collections import Counter
from pathlib import Path

from django.db import transaction
from django.db.models import Count, Max, OuterRef, Subquery, Q, Sum
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from mailbox.imap_service import (
    _extract_photo,
    clean_text,
    extract_pdf_text,
    save_photo_attachment,
)

from .archetypes import archetype_for, recommended_skills_for
from .demo import demo_guard
from .classifier import (
    ADAPTER_DISPLAY_NAMES,
    MODEL_INFO,
    adapter_label,
    classify,
    routing_adapter_for,
    top_matches,
)
from .extraction import extract_structured
from .language import detect_language
from .models import (
    ApplicationAttachment,
    ApplicationNote,
    CategoryFeedback,
    EmailApplication,
    PredictionHistory,
    ProcessingEvent,
)
from .statuses import default_status_key
from .taxonomy import is_valid_category, is_valid_company_category, taxonomy_payload
from .serializers import (
    ApplicationNoteSerializer,
    BulkUpdateSerializer,
    DiscoverSerializer,
    EmailApplicationDetailSerializer,
    EmailApplicationSerializer,
    EmailApplicationUpdateSerializer,
    PredictionHistorySerializer,
    TestEmailSerializer,
)

logger = logging.getLogger(__name__)

ORDERING_WHITELIST = {
    "sent_at",
    "-sent_at",
    "confidence_score",
    "-confidence_score",
    "created_at",
    "-created_at",
}


def _company_queryset(request):
    company_id = getattr(request.user, "company_id", None)
    if company_id is None:
        return EmailApplication.objects.none()
    dup_qs = (
        EmailApplication.objects.filter(
            company=OuterRef("company"),
            sender_email=OuterRef("sender_email"),
            sender_email__gt="",
        )
        .exclude(source=EmailApplication.Source.STAND)
        .values("sender_email")
        .annotate(c=Count("id"))
        .values("c")
    )
    return (
        EmailApplication.objects.filter(company_id=company_id)
        .annotate(dup_count=Subquery(dup_qs))
        .prefetch_related("attachments")
    )


def _log_pipeline_events(
    application,
    *,
    source_label,
    received_detail,
    classified_detail,
    extracted,
    attachment_detail=None,
):
    events = [
        ProcessingEvent(
            application=application,
            step=ProcessingEvent.Step.RECEIVED,
            detail={"source": source_label, **received_detail},
        ),
    ]
    if attachment_detail is not None:
        events.append(
            ProcessingEvent(
                application=application,
                step=ProcessingEvent.Step.ATTACHMENT_EXTRACTED,
                detail=attachment_detail,
            )
        )
    events += [
        ProcessingEvent(
            application=application,
            step=ProcessingEvent.Step.CLEANED,
            detail={"chars": len(application.clean_text or "")},
        ),
        ProcessingEvent(
            application=application,
            step=ProcessingEvent.Step.CLASSIFIED,
            detail=classified_detail,
        ),
        ProcessingEvent(
            application=application,
            step=ProcessingEvent.Step.EXTRACTED,
            detail={
                "phone_found": bool((extracted or {}).get("phone")),
                "skills_count": len((extracted or {}).get("skills") or []),
                "experience_years": (extracted or {}).get("experience_years"),
            },
        ),
        ProcessingEvent(
            application=application,
            step=ProcessingEvent.Step.SAVED,
            detail={"source": source_label},
        ),
    ]
    ProcessingEvent.objects.bulk_create(events)


def _filtered_queryset(request):
    qs = _company_queryset(request)
    params = request.query_params

    search = params.get("search")
    if search:
        qs = qs.filter(
            Q(subject__icontains=search)
            | Q(sender_name__icontains=search)
            | Q(sender_email__icontains=search)
        )

    status_value = params.get("status")
    if status_value:
        qs = qs.filter(status=status_value)

    category = params.get("category")
    if category == "unclassified":
        qs = qs.filter(
            Q(manual_category="unclassified")
            | Q(
                Q(manual_category="")
                & (Q(predicted_category="") | Q(predicted_category__isnull=True))
            )
        )
    elif category:
        qs = qs.filter(
            Q(manual_category=category)
            | Q(Q(manual_category="") & Q(predicted_category=category))
        )

    date_from = params.get("date_from")
    if date_from:
        parsed_from = parse_date(date_from)
        if parsed_from is None:
            raise ValidationError({"date_from": ["Geçersiz tarih. Biçim: YYYY-MM-DD."]})
        qs = qs.filter(sent_at__date__gte=parsed_from)
    date_to = params.get("date_to")
    if date_to:
        parsed_to = parse_date(date_to)
        if parsed_to is None:
            raise ValidationError({"date_to": ["Geçersiz tarih. Biçim: YYYY-MM-DD."]})
        qs = qs.filter(sent_at__date__lte=parsed_to)

    ordering = params.get("ordering")
    if ordering in ORDERING_WHITELIST:
        qs = qs.order_by(ordering, "-id")

    return qs


def _record_history(instance, old_status, old_manual, actor):
    """Durum/kategori değişimini history'ye ayrı kayıtlarla yazar.

    İkisi birlikte değişirse iki satır üretilir: kategori (MANUAL) ve durum
    (STATUS). Böylece işlem günlüğünde durum değişikliği kaybolmaz.
    """
    changed_status = instance.status != old_status
    changed_category = instance.manual_category != old_manual
    rows = []
    if changed_category:
        rows.append(
            PredictionHistory.objects.create(
                application=instance,
                kind=PredictionHistory.Kind.MANUAL,
                old_category=old_manual,
                new_category=instance.manual_category,
                actor=actor,
            )
        )
    if changed_status:
        rows.append(
            PredictionHistory.objects.create(
                application=instance,
                kind=PredictionHistory.Kind.STATUS,
                old_status=old_status,
                new_status=instance.status,
                actor=actor,
            )
        )
    return rows


def _record_custom_feedback(company, application, user):
    """Özel profilde etiketli manuel düzeltmeyi öğrenme örneği olarak kaydet.

    Bir başvuru için tek örnek tutulur: kart geri taşınırsa örnek silinir,
    başka şeride taşınırsa son etiketiyle güncellenir. Böylece "taşıdım geri
    aldım" yanlış örnek biriktirmez.
    """
    if company is None or getattr(company, "workspace_profile", "hr") != "custom":
        return None
    existing = CategoryFeedback.objects.filter(company=company, application=application)
    manual = application.manual_category
    if (
        not manual
        or manual in ("", "unclassified")
        or manual == application.predicted_category
    ):
        existing.delete()
        return None
    text = "\n".join(
        part
        for part in (
            application.subject,
            application.clean_text or application.body_text,
            application.attachment_text,
        )
        if part
    )[:5000]
    if not text.strip():
        existing.delete()
        return None
    existing.delete()
    return CategoryFeedback.objects.create(
        company=company,
        application=application,
        text=text,
        category_code=manual,
        created_by=user,
    )


def _classify_and_extract(subject, clean, body_text, profile="hr", company=None, sender=""):
    from .decision import build_decision

    classification_text = f"{subject}\n{clean or body_text}"
    category, confidence, reasons, decision_trace = build_decision(
        classification_text, profile=profile, company=company, sender=sender
    )
    valid = (
        is_valid_company_category(company, category)
        if profile == "custom" and company is not None
        else is_valid_category(profile, category)
    )
    if not valid:
        category, confidence, reasons = "", 0.0, []
    return (
        category,
        confidence,
        reasons,
        extract_structured(classification_text),
        decision_trace,
    )


def _profile_of(request):
    company = getattr(request.user, "company", None)
    return getattr(company, "workspace_profile", "hr")


def _file_ref(field_file):
    """Silme/geri alma için storage + dosya adını yakalar."""
    name = getattr(field_file, "name", "")
    storage = getattr(field_file, "storage", None)
    if not name or storage is None:
        return None
    return storage, name


def _delete_storage_refs(refs):
    """Verilen storage dosya referanslarını güvenle siler."""
    for storage, name in refs or []:
        try:
            storage.delete(name)
        except Exception:
            logger.warning("Sahipsiz dosya temizlenemedi: %s", name, exc_info=True)


class EmailApplicationListCreateView(generics.ListCreateAPIView):
    """Liste (arama/filtre/sıralama ile) + oluşturma. Yalnızca kullanıcının şirketi."""

    serializer_class = EmailApplicationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return _filtered_queryset(self.request)

    def perform_create(self, serializer):
        company_id = getattr(self.request.user, "company_id", None)
        if company_id is None:
            raise PermissionDenied("Kullanıcıya şirket atanmamış.")

        subject = serializer.validated_data.get("subject", "")
        body_text = serializer.validated_data.get("body_text", "")
        clean = serializer.validated_data.get("clean_text", "") or clean_text(body_text)
        profile = _profile_of(self.request)
        category, confidence, reasons, extracted, decision_trace = _classify_and_extract(
            subject,
            clean,
            body_text,
            profile=profile,
            company=self.request.user.company,
            sender=serializer.validated_data.get("sender_email", ""),
        )

        with transaction.atomic():
            application = serializer.save(
                company_id=company_id,
                status=default_status_key(self.request.user.company),
                clean_text=clean,
                predicted_category=category,
                confidence_score=confidence if category else None,
                prediction_reason=reasons,
                extracted_data=extracted,
                source=EmailApplication.Source.MANUAL,
                decision_trace=decision_trace,
            )
            _log_pipeline_events(
                application,
                source_label="manual",
                received_detail={"channel": "api"},
                classified_detail={
                    "adapter": adapter_label(f"{subject}\n{clean or body_text}", profile),
                    "category": category or "Sınıflandırılmamış",
                    "confidence": confidence if category else 0,
                    "reasons": reasons,
                },
                extracted=extracted,
            )
            PredictionHistory.objects.create(
                application=application,
                kind=PredictionHistory.Kind.AUTO,
                new_category=category,
                confidence_score=confidence if category else None,
                actor=self.request.user,
            )


class EmailApplicationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Detay + PATCH (status / manual_category) + DELETE (KVKK silme)."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return _company_queryset(self.request)

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return EmailApplicationUpdateSerializer
        return EmailApplicationDetailSerializer

    def perform_update(self, serializer):
        instance = self.get_object()
        old_status = instance.status
        old_manual = instance.manual_category
        with transaction.atomic():
            updated = serializer.save()
            _record_history(updated, old_status, old_manual, self.request.user)

            # Sürükle, öğrensin: özel profilde manuel düzeltme etiketli örnek olur
            if updated.manual_category != old_manual:
                _record_custom_feedback(
                    getattr(self.request.user, "company", None),
                    updated,
                    self.request.user,
                )

    def destroy(self, request, *args, **kwargs):
        denied = demo_guard(request)
        if denied:
            return denied
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        # Ek dosyalarını storage'dan da kaldır (KVKK silme bütünlüğü).
        # Önce DB satırını sil; storage temizliğini commit sonrasına bırak.
        refs = [
            ref
            for ref in (_file_ref(attachment.file) for attachment in instance.attachments.all())
            if ref is not None
        ]
        with transaction.atomic():
            instance.delete()
            transaction.on_commit(lambda: _delete_storage_refs(refs))


class ApplicationHistoryView(generics.ListAPIView):
    """GET: başvurunün değişiklik geçmişi (audit)."""

    serializer_class = PredictionHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        application = _company_queryset(self.request).filter(
            id=self.kwargs["pk"]
        ).first()
        if application is None:
            raise Http404("Başvuru bulunamadı.")
        return application.history.all()


class ApplicationNotesView(generics.ListCreateAPIView):
    """GET/POST: başvuru notları."""

    serializer_class = ApplicationNoteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        application = _company_queryset(self.request).filter(
            id=self.kwargs["pk"]
        ).first()
        if application is None:
            raise Http404("Başvuru bulunamadı.")
        return application.notes.all()

    def perform_create(self, serializer):
        application = _company_queryset(self.request).filter(
            id=self.kwargs["pk"]
        ).first()
        if application is None:
            raise Http404("Başvuru bulunamadı.")
        serializer.save(application=application, author=self.request.user)


class ApplicationAttachmentDownloadView(APIView):
    """GET: tenant kapsamlı ek indirme (örn. orijinal CV PDF'i)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk, aid):
        attachment = (
            ApplicationAttachment.objects.filter(
                id=aid, application__id=pk, application__company_id=request.user.company_id
            )
            .select_related("application")
            .first()
        )
        if attachment is None or not attachment.file:
            raise Http404("Ek bulunamadı.")
        return FileResponse(
            attachment.file.open("rb"),
            as_attachment=True,
            filename=attachment.filename,
            content_type=attachment.content_type or None,
        )


class ApplicationsBulkView(APIView):
    """POST: seçili başvurulara toplu durum/kategori. Başka şirket id'leri atlanır."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        denied = demo_guard(request)
        if denied:
            return denied
        serializer = BulkUpdateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "manual_category" in data:
            profile = _profile_of(request)
            valid = (
                is_valid_company_category(request.user.company, data["manual_category"])
                if profile == "custom"
                else is_valid_category(profile, data["manual_category"])
            )
            if not valid:
                return Response(
                    {"manual_category": ["Bu kategori aktif çalışma alanı profiline ait değil."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        qs = _company_queryset(request).filter(id__in=data["ids"])
        updated = 0
        skipped = len(set(data["ids"])) - qs.count()
        company = request.user.company
        with transaction.atomic():
            for application in qs:
                old_status = application.status
                old_manual = application.manual_category
                changed = False
                if "status" in data and application.status != data["status"]:
                    application.status = data["status"]
                    changed = True
                if "manual_category" in data and application.manual_category != data["manual_category"]:
                    application.manual_category = data["manual_category"]
                    changed = True
                if changed:
                    application.save(update_fields=["status", "manual_category", "updated_at"])
                    _record_history(application, old_status, old_manual, request.user)
                    if application.manual_category != old_manual:
                        _record_custom_feedback(company, application, request.user)
                    updated += 1
        return Response({"updated": updated, "skipped": skipped})


class ApplicationsExportView(APIView):
    """GET: filtreli başvuruları CSV indirir. Yalnızca admin rolü (OpenCATS deseni)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        role_code = getattr(request.user.role, "code", None) if request.user.role else None
        if role_code != "admin":
            return Response(
                {"detail": "CSV dışa aktarma yalnızca şirket yöneticisi rolüne açıktır."},
                status=status.HTTP_403_FORBIDDEN,
            )

        qs = _filtered_queryset(request).order_by("-sent_at", "-id")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="basvurular.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "id", "subject", "sender_name", "sender_email", "phone",
                "sent_at", "status", "predicted_category", "manual_category",
                "confidence_score", "skills",
            ]
        )
        def csv_safe(value):
            if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
                return "'" + value
            return value

        for app in qs.iterator(chunk_size=100):
            extracted = app.extracted_data or {}
            writer.writerow(
                [
                    app.id,
                    csv_safe(app.subject),
                    csv_safe(app.sender_name),
                    csv_safe(app.sender_email),
                    csv_safe(extracted.get("phone") or ""),
                    app.sent_at.isoformat() if app.sent_at else "",
                    app.status,
                    app.predicted_category,
                    app.manual_category,
                    app.confidence_score if app.confidence_score is not None else "",
                    csv_safe(";".join(extracted.get("skills") or [])),
                ]
            )
        return response


class ApplicationsSummaryView(APIView):
    """Dashboard bandı: toplam, kategori dağılımı, durumlar, son senkron."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = _company_queryset(request)
        category_counts = Counter()
        status_counts = Counter(qs.values_list("status", flat=True))
        unclassified = 0

        for predicted, manual in qs.values_list(
            "predicted_category", "manual_category"
        ).iterator(chunk_size=100):
            effective = "" if manual == "unclassified" else (manual or predicted)
            if effective:
                category_counts[effective] += 1
            else:
                unclassified += 1

        last_sync_at = None
        config = getattr(request.user.company, "imap_config", None)
        if config is not None:
            last_sync_at = config.last_sync_at

        feedback_examples = CategoryFeedback.objects.filter(
            company_id=request.user.company_id
        ).count()

        return Response(
            {
                "total": qs.count(),
                "by_category": dict(category_counts),
                "by_status": dict(status_counts),
                "unclassified": unclassified,
                "feedback_examples": feedback_examples,
                "last_sync_at": last_sync_at,
                "generated_at": timezone.now(),
            }
        )


class TestEmailView(APIView):
    """Sentetik test başvurusu: sınıflandırıp kaydeder (pipeline'ın test hali)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        company_id = getattr(request.user, "company_id", None)
        if company_id is None:
            raise PermissionDenied("Kullanıcıya şirket atanmamış.")

        serializer = TestEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        subject = data.get("subject") or (
            f"İş Başvurusu: {data['position']}" if data.get("position") else "İş Başvurusu"
        )
        body_text = data.get("body", "")
        clean = clean_text(body_text)

        # Opsiyonel CV eki: metin çıkarımı IMAP akışıyla aynı yolu izler
        attachment_text = ""
        attachment_file = data.get("attachment")
        attachment_bytes = b""
        attachment_name = ""
        attachment_type = ""
        if attachment_file is not None:
            from mailbox.imap_service import extract_pdf_text

            attachment_bytes = attachment_file.read()
            attachment_name = attachment_file.name or "cv"
            attachment_type = attachment_file.content_type or ""
            if attachment_type == "application/pdf" or attachment_name.lower().endswith(".pdf"):
                attachment_text = extract_pdf_text(attachment_bytes)
            else:
                attachment_text = attachment_bytes.decode("utf-8", errors="replace")
            attachment_text = clean_text(attachment_text)

        from .decision import build_decision

        classification_text = f"{subject}\n{clean or body_text}\n{attachment_text}"
        profile = _profile_of(request)
        company = request.user.company
        category, confidence, reasons, decision_trace = build_decision(
            classification_text,
            profile=profile,
            company=company,
            sender=data["email"],
        )
        valid = (
            is_valid_company_category(company, category)
            if profile == "custom"
            else is_valid_category(profile, category)
        )
        if not valid:
            category, confidence, reasons = "", 0.0, []
        extracted = extract_structured(classification_text)

        created_files = []
        try:
            with transaction.atomic():
                application = EmailApplication.objects.create(
                    company_id=company_id,
                    status=default_status_key(request.user.company),
                    sender_name=data["name"],
                    sender_email=data["email"],
                    subject=subject,
                    body_text=body_text,
                    clean_text=clean,
                    attachment_text=attachment_text,
                    attachment_count=1 if attachment_file is not None else 0,
                    predicted_category=category,
                    confidence_score=confidence if category else None,
                    prediction_reason=reasons,
                    extracted_data=extracted,
                    source=EmailApplication.Source.TEST,
                    decision_trace=decision_trace,
                    message_id=f"<test-{uuid.uuid4().hex}@local>",
                    sent_at=timezone.now(),
                )
                if attachment_file is not None:
                    import os

                    from django.core.files.base import ContentFile

                    from .models import ApplicationAttachment

                    safe_name = os.path.basename(attachment_name)[:255] or "cv"
                    attachment_row = ApplicationAttachment(
                        application=application,
                        filename=safe_name,
                        content_type=attachment_type,
                        size=len(attachment_bytes),
                    )
                    attachment_row.file.save(
                        safe_name, ContentFile(attachment_bytes), save=False
                    )
                    ref = _file_ref(attachment_row.file)
                    if ref is not None:
                        created_files.append(ref)
                    attachment_row.save()
                    if attachment_type == "application/pdf" or safe_name.lower().endswith(".pdf"):
                        photo = _extract_photo(attachment_bytes)
                        if photo:
                            photo_row = save_photo_attachment(application, photo)
                            if photo_row is not None:
                                ref = _file_ref(photo_row.file)
                                if ref is not None:
                                    created_files.append(ref)
                _log_pipeline_events(
                    application,
                    source_label="test",
                    received_detail={"channel": "test-email"},
                    classified_detail={
                        "adapter": adapter_label(classification_text, profile),
                        "category": category or "Sınıflandırılmamış",
                        "confidence": confidence if category else 0,
                        "reasons": reasons,
                    },
                    extracted=extracted,
                    attachment_detail=(
                        {
                            "count": 1,
                            "filenames": [safe_name],
                            "text_chars": len(attachment_text),
                        }
                        if attachment_file is not None
                        else None
                    ),
                )
                PredictionHistory.objects.create(
                    application=application,
                    kind=PredictionHistory.Kind.AUTO,
                    new_category=category,
                    confidence_score=confidence if category else None,
                    actor=request.user,
                )
        except Exception:
            _delete_storage_refs(created_files)
            raise

        return Response(
            EmailApplicationDetailSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class ProcessingLogView(APIView):
    """GET: pipeline adım günlüğü + manuel geçmişin birleşik zaman çizelgesi."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        application = _company_queryset(request).filter(id=pk).first()
        if application is None:
            raise Http404("Başvuru bulunamadı.")

        items = []
        for event in application.processing_events.all():
            items.append(
                {
                    "step": event.step,
                    "label": event.get_step_display(),
                    "detail": event.detail or {},
                    "created_at": event.created_at,
                    "actor_email": None,
                    "_sort": (event.created_at, 0, event.id),
                }
            )
        for entry in application.history.exclude(kind=PredictionHistory.Kind.AUTO):
            if entry.kind == PredictionHistory.Kind.MANUAL:
                step, label = "manual_corrected", "Manuel düzeltme"
                detail = {
                    "from": entry.old_category or "-",
                    "to": entry.new_category or "Sınıflandırılmamış",
                }
            else:
                step, label = "status_changed", "Durum değişikliği"
                detail = {"from": entry.old_status, "to": entry.new_status}
            items.append(
                {
                    "step": step,
                    "label": label,
                    "detail": detail,
                    "created_at": entry.created_at,
                    "actor_email": entry.actor.email if entry.actor else None,
                    "_sort": (entry.created_at, 1, entry.id),
                }
            )

        items.sort(key=lambda x: x["_sort"])
        for item in items:
            item.pop("_sort", None)
        return Response(items)


class ActivityFeedView(APIView):
    """GET: sergi modu için salt-okunur canlı akış.

    ?after=<event_id> verilirse yalnızca yeni ProcessingEvent'ler döner.
    Cevap: server_time, latest_event_id, events[], latest_applications[].
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        company_id = getattr(request.user, "company_id", None)
        if company_id is None:
            return Response(
                {
                    "server_time": timezone.now(),
                    "latest_event_id": 0,
                    "events": [],
                    "latest_applications": [],
                }
            )

        after_raw = request.query_params.get("after")
        try:
            after = int(after_raw) if after_raw not in (None, "") else None
            limit = min(int(request.query_params.get("limit", 100)), 200)
        except (TypeError, ValueError):
            return Response(
                {"detail": "after ve limit sayı olmalıdır."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        limit = max(limit, 1)

        events_qs = ProcessingEvent.objects.filter(
            Q(application__company_id=company_id) | Q(company_id=company_id)
        ).select_related("application")
        latest_event_id = events_qs.aggregate(m=Max("id"))["m"] or 0

        if after is not None:
            rows = list(events_qs.filter(id__gt=after).order_by("id")[:limit])
            # Kısmi sayfa döndüyse imleç son dönen olaydır; kalanlar sonraki istekte gelir.
            if rows:
                latest_event_id = rows[-1].id
        else:
            # İlk yüklemede son N olayı, eski→yeni sırasıyla ver
            rows = list(events_qs.order_by("-id")[:limit])[::-1]

        events = []
        for event in rows:
            app = event.application
            events.append(
                {
                    "id": event.id,
                    "application": {
                        "id": event.application_id,
                        "subject": app.subject if app else event.subject,
                        "sender_name": app.sender_name if app else event.sender_name,
                        "sender_email": app.sender_email if app else event.sender_email,
                    },
                    "step": event.step,
                    "label": event.get_step_display(),
                    "detail": event.detail or {},
                    "created_at": event.created_at,
                }
            )

        latest_applications = [
            {
                "id": app.id,
                "subject": app.subject,
                "sender_name": app.sender_name,
                "sender_email": app.sender_email,
                "predicted_category": app.predicted_category,
                "manual_category": app.manual_category,
                "confidence_score": app.confidence_score,
                "prediction_reason": app.prediction_reason or [],
                "decision_trace": app.decision_trace,
                "extracted_data": app.extracted_data or {},
                "status": app.status,
                "source": app.source,
                "attachment_count": app.attachment_count,
                "created_at": app.created_at,
            }
            for app in EmailApplication.objects.filter(company_id=company_id).order_by(
                "-created_at"
            )[:6]
        ]

        return Response(
            {
                "server_time": timezone.now(),
                "latest_event_id": latest_event_id,
                "events": events,
                "latest_applications": latest_applications,
            }
        )


class TaxonomyView(APIView):
    """GET: aktif çalışma alanı profilinin kategori listesi."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user.company, "workspace_profile", "hr")
        return Response(taxonomy_payload(profile, company=request.user.company))


class DiscoverView(APIView):
    """POST: girişsiz, hızlı ve DB'ye yazmayan alan analizi (/discover).

    Girdi: text (≤15.000 karakter) ve/veya PDF CV (≤5 MB).
    Çıktı: tahmin, ilk 3 yakın alan, gerekçe, beceriler, arketip, öneriler.
    Kişisel veri saklanmaz: hiçbir model kaydı oluşturulmaz.
    """

    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "discover"

    def post(self, request):
        serializer = DiscoverSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        text = (data.get("text") or "").strip()
        pdf_text = ""
        upload = data.get("file")
        if upload is not None:
            pdf_text = extract_pdf_text(upload.read()).strip()
            if not pdf_text:
                return Response(
                    {
                        "detail": (
                            "PDF içinden metin çıkarılamadı (taranmış görüntü olabilir). "
                            "Metni yapıştırarak da analiz yapabilirsiniz."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        combined = "\n".join(part for part in (text, pdf_text) if part).strip()
        combined = combined[: DiscoverSerializer.MAX_TEXT]

        category, confidence, reasons = classify(combined)
        adapter_key = routing_adapter_for(combined)
        detected_skills = extract_structured(combined).get("skills") or []

        return Response(
            {
                "predicted_category": category,
                "confidence_score": confidence if category else None,
                "adapter_used": ADAPTER_DISPLAY_NAMES.get(adapter_key, adapter_key),
                "language": detect_language(combined),
                "top_matches": top_matches(combined, 3),
                "reasons": reasons,
                "detected_skills": detected_skills,
                "archetype": archetype_for(category),
                "recommended_skills": recommended_skills_for(
                    category, detected_skills
                ),
            }
        )


class MlInfoView(APIView):
    """GET: aktif model kartı + veri seti bilgisi + canlı istatistikler."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = _company_queryset(request)
        total = qs.count()
        classified = qs.exclude(
            Q(manual_category="unclassified")
            | Q(
                Q(manual_category="")
                & (Q(predicted_category="") | Q(predicted_category__isnull=True))
            )
        ).count()
        manual_corrections = PredictionHistory.objects.filter(
            application__company_id=request.user.company_id,
            kind=PredictionHistory.Kind.MANUAL,
        ).count()
        last_sync_at = None
        config = getattr(request.user.company, "imap_config", None)
        if config is not None:
            last_sync_at = config.last_sync_at
        profile = getattr(request.user.company, "workspace_profile", "hr")

        # Gerçek veri seti ölçümleri (ml/evaluate_real.py üretir)
        evaluation = {}
        _backend_dir = Path(__file__).resolve().parents[1]
        for evaluation_path in (
            _backend_dir / "ml_artifacts" / "EVALUATION.json",
            Path(__file__).resolve().parents[2] / "ml" / "EVALUATION.json",
        ):
            if evaluation_path.exists():
                try:
                    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
                    break
                except (ValueError, OSError):
                    evaluation = {}
        metrics = evaluation.get("adapters", {})
        rules_metrics = metrics.get("adapter1_rules", {"macro_f1": 0.2291, "accuracy": 0.2693})
        trained_metrics = metrics.get("adapter3_tfidf", {"macro_f1": 0.9173, "accuracy": 0.9172})

        from .classifier import resolve_default_adapter

        active = resolve_default_adapter()
        active_name = {
            "rules": "Adapter-1",
            "hf": "Adapter-2",
            "trained": "Adapter-3",
            "finetuned": "Adapter-4",
            "auto": "Otomatik (EN→Adapter-4, TR→Adapter-3)",
        }[active]
        card_key = active if active in ("rules", "hf", "trained", "finetuned") else "trained"
        from .taxonomy import categories_for, categories_for_company

        active_categories = [
            c["code"] for c in categories_for_company(request.user.company)
        ] or [c["code"] for c in categories_for("hr")]
        model_cards = {
            "rules": MODEL_INFO,
            "trained": {
                "adapter": "Adapter-3",
                "name": "TF-IDF + Logistic Regression",
                "version": "3.0 (gerçek veri setiyle eğitildi)",
                "type": "Eğitilmiş ML modeli (kelime 1-2 gram TF-IDF + LR)",
                "description": (
                    "lang-uk iş ilanları veri setinin yazılım kategorilerine "
                    "eşlenmiş alt kümesinde (9.600 örnek) eğitildi; test setinde "
                    "makro-F1 ile ölçüldü. Gerekçe, karara en çok katkı veren "
                    "TF-IDF terimleridir."
                ),
                "categories": active_categories,
            },
            "finetuned": {
                "adapter": "Adapter-4",
                "name": "Fine-tune edilmiş DistilBERT (çok dilli)",
                "version": "4.0 (gerçek veri setiyle fine-tune)",
                "type": "Çok dilli transformer (distilbert-base-multilingual-cased)",
                "description": (
                    "lang-uk veri setinin eşlenmiş alt kümesinde 2 epoch "
                    "fine-tune edildi; metrikler ml/EVALUATION.json içindedir. "
                    "Transformer gerekçe üretmez; eşleşen anahtar kelimeler "
                    "kural katmanından ayrıca gösterilebilir."
                ),
                "categories": active_categories,
            },
            "hf": {
                "adapter": "Adapter-2",
                "name": "Hugging Face zero-shot (mDeBERTa-v3-base-mnli-xnli)",
                "version": "2.0 (sıfırdan çıkarım, eğitimsiz)",
                "type": "Çok dilli zero-shot sınıflandırma",
                "description": (
                    "Eğitimsiz çok dilli NLI modeli; kategoriler hipotez "
                    "şablonuyla sorulur. Sentetik sette ölçüldü, üretimde "
                    "varsayılan değildir."
                ),
                "categories": active_categories,
            },
        }
        adapters_payload = [
            {
                "name": "Adapter-1",
                "type": "Kural tabanlı anahtar kelime sınıflandırıcı",
                "status": "production" if active == "rules" else "fallback",
                "macro_f1": rules_metrics.get("macro_f1"),
                "accuracy": rules_metrics.get("accuracy"),
                "note": "Gerçek veri setinde ölçüldü (aşağıdaki dataset); Türkçe kurallar içerir.",
            },
            {
                "name": "Adapter-3",
                "type": "TF-IDF + Logistic Regression (gerçek veriyle eğitildi)",
                "status": "production"
                if active in ("trained", "auto")
                else "evaluated-not-in-production",
                "macro_f1": trained_metrics.get("macro_f1"),
                "accuracy": trained_metrics.get("accuracy"),
                "report": "ml/EVALUATION.json",
                "url": None,
            },
            {
                "name": "Adapter-2",
                "type": "Hugging Face zero-shot (mDeBERTa-v3-base-mnli-xnli)",
                "status": "production" if active == "hf" else "evaluated-not-in-production",
                "macro_f1": (metrics.get("adapter2_hf_real") or {}).get(
                    "macro_f1", 0.77
                ),
                "accuracy": (metrics.get("adapter2_hf_real") or {}).get(
                    "accuracy", 0.77
                ),
                "report": "ml/ADAPTER2_RAPORU.md (13 örneklik sentetik sette); güncel ölçüm: ml/EVALUATION.json (gerçek test alt kümesi)",
                "url": "https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
            },
        ]

        # Öğrenci gelen kutusu modeli (Adapter-5)
        student_metrics = {}
        _student_metrics_path = (
            Path(__file__).resolve().parents[1]
            / "ml_artifacts"
            / "student_inbox_metrics.json"
        )
        if _student_metrics_path.exists():
            try:
                student_metrics = json.loads(
                    _student_metrics_path.read_text(encoding="utf-8")
                )
            except (ValueError, OSError):
                student_metrics = {}
        adapters_payload.append(
            {
                "name": "Adapter-5",
                "type": "Öğrenci Gelen Kutusu TF-IDF + LR",
                "status": "production-student"
                if getattr(request.user.company, "workspace_profile", "hr") == "student"
                else "available-student-profile",
                "macro_f1": (student_metrics.get("gold_eval") or {}).get("macro_f1"),
                "accuracy": (student_metrics.get("gold_eval") or {}).get("accuracy"),
                "report": "backend/ml_artifacts/student_inbox_metrics.json",
                "note": (
                    "Altın set (eğitime girmeyen 18 elle yazılmış mail) Macro-F1; "
                    f"artifact {student_metrics.get('artifact_bytes', 0) // 1024} KB, "
                    "6 kategori."
                ),
            }
        )

        finetuned_metrics = metrics.get("adapter4_finetuned")
        if finetuned_metrics:
            from .classifier import _finetuned_available

            finetuned_routing = active == "finetuned" or (
                active == "auto" and _finetuned_available()
            )
            adapters_payload.append(
                {
                    "name": "Adapter-4",
                    "type": "Fine-tune DistilBERT (çok dilli)",
                    "status": "production-en"
                    if finetuned_routing
                    else "evaluated-not-in-production",
                    "macro_f1": finetuned_metrics.get("macro_f1"),
                    "accuracy": finetuned_metrics.get("accuracy"),
                    "report": "ml/EVALUATION.json (adapter4_finetuned)",
                    "url": "https://huggingface.co/distilbert-base-multilingual-cased",
                }
            )

        dataset_info = evaluation.get("dataset") or {
            "name": "Sentetik değerlendirme seti (ml/dataset.py)",
            "size": 13,
            "per_class": {
                "Frontend Developer": 3,
                "Backend Developer": 3,
                "Data Scientist": 3,
                "Network Engineer": 2,
                "Sınıflandırılmamış": 2,
            },
            "note": "EVALUATION.json bulunamadı; yedek bilgi gösteriliyor.",
        }

        # Sistem bilgisi (işlem günlüğü sayfası teknik kartı)
        from django import VERSION as DJANGO_VERSION
        from django.conf import settings as dj_settings
        from django.db import connection

        from accounts.models import User
        from companies.models import Company

        from .models import (
            ApplicationAttachment,
            ApplicationNote,
            ProcessingEvent,
        )

        db_engine = dj_settings.DATABASES["default"]["ENGINE"]
        db_label = (
            "PostgreSQL"
            if "postgresql" in db_engine
            else "SQLite"
            if "sqlite" in db_engine
            else connection.vendor
        )
        attachment_bytes = (
            ApplicationAttachment.objects.filter(
                application__company_id=request.user.company_id
            ).aggregate(total=Sum("size"))["total"]
            or 0
        )
        system_info = {
            "database": {
                "engine": db_label,
                "vendor": connection.vendor,
                "django_version": ".".join(str(v) for v in DJANGO_VERSION),
                "python_version": platform.python_version(),
                "counts": {
                    "applications": total,
                    "users": User.objects.filter(company_id=request.user.company_id).count(),
                    "companies": Company.objects.filter(id=request.user.company_id).count(),
                    "attachments": ApplicationAttachment.objects.filter(
                        application__company_id=request.user.company_id
                    ).count(),
                    "attachment_bytes": attachment_bytes,
                    "notes": ApplicationNote.objects.filter(
                        application__company_id=request.user.company_id
                    ).count(),
                    "processing_events": ProcessingEvent.objects.filter(
                        application__company_id=request.user.company_id
                    ).count(),
                    "history_entries": PredictionHistory.objects.filter(
                        application__company_id=request.user.company_id
                    ).count(),
                },
            },
            "stack": [
                {"label": "Backend", "value": "Django 6.1 + DRF 3.18 (Python)"},
                {"label": "Kimlik", "value": "JWT (access 60 dk, refresh 7 gün, rotasyonlu ve iptal edilebilir)"},
                {"label": "Frontend", "value": "SvelteKit (Svelte 5) + Capacitor 9"},
                {"label": "Mobil", "value": "Android APK (imzalı release üretildi)"},
                {"label": "Depolama", "value": "Yerel disk (media/) — CV ekleri"},
                {"label": "Senkron", "value": "IMAP UID-tabanlı artımlı çekme, tekillik: şirket+Message-ID"},
                {"label": "Barındırma (demo)", "value": "Docker Compose: PostgreSQL 16 + backend + GreenMail"},
            ],
            "links": [
                {"label": "Veri seti (Hugging Face)", "url": "https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english"},
                {"label": "Adapter-2 modeli (HF)", "url": "https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"},
                {"label": "Eğitim scripti", "path": "ml/evaluate_real.py"},
                {"label": "Model artifact", "path": "backend/ml_artifacts/tfidf_adapter3.joblib"},
                {"label": "Kural sınıflandırıcı", "path": "backend/applications/classifier.py"},
            ],
        }

        response_model = model_cards[card_key]
        response_adapter_name = active_name
        mapped_counts = dataset_info.get("mapped_counts") or {}
        hr_categories = categories_for("hr")
        default_distribution = [
            {
                "key": category["color_key"],
                "label": category["label"],
                "count": int(mapped_counts.get(category["code"], 0) or 0),
            }
            for category in hr_categories
        ]
        response_dataset = {
            "name": dataset_info.get("name"),
            "source_url": dataset_info.get("source_url"),
            "license": dataset_info.get("license"),
            "size": dataset_info.get("mapped_samples", dataset_info.get("size")),
            "train_size": dataset_info.get("train_size"),
            "test_size": dataset_info.get("test_size"),
            "per_class": dataset_info.get("mapped_counts") or dataset_info.get("per_class"),
            "label_distribution": default_distribution if mapped_counts else None,
            "note": dataset_info.get("note"),
        }
        if profile == "student":
            from .taxonomy import categories_for as _cats_for

            student_categories = _cats_for("student")
            student_labels = [c["label"] for c in student_categories]
            response_adapter_name = "Adapter-5 (öğrenci TF-IDF)"
            response_model = {
                "adapter": "Adapter-5",
                "name": "Öğrenci Gelen Kutusu TF-IDF + LR",
                "version": "5.0",
                "type": "TF-IDF (word 1-2 + char_wb 3-5) + LogisticRegression",
                "description": (
                    "Üniversite gelen kutusu külliyatı (432 sentetik Türkçe mail, "
                    "6 kategori) üzerinde eğitildi. Eğitime girmeyen elle yazılmış "
                    "18 mailde Macro-F1 0.943. Eşik 0.35 altı Sınıflandırılmamış."
                ),
                "categories": student_labels,
            }
            per_class = {
                code: (student_metrics.get("samples_per_category") or 72)
                for code in [
                    "EXAM_GRADES",
                    "ASSIGNMENT",
                    "CAREER_INTERNSHIP",
                    "CLUB_EVENT",
                    "ADMIN_NOTICE",
                    "NOISE_PROMO",
                ]
            }
            response_dataset = {
                "name": "Sentetik üniversite gelen kutusu külliyatı",
                "source_url": None,
                "license": None,
                "size": student_metrics.get("total_samples", 432),
                "train_size": student_metrics.get("train_size"),
                "test_size": student_metrics.get("test_size"),
                "per_class": per_class,
                "label_distribution": [
                    {
                        "key": category["color_key"],
                        "label": category["label"],
                        "count": int(per_class.get(category["code"], 0)),
                    }
                    for category in student_categories
                ],
                "note": (
                    "Külliyat sentetiktir; altın set Macro-F1 "
                    f"{(student_metrics.get('gold_eval') or {}).get('macro_f1', 0)} "
                    "(eğitime girmeyen elle yazılmış set)."
                ),
            }
        elif profile == "custom":
            custom_categories = categories_for_company(request.user.company)
            response_adapter_name = "Adapter-6 (özel hibrit)"
            response_model = {
                "adapter": "Adapter-6",
                "name": "Özel Çalışma Alanı — kural + TF-IDF + Sürükle-Öğren",
                "version": "6.0 (şirkete özel)",
                "type": "Kural + TF-IDF hibrit sınıflandırıcı",
                "description": (
                    "Özel şeritleriniz, anahtar kelime/kural tanımlarınız ve "
                    "Kanban'da sürüklediğiniz düzeltmelerle çalışır. Her düzeltme "
                    "modeli anında güçlendirir; eşik altı Sınıflandırılmamış kalır."
                ),
                "categories": [c["label"] for c in custom_categories] or ["Sınıflandırılmamış"],
            }
            response_dataset = {
                "name": "Şirkete özel çalışma alanı şeritleri",
                "source_url": None,
                "license": None,
                "size": len(custom_categories),
                "per_class": {c["code"]: 0 for c in custom_categories},
                "label_distribution": [
                    {
                        "key": c.get("color_key") or "unclassified",
                        "label": c["label"],
                        "count": 0,
                    }
                    for c in custom_categories
                ],
                "note": (
                    "Özel profil: kategori tabanını Şeritler ve kurallar bölümünden "
                    "siz tanımlarsınız; Sürükle-Öğren düzeltmeleri bu profilde sayılır."
                ),
            }

        return Response(
            {
                "active_adapter": response_adapter_name,
                "active_adapter_key": active,
                "model": response_model,
                "adapters": adapters_payload,
                "system": system_info,
                "dataset": response_dataset,
                "live_stats": {
                    "total_applications": total,
                    "classified": classified,
                    "unclassified": total - classified,
                    "manual_corrections": manual_corrections,
                    "last_sync_at": last_sync_at,
                },
            }
        )
