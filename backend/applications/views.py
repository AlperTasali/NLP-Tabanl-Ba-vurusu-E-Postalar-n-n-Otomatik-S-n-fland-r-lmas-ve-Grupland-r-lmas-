import csv
import uuid
from collections import Counter

from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from mailbox.imap_service import clean_text

from .classifier import classify
from .extraction import extract_structured
from .models import (
    ApplicationAttachment,
    ApplicationNote,
    EmailApplication,
    PredictionHistory,
)
from .serializers import (
    ApplicationNoteSerializer,
    BulkUpdateSerializer,
    EmailApplicationDetailSerializer,
    EmailApplicationSerializer,
    EmailApplicationUpdateSerializer,
    PredictionHistorySerializer,
    TestEmailSerializer,
)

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
    return EmailApplication.objects.filter(company_id=company_id)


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
        qs = qs.filter(sent_at__date__gte=date_from)
    date_to = params.get("date_to")
    if date_to:
        qs = qs.filter(sent_at__date__lte=date_to)

    ordering = params.get("ordering")
    if ordering in ORDERING_WHITELIST:
        qs = qs.order_by(ordering, "-id")

    return qs


def _record_history(instance, old_status, old_manual, actor):
    """Durum/kategori değişimini history'ye tek kayıt olarak yazar."""
    changed_status = instance.status != old_status
    changed_category = instance.manual_category != old_manual
    if not (changed_status or changed_category):
        return None
    kind = (
        PredictionHistory.Kind.MANUAL
        if changed_category
        else PredictionHistory.Kind.STATUS
    )
    return PredictionHistory.objects.create(
        application=instance,
        kind=kind,
        old_category=old_manual,
        new_category=instance.manual_category,
        old_status=old_status,
        new_status=instance.status,
        actor=actor,
    )


def _classify_and_extract(subject, clean, body_text):
    classification_text = f"{subject}\n{clean or body_text}"
    category, confidence, reasons = classify(classification_text)
    return category, confidence, reasons, extract_structured(classification_text)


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
        category, confidence, reasons, extracted = _classify_and_extract(
            subject, clean, body_text
        )

        application = serializer.save(
            company_id=company_id,
            clean_text=clean,
            predicted_category=category,
            confidence_score=confidence if category else None,
            prediction_reason=reasons,
            extracted_data=extracted,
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
        updated = serializer.save()
        _record_history(updated, old_status, old_manual, self.request.user)

    def perform_destroy(self, instance):
        # Ek dosyalarını storage'dan da kaldır (KVKK silme bütünlüğü)
        for attachment in instance.attachments.all():
            if attachment.file:
                attachment.file.delete(save=False)
        instance.delete()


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
        serializer = BulkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        qs = _company_queryset(request).filter(id__in=data["ids"])
        updated = 0
        skipped = len(data["ids"]) - qs.count()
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
        for app in qs.iterator():
            extracted = app.extracted_data or {}
            writer.writerow(
                [
                    app.id,
                    app.subject,
                    app.sender_name,
                    app.sender_email,
                    extracted.get("phone") or "",
                    app.sent_at.isoformat() if app.sent_at else "",
                    app.status,
                    app.predicted_category,
                    app.manual_category,
                    app.confidence_score if app.confidence_score is not None else "",
                    ";".join(extracted.get("skills") or []),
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
        ).iterator():
            effective = "" if manual == "unclassified" else (manual or predicted)
            if effective:
                category_counts[effective] += 1
            else:
                unclassified += 1

        last_sync_at = None
        config = getattr(request.user.company, "imap_config", None)
        if config is not None:
            last_sync_at = config.last_sync_at

        return Response(
            {
                "total": qs.count(),
                "by_category": dict(category_counts),
                "by_status": dict(status_counts),
                "unclassified": unclassified,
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
        category, confidence, reasons, extracted = _classify_and_extract(
            subject, clean, body_text
        )

        application = EmailApplication.objects.create(
            company_id=company_id,
            sender_name=data["name"],
            sender_email=data["email"],
            subject=subject,
            body_text=body_text,
            clean_text=clean,
            predicted_category=category,
            confidence_score=confidence if category else None,
            prediction_reason=reasons,
            extracted_data=extracted,
            message_id=f"<test-{uuid.uuid4().hex}@local>",
            sent_at=timezone.now(),
        )
        PredictionHistory.objects.create(
            application=application,
            kind=PredictionHistory.Kind.AUTO,
            new_category=category,
            confidence_score=confidence if category else None,
            actor=request.user,
        )

        return Response(
            EmailApplicationDetailSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )
