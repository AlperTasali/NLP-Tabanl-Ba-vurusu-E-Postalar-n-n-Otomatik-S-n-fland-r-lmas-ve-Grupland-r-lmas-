import uuid
from collections import Counter

from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from mailbox.imap_service import clean_text

from .classifier import classify
from .models import EmailApplication, PredictionHistory
from .serializers import (
    EmailApplicationDetailSerializer,
    EmailApplicationSerializer,
    EmailApplicationUpdateSerializer,
    TestEmailSerializer,
)


def _company_queryset(request):
    company_id = getattr(request.user, "company_id", None)
    if company_id is None:
        return EmailApplication.objects.none()
    return EmailApplication.objects.filter(company_id=company_id)


class EmailApplicationListCreateView(generics.ListCreateAPIView):
    """Liste (arama/filtrelerle) + oluşturma. Yalnızca kullanıcının şirketi."""

    serializer_class = EmailApplicationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = _company_queryset(self.request)
        params = self.request.query_params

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
                | Q(
                    Q(manual_category="")
                    & Q(predicted_category=category)
                )
            )

        date_from = params.get("date_from")
        if date_from:
            qs = qs.filter(sent_at__date__gte=date_from)
        date_to = params.get("date_to")
        if date_to:
            qs = qs.filter(sent_at__date__lte=date_to)

        return qs

    def perform_create(self, serializer):
        company_id = getattr(self.request.user, "company_id", None)
        if company_id is None:
            raise PermissionDenied("Kullanıcıya şirket atanmamış.")

        subject = serializer.validated_data.get("subject", "")
        body_text = serializer.validated_data.get("body_text", "")
        clean = serializer.validated_data.get("clean_text", "") or clean_text(body_text)
        category, confidence = classify(f"{subject}\n{clean or body_text}")

        application = serializer.save(
            company_id=company_id,
            clean_text=clean,
            predicted_category=category,
            confidence_score=confidence if category else None,
        )
        PredictionHistory.objects.create(
            application=application,
            kind=PredictionHistory.Kind.AUTO,
            new_category=category,
            confidence_score=confidence if category else None,
            actor=self.request.user,
        )


class EmailApplicationDetailView(generics.RetrieveUpdateAPIView):
    """Detay + PATCH (status / manual_category). Değişiklikler history'ye yazılır."""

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
        old_category = instance.manual_category

        updated = serializer.save()

        changed_status = updated.status != old_status
        changed_category = updated.manual_category != old_category
        if changed_status or changed_category:
            if changed_category and changed_status:
                kind = PredictionHistory.Kind.MANUAL
            elif changed_category:
                kind = PredictionHistory.Kind.MANUAL
            else:
                kind = PredictionHistory.Kind.STATUS
            PredictionHistory.objects.create(
                application=updated,
                kind=kind,
                old_category=old_category,
                new_category=updated.manual_category,
                old_status=old_status,
                new_status=updated.status,
                actor=self.request.user,
            )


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
        category, confidence = classify(f"{subject}\n{clean or body_text}")

        application = EmailApplication.objects.create(
            company_id=company_id,
            sender_name=data["name"],
            sender_email=data["email"],
            subject=subject,
            body_text=body_text,
            clean_text=clean,
            predicted_category=category,
            confidence_score=confidence if category else None,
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
