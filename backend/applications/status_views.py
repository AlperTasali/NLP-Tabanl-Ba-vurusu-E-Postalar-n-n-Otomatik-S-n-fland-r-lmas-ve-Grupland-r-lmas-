"""Şirket bazlı başvuru durumu CRUD API'si."""

from django.db import transaction
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .demo import demo_guard
from .models import ApplicationStatus, EmailApplication, PredictionHistory
from .statuses import ensure_statuses, make_status_key


class ApplicationStatusSerializer(serializers.ModelSerializer):
    label = serializers.CharField(max_length=60)

    class Meta:
        model = ApplicationStatus
        fields = [
            "id",
            "key",
            "label",
            "tone",
            "position",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "key", "position", "created_at", "updated_at"]

    def validate_label(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("Durum adı zorunludur.")
        return value[:60]


def _require_admin(request):
    role = getattr(request.user, "role", None)
    if getattr(role, "code", None) != "admin":
        return Response(
            {"detail": "Bu işlem yalnızca şirket yöneticisine açıktır."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


class ApplicationStatusListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        statuses = ensure_statuses(request.user.company)
        return Response(ApplicationStatusSerializer(statuses, many=True).data)

    def post(self, request):
        denied = demo_guard(request) or _require_admin(request)
        if denied:
            return denied
        serializer = ApplicationStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = request.user.company
        statuses = ensure_statuses(company)
        next_position = max((item.position for item in statuses), default=0) + 1
        with transaction.atomic():
            item = ApplicationStatus.objects.create(
                company=company,
                key=make_status_key(company, serializer.validated_data["label"]),
                label=serializer.validated_data["label"],
                tone=serializer.validated_data.get("tone", ApplicationStatus.Tone.NEUTRAL),
                position=next_position,
            )
        return Response(ApplicationStatusSerializer(item).data, status=status.HTTP_201_CREATED)


class ApplicationStatusDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        denied = demo_guard(request) or _require_admin(request)
        if denied:
            return denied
        statuses = ensure_statuses(request.user.company)
        item = next((row for row in statuses if row.id == pk), None)
        if item is None:
            return Response({"detail": "Durum bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ApplicationStatusSerializer(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ApplicationStatusSerializer(item).data)

    def delete(self, request, pk):
        denied = demo_guard(request) or _require_admin(request)
        if denied:
            return denied
        company = request.user.company
        statuses = ensure_statuses(company)
        item = next((row for row in statuses if row.id == pk), None)
        if item is None:
            return Response({"detail": "Durum bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
        if len(statuses) <= 1:
            return Response(
                {"detail": "En az bir durum kalmalıdır."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        remaining = [row for row in statuses if row.id != pk]
        replacement = next((row for row in remaining if row.key == "new"), remaining[0])
        with transaction.atomic():
            affected = list(
                EmailApplication.objects.filter(company=company, status=item.key).only("id")
            )
            if affected:
                EmailApplication.objects.filter(
                    company=company, status=item.key
                ).update(status=replacement.key)
                PredictionHistory.objects.bulk_create(
                    [
                        PredictionHistory(
                            application_id=app.id,
                            kind=PredictionHistory.Kind.STATUS,
                            old_status=item.key,
                            new_status=replacement.key,
                            actor=request.user,
                        )
                        for app in affected
                    ]
                )
            item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
