"""Özel çalışma alanı atölyesi: şerit/kural CRUD, filtre ayarları, şablonlar."""

from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import WorkspaceCategory, WorkspaceSettings

MAX_CATEGORIES = 8
COLOR_KEYS = [
    "frontend", "backend", "mobile", "data", "devops", "qa", "uiux", "network",
    "exam", "assignment", "career", "club", "admin", "noise", "unclassified",
]


class WorkspaceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkspaceCategory
        fields = [
            "id",
            "code",
            "label",
            "description",
            "color_key",
            "keywords",
            "sender_patterns",
            "position",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "code", "created_at", "updated_at"]

    def validate_label(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Şerit adı zorunludur.")
        return value[:60]

    def validate_color_key(self, value):
        if value not in COLOR_KEYS:
            return "unclassified"
        return value

    def validate_keywords(self, value):
        return [str(v).strip()[:40] for v in (value or []) if str(v).strip()][:20]

    def validate_sender_patterns(self, value):
        return [str(v).strip().lower()[:80] for v in (value or []) if str(v).strip()][:20]


class WorkspaceSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkspaceSettings
        fields = [
            "allowed_domains",
            "blocked_patterns",
            "require_attachment",
            "confidence_threshold",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def validate_confidence_threshold(self, value):
        if not 0.20 <= value <= 0.80:
            raise serializers.ValidationError("Eşik 0.20 ile 0.80 arasında olmalıdır.")
        return round(value, 2)

    def validate_allowed_domains(self, value):
        return [str(v).strip().lower()[:120] for v in (value or []) if str(v).strip()][:20]

    def validate_blocked_patterns(self, value):
        return [str(v).strip().lower()[:120] for v in (value or []) if str(v).strip()][:20]


def _company(request):
    return request.user.company


class WorkspaceCategoriesView(generics.ListCreateAPIView):
    serializer_class = WorkspaceCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WorkspaceCategory.objects.filter(company=_company(self.request))

    def perform_create(self, serializer):
        company = _company(self.request)
        existing = WorkspaceCategory.objects.filter(company=company)
        if existing.count() >= MAX_CATEGORIES:
            raise serializers.ValidationError(
                {"detail": f"En fazla {MAX_CATEGORIES} şerit tanımlanabilir."}
            )
        used = set(existing.values_list("code", flat=True))
        number = next(n for n in range(1, MAX_CATEGORIES + 1) if f"CUSTOM_{n}" not in used)
        serializer.save(
            company=company, code=f"CUSTOM_{number}", position=number
        )


class WorkspaceCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = WorkspaceCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WorkspaceCategory.objects.filter(company=_company(self.request))

    def destroy(self, request, *args, **kwargs):
        from .demo import is_demo_user

        category = self.get_object()
        remaining = WorkspaceCategory.objects.filter(
            company=_company(request)
        ).exclude(id=category.id).count()
        if is_demo_user(request.user) and remaining < 2:
            return Response(
                {"detail": "Demo hesabında en az 2 şerit kalmalıdır."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class WorkspaceSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings, _ = WorkspaceSettings.objects.get_or_create(company=_company(request))
        return Response(WorkspaceSettingsSerializer(settings).data)

    def patch(self, request):
        settings, _ = WorkspaceSettings.objects.get_or_create(company=_company(request))
        serializer = WorkspaceSettingsSerializer(settings, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


TEMPLATES = {
    "freelancer": {
        "name": "Freelancer & Müşteri",
        "description": "Serbest çalışan için müşteri, teklif, fatura ve destek şeritleri.",
        "categories": [
            {"label": "Müşteri", "description": "Müşteri talepleri ve soruları", "color_key": "frontend", "keywords": ["müşteri", "talep", "soru"], "sender_patterns": []},
            {"label": "Teklif", "description": "Yeni iş teklifi ve revizyonlar", "color_key": "data", "keywords": ["teklif", "quote", "fiyat"], "sender_patterns": []},
            {"label": "Fatura", "description": "Fatura, ödeme ve muhasebe", "color_key": "backend", "keywords": ["fatura", "ödeme", "invoice"], "sender_patterns": ["@bank"]},
            {"label": "Destek", "description": "Teknik destek talepleri", "color_key": "qa", "keywords": ["hata", "destek", "bug"], "sender_patterns": []},
            {"label": "Gürültü", "description": "Bülten ve kampanyalar", "color_key": "unclassified", "keywords": ["kampanya", "indirim", "bülten"], "sender_patterns": ["no-reply", "newsletter"]},
        ],
        "settings": {"allowed_domains": [], "blocked_patterns": ["no-reply", "newsletter"], "require_attachment": False, "confidence_threshold": 0.35},
    },
    "ecommerce": {
        "name": "E-Ticaret & Finans",
        "description": "Sipariş, iade, ödeme ve pazarlama mailleri için düzen.",
        "categories": [
            {"label": "Sipariş", "description": "Sipariş ve kargo bildirimleri", "color_key": "network", "keywords": ["sipariş", "kargo", "order"], "sender_patterns": []},
            {"label": "İade", "description": "İade ve değişim talepleri", "color_key": "backend", "keywords": ["iade", "değişim", "refund"], "sender_patterns": []},
            {"label": "Ödeme", "description": "Fatura ve ödeme", "color_key": "data", "keywords": ["ödeme", "fatura", "payment"], "sender_patterns": []},
            {"label": "Pazarlama", "description": "Kampanya ve bülten", "color_key": "uiux", "keywords": ["kampanya", "indirim", "bülten"], "sender_patterns": ["no-reply"]},
        ],
        "settings": {"allowed_domains": [], "blocked_patterns": ["unsubscribe", "newsletter"], "require_attachment": False, "confidence_threshold": 0.4},
    },
    "club": {
        "name": "Öğrenci Kulübü Yönetimi",
        "description": "Etkinlik, üye, sponsor ve resmi yazışmalar.",
        "categories": [
            {"label": "Etkinlik", "description": "Etkinlik planı ve duyurular", "color_key": "club", "keywords": ["etkinlik", "hackathon", "seminer"], "sender_patterns": []},
            {"label": "Üye", "description": "Üyelik başvuruları", "color_key": "frontend", "keywords": ["üye", "kayıt", "başvuru"], "sender_patterns": []},
            {"label": "Sponsor", "description": "Sponsorluk görüşmeleri", "color_key": "data", "keywords": ["sponsor", "bütçe", "destek"], "sender_patterns": []},
            {"label": "Resmi", "description": "Okul yönetimi yazışmaları", "color_key": "admin", "keywords": ["öğrenci işleri", "rektörlük", "onay"], "sender_patterns": ["@uni.edu.tr"]},
        ],
        "settings": {"allowed_domains": [], "blocked_patterns": ["reklam"], "require_attachment": False, "confidence_threshold": 0.3},
    },
    "github": {
        "name": "GitHub & Geliştirici Akışı",
        "description": "PR, issue, CI bildirimleri ve güvenlik uyarıları.",
        "categories": [
            {"label": "Pull Request", "description": "PR inceleme ve birleştirme", "color_key": "frontend", "keywords": ["pull request", "pr ", "merge"], "sender_patterns": ["github.com"]},
            {"label": "Issue", "description": "Hata ve görev kayıtları", "color_key": "backend", "keywords": ["issue", "bug", "görev"], "sender_patterns": []},
            {"label": "CI/CD", "description": "Build ve dağıtım bildirimleri", "color_key": "devops", "keywords": ["build", "deploy", "pipeline", "failed"], "sender_patterns": ["actions"]},
            {"label": "Güvenlik", "description": "Dependabot ve zafiyetler", "color_key": "qa", "keywords": ["vulnerability", "security", "dependabot"], "sender_patterns": []},
        ],
        "settings": {"allowed_domains": ["github.com", "noreply.github.com"], "blocked_patterns": [], "require_attachment": False, "confidence_threshold": 0.35},
    },
}


class WorkspaceTemplatesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            [
                {
                    "key": key,
                    "name": value["name"],
                    "description": value["description"],
                    "categories": [c["label"] for c in value["categories"]],
                }
                for key, value in TEMPLATES.items()
            ]
        )


class WorkspaceTemplateApplyView(APIView):
    """POST: şablonu uygular (mevcut özel şeritleri değiştirir, ayarları yazar)."""

    permission_classes = [IsAuthenticated]

    def post(self, request, key):
        template = TEMPLATES.get(key)
        if template is None:
            return Response({"detail": "Şablon bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
        company = _company(request)
        with __import__("django.db", fromlist=["transaction"]).transaction.atomic():
            WorkspaceCategory.objects.filter(company=company).delete()
            for index, item in enumerate(template["categories"], start=1):
                WorkspaceCategory.objects.create(
                    company=company,
                    code=f"CUSTOM_{index}",
                    label=item["label"],
                    description=item.get("description", ""),
                    color_key=item.get("color_key", "unclassified"),
                    keywords=item.get("keywords", []),
                    sender_patterns=item.get("sender_patterns", []),
                    position=index,
                )
            settings, _ = WorkspaceSettings.objects.get_or_create(company=company)
            for field, value in template["settings"].items():
                setattr(settings, field, value)
            settings.save()
        return Response(
            {
                "applied": key,
                "categories": WorkspaceCategory.objects.filter(company=company).count(),
            }
        )
