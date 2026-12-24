"""Sergi standı köprüsü: ziyaretçi QR'ı → büyük ekran.

Admin uçları (şirketin admin'i):
    GET  /api/applications/stand/status/
    POST /api/applications/stand/toggle/   {enabled, rotate?}
    POST /api/applications/stand/clear/

Public uçlar (AllowAny, 30/dk, token ile):
    GET  /api/applications/stand/<token>/
    POST /api/applications/stand/<token>/submit/
"""

import secrets
import uuid
from types import SimpleNamespace

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from companies.models import Company

from mailbox.filters import build_message_filter

from .classifier import adapter_label, classify
from .extraction import extract_structured
from .models import EmailApplication, PredictionHistory, ProcessingEvent
from .statuses import default_status_key
from .taxonomy import categories_for_company, is_valid_company_category
from .views import _delete_storage_refs, _file_ref, _log_pipeline_events


def _require_admin(request):
    role_code = getattr(request.user.role, "code", None) if request.user.role else None
    if role_code != "admin":
        return Response(
            {"detail": "Bu işlem yalnızca şirket yöneticisine açıktır."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


def _new_token():
    # 12 karakter URL-safe (sergi QR'ı için kısa ve okunabilir)
    return secrets.token_urlsafe(9)[:12]


def _stand_count(company):
    return EmailApplication.objects.filter(
        company=company, source=EmailApplication.Source.STAND
    ).count()


class StandStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        company = request.user.company
        return Response(
            {
                "enabled": company.stand_enabled,
                "token": company.stand_token,
                "stand_count": _stand_count(company),
            }
        )


class StandToggleSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    rotate = serializers.BooleanField(required=False, default=False)


class StandToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        serializer = StandToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enabled = serializer.validated_data["enabled"]
        rotate = serializer.validated_data.get("rotate", False)

        company = request.user.company
        if enabled and (not company.stand_token or rotate):
            company.stand_token = _new_token()
        company.stand_enabled = enabled
        company.save(update_fields=["stand_enabled", "stand_token"])

        return Response(
            {
                "enabled": company.stand_enabled,
                "token": company.stand_token,
                "stand_count": _stand_count(company),
            }
        )


class StandClearView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        qs = EmailApplication.objects.filter(
            company=request.user.company,
            source=EmailApplication.Source.STAND,
        )
        # delete() cascade satırları da sayar; sözleşme başvuru sayısıdır
        deleted = qs.count()
        qs.delete()
        return Response({"deleted": deleted})


class StandCardDeleteView(APIView):
    """DELETE: sergi kartını kaldırır. Yalnızca source="stand" kayıtları silinir."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        denied = _require_admin(request)
        if denied:
            return denied
        application = EmailApplication.objects.filter(
            id=pk, company=request.user.company
        ).first()
        if application is None:
            return Response({"detail": "Başvuru bulunamadı."}, status=404)
        if application.source != EmailApplication.Source.STAND:
            return Response(
                {"detail": "Yalnızca sergi ziyaretçisi kartları kaldırılabilir."},
                status=status.HTTP_403_FORBIDDEN,
            )
        application.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _company_for_token(token):
    return (
        Company.objects.filter(stand_token=token, stand_enabled=True).first()
        if token
        else None
    )


class StandInfoView(APIView):
    """Public: aktif profil ve kategori listesi (ziyaretçi formu için)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "stand"

    def get(self, request, token):
        company = _company_for_token(token)
        if company is None:
            return Response({"detail": "Sergi gönderimi kapalı."}, status=404)
        return Response(
            {
                "company_name": company.name,
                "profile": company.workspace_profile,
                "categories": [
                    {
                        "code": c["code"],
                        "label": c["label"],
                        "description": c.get("description", ""),
                        "color_key": c["color_key"],
                        "keywords": c.get("keywords", []),
                    }
                    for c in categories_for_company(company)
                ],
            }
        )


class StandSubmitSerializer(serializers.Serializer):
    sender_name = serializers.CharField(
        max_length=60, required=False, allow_blank=True, default=""
    )
    subject = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    body = serializers.CharField(max_length=3000, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if not attrs.get("subject", "").strip() and not attrs.get("body", "").strip():
            raise serializers.ValidationError("Konu veya mesaj alanlarından biri zorunludur.")
        return attrs


class StandSubmitView(APIView):
    """Public: ziyaretçi mesajını gerçek boru hattından geçirip kaydeder."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "stand"

    def post(self, request, token):
        company = _company_for_token(token)
        if company is None:
            return Response({"detail": "Sergi gönderimi kapalı."}, status=404)

        serializer = StandSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        sender_name = (data.get("sender_name") or "").strip() or "Sergi Ziyaretçisi"
        subject = data.get("subject", "").strip() or "(konusuz ziyaretçi mesajı)"
        body = data.get("body", "")
        clean = body.strip()
        classification_text = f"{subject}\n{clean}"
        profile = company.workspace_profile
        message_filter = build_message_filter(company)
        skipped, _filter_reason = message_filter.evaluate(
            SimpleNamespace(
                sender_email="ziyaretci@sergi.local",
                subject=subject,
                clean_text=clean,
                body_text=body,
                attachment_text="",
                attachments=[],
            )
        )
        if skipped:
            category, confidence, reasons, decision_trace = "", 0.0, [], None
        else:
            from .decision import build_decision

            category, confidence, reasons, decision_trace = build_decision(
                classification_text,
                profile=profile,
                company=company,
                sender="ziyaretci@sergi.local",
            )
            if not is_valid_company_category(company, category):
                category, confidence, reasons = "", 0.0, []
        extracted = extract_structured(classification_text)
        adapter = adapter_label(classification_text, profile)

        with transaction.atomic():
            application = EmailApplication.objects.create(
                company=company,
                status=default_status_key(company),
                sender_name=sender_name[:60],
                sender_email="ziyaretci@sergi.local",
                subject=subject[:200],
                body_text=body,
                clean_text=clean,
                predicted_category=category,
                confidence_score=confidence if category else None,
                prediction_reason=reasons,
                extracted_data=extracted,
                source=EmailApplication.Source.STAND,
                decision_trace=decision_trace,
                message_id=f"<stand-{uuid.uuid4().hex}@sergi.local>",
                sent_at=timezone.now(),
            )
            _log_pipeline_events(
                application,
                source_label="stand",
                received_detail={"channel": "stand", "sender_name": sender_name},
                classified_detail={
                    "adapter": adapter,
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
            )

        return Response(
            {
                "id": application.id,
                "predicted_category": category,
                "confidence_score": confidence if category else None,
                "adapter_used": adapter,
                "reasons": reasons,
            },
            status=status.HTTP_201_CREATED,
        )


class ExhibitionResetView(APIView):
    """POST: sergi geçmişini ve test/ziyaretçi kartlarını temizler.

    IMAP ve manuel başvurular korunur; terminal/aktivite geçmişi, TEST ve STAND
    kaynaklı kartlar (ek dosyalarıyla) silinir. Yalnızca şirket admini.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        company = request.user.company
        demo_sources = (EmailApplication.Source.TEST, EmailApplication.Source.STAND)
        applications = list(
            EmailApplication.objects.filter(company=company, source__in=demo_sources)
            .prefetch_related("attachments")
        )
        file_refs = []
        for application in applications:
            for attachment in application.attachments.all():
                ref = _file_ref(attachment.file)
                if ref is not None:
                    file_refs.append(ref)
        with transaction.atomic():
            events_deleted, _ = ProcessingEvent.objects.filter(
                Q(company=company) | Q(application__company=company)
            ).delete()
            card_count = len(applications)
            if applications:
                EmailApplication.objects.filter(
                    id__in=[application.id for application in applications]
                ).delete()
            if file_refs:
                transaction.on_commit(lambda: _delete_storage_refs(file_refs))
        return Response(
            {
                "cleared_events": events_deleted,
                "cleared_cards": card_count,
            }
        )
