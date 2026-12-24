"""Özel çalışma alanı atölyesi: şerit/kural CRUD, filtre ayarları, şablonlar."""

from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from companies.models import Company

from .models import (
    CategoryFeedback,
    WorkspaceCategory,
    WorkspaceSettings,
    WorkspaceTemplate,
)
from .reclassify import reclassify_company_applications
from .status_presets import STATUS_PRESETS
from .statuses import apply_status_preset, ensure_statuses, replace_statuses
from .taxonomy import HR_CATEGORIES, STUDENT_CATEGORIES


class IsWorkspaceAdmin(BasePermission):
    """Kiracı mutasyonları (şerit/kural/ayar/şablon) yalnızca şirket admini."""

    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        role = getattr(request.user, "role", None)
        return getattr(role, "code", None) == "admin"


def _require_admin(request):
    role = getattr(request.user, "role", None)
    if getattr(role, "code", None) != "admin":
        return Response(
            {"detail": "Bu işlem yalnızca şirket yöneticisine açıktır."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


def _allocate_code(company):
    """Şirket sayacını kilitleyip hiç kullanılmamış CUSTOM_n kodu üretir."""
    Company.objects.select_for_update().get(pk=company.pk)
    seq = (
        Company.objects.filter(pk=company.pk)
        .values_list("workspace_category_seq", flat=True)
        .first()
        or 0
    )
    number = seq + 1
    used = set(
        WorkspaceCategory.objects.filter(company=company).values_list("code", flat=True)
    )
    while f"CUSTOM_{number}" in used:
        number += 1
    Company.objects.filter(pk=company.pk).update(workspace_category_seq=number)
    company.workspace_category_seq = number
    return f"CUSTOM_{number}"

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
    permission_classes = [IsAuthenticated, IsWorkspaceAdmin]

    def get_queryset(self):
        return WorkspaceCategory.objects.filter(company=_company(self.request))

    def perform_create(self, serializer):
        company = _company(self.request)
        with transaction.atomic():
            # Şirket satırını kilitle: limit ve sıra sayımı yarışsız olsun.
            Company.objects.select_for_update().get(pk=company.pk)
            existing = WorkspaceCategory.objects.filter(company=company)
            count = existing.count()
            if count >= MAX_CATEGORIES:
                raise serializers.ValidationError(
                    {"detail": f"En fazla {MAX_CATEGORIES} şerit tanımlanabilir."}
                )
            code = _allocate_code(company)
            serializer.save(company=company, code=code, position=count + 1)


class WorkspaceCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = WorkspaceCategorySerializer
    permission_classes = [IsAuthenticated, IsWorkspaceAdmin]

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
        denied = _require_admin(request)
        if denied:
            return denied
        settings, _ = WorkspaceSettings.objects.get_or_create(company=_company(request))
        serializer = WorkspaceSettingsSerializer(settings, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


PROFILE_TEMPLATES = {
    "hr": {
        "name": "İK & Başvurular",
        "description": "Yazılım İK akışı: başvuru, mülakat, kabul ve ret şeritleri.",
        "profile": "hr",
        "categories": HR_CATEGORIES,
    },
    "student": {
        "name": "Üniversite Gelen Kutusu",
        "description": "Sınav, ödev, staj, kulüp ve idari duyurular için öğrenci profili.",
        "profile": "student",
        "categories": STUDENT_CATEGORIES,
    },
}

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
    "gaming": {
        "name": "Oyun & Dijital Mağaza",
        "description": "Steam, Epic Games ve benzeri platformların kampanya, fatura, güvenlik ve destek mailleri.",
        "categories": [
            {"label": "Kampanya & İndirim", "description": "Hafta sonu indirimi, ücretsiz oyun ve sezon kampanyaları", "color_key": "data", "keywords": ["indirim", "kampanya", "oyun", "ücretsiz", "ücretsiz oyun", "play store", "steam", "epic games", "fırsat", "sale", "promo"], "sender_patterns": ["steampowered", "epicgames", "humble"]},
            {"label": "Fatura & Makbuz", "description": "Satın alma, fatura, makbuz ve ödeme bildirimleri", "color_key": "backend", "keywords": ["fatura", "makbuz", "satın alma", "receipt", "purchase", "ödeme", "invoice"], "sender_patterns": ["steampowered", "epicgames"]},
            {"label": "Hesap & Güvenlik", "description": "Giriş kodu, şifre sıfırlama ve hesap güvenliği", "color_key": "qa", "keywords": ["doğrulama", "giriş kodu", "şifre", "güvenlik", "verification", "security", "sign in"], "sender_patterns": []},
            {"label": "Destek & İade", "description": "Destek talepleri, iade ve oyun anahtarı sorunları", "color_key": "uiux", "keywords": ["destek", "iade", "refund", "support", "bilet", "talep"], "sender_patterns": []},
            {"label": "Topluluk & Etkinlik", "description": "Turnuva, beta, etkinlik ve duyurular", "color_key": "club", "keywords": ["turnuva", "etkinlik", "topluluk", "beta", "duyuru", "event"], "sender_patterns": []},
        ],
        "settings": {"allowed_domains": [], "blocked_patterns": ["unsubscribe", "newsletter"], "require_attachment": False, "confidence_threshold": 0.35},
    },
    "campus": {
        "name": "Kampüs & Öğrenci İşleri",
        "description": "Sınav, ödev, staj, kulüp ve idari duyurular için öğrenci çalışma düzeni.",
        "categories": [
            {"label": "Sınav & Not", "description": "Vize, final, büt ve not duyuruları", "color_key": "exam", "keywords": ["vize", "final", "büt", "sınav", "not girişi", "obs"], "sender_patterns": ["@uni.edu.tr"]},
            {"label": "Ödev & Proje", "description": "Ödev, proje, laboratuvar ve teslim tarihleri", "color_key": "assignment", "keywords": ["ödev", "proje", "teslim", "laboratuvar", "rapor", "github"], "sender_patterns": []},
            {"label": "Staj & Kariyer", "description": "Staj, burs, kariyer fuarı ve iş fırsatları", "color_key": "career", "keywords": ["staj", "burs", "kariyer", "iş ilanı", "mülakat"], "sender_patterns": []},
            {"label": "Kulüp & Etkinlik", "description": "Kulüp, hackathon, seminer ve etkinlik duyuruları", "color_key": "club", "keywords": ["kulüp", "etkinlik", "hackathon", "seminer", "konser"], "sender_patterns": []},
            {"label": "İdari Duyuru", "description": "Ders kayıt, harç, tatil ve kampüs duyuruları", "color_key": "admin", "keywords": ["ders kayıt", "harç", "tatil", "yemekhane", "rektörlük", "öğrenci işleri"], "sender_patterns": []},
        ],
        "settings": {"allowed_domains": [], "blocked_patterns": ["unsubscribe", "newsletter"], "require_attachment": False, "confidence_threshold": 0.35},
    },
}


SETTINGS_FIELDS = (
    "allowed_domains",
    "blocked_patterns",
    "require_attachment",
    "confidence_threshold",
)


def _snapshot_workspace(company) -> dict:
    """Mevcut şerit, ayar ve durumları taşınabilir bir şablon sözlüğüne çevirir."""
    categories = list(
        WorkspaceCategory.objects.filter(company=company)
        .order_by("position", "id")
        .values(
            "label",
            "description",
            "color_key",
            "keywords",
            "sender_patterns",
        )
    )
    settings_obj = WorkspaceSettings.objects.filter(company=company).first()
    settings_data = (
        WorkspaceSettingsSerializer(settings_obj).data
        if settings_obj is not None
        else {
            "allowed_domains": [],
            "blocked_patterns": [],
            "require_attachment": False,
            "confidence_threshold": 0.35,
        }
    )
    statuses = [
        {"key": item.key, "label": item.label, "tone": item.tone}
        for item in ensure_statuses(company)
    ]
    return {
        "categories": categories,
        "settings": {field: settings_data[field] for field in SETTINGS_FIELDS},
        "statuses": statuses,
    }


def _apply_workspace_config(company, config: dict, actor=None) -> None:
    """Şablon sözlüğünü (şeritler, ayarlar, durumlar) şirkete uygular."""
    categories = config.get("categories") or []
    with transaction.atomic():
        WorkspaceCategory.objects.filter(company=company).delete()
        for index, item in enumerate(categories, start=1):
            code = _allocate_code(company)
            color_key = item.get("color_key", "unclassified")
            if color_key not in COLOR_KEYS:
                color_key = "unclassified"
            WorkspaceCategory.objects.create(
                company=company,
                code=code,
                label=str(item.get("label") or "Şerit")[:60],
                description=str(item.get("description") or ""),
                color_key=color_key,
                keywords=[str(v).strip()[:40] for v in (item.get("keywords") or []) if str(v).strip()][:20],
                sender_patterns=[str(v).strip().lower()[:80] for v in (item.get("sender_patterns") or []) if str(v).strip()][:20],
                position=index,
            )
        settings_obj, _ = WorkspaceSettings.objects.get_or_create(company=company)
        settings_data = config.get("settings") or {}
        serializer = WorkspaceSettingsSerializer(
            settings_obj,
            data={field: settings_data[field] for field in SETTINGS_FIELDS if field in settings_data},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        replace_statuses(
            company,
            config.get("statuses") or STATUS_PRESETS["custom"],
            actor=actor,
        )


class WorkspaceTemplateCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300, default="")

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("Şablon adı zorunludur.")
        return value[:60]


class WorkspaceTemplatePatchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=60)
    description = serializers.CharField(required=False, allow_blank=True, max_length=300)
    refresh = serializers.BooleanField(required=False, default=False)

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("Şablon adı zorunludur.")
        return value[:60]


def _template_summary(template: WorkspaceTemplate) -> dict:
    config = template.config or {}
    return {
        "id": template.id,
        "key": f"custom-{template.id}",
        "name": template.name,
        "description": template.description,
        "categories": [
            item.get("label", "") for item in (config.get("categories") or []) if item.get("label")
        ],
        "statuses": [
            item.get("label", "") for item in (config.get("statuses") or []) if item.get("label")
        ],
        "custom": True,
    }


class WorkspaceTemplatesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = _company(request)
        active = getattr(company, "workspace_template", "") or ""
        builtins = [
            {
                "key": key,
                "name": value["name"],
                "description": value["description"],
                "categories": [c["label"] for c in value["categories"]],
                "statuses": [label for _key, label, _tone in STATUS_PRESETS[key]],
                "custom": False,
                "active": active == key,
            }
            for key, value in {**PROFILE_TEMPLATES, **TEMPLATES}.items()
        ]
        custom = []
        for template in WorkspaceTemplate.objects.filter(company=company):
            summary = _template_summary(template)
            summary["active"] = active == summary["key"]
            custom.append(summary)
        return Response([*builtins, *custom])

    def post(self, request):
        denied = _require_admin(request)
        if denied:
            return denied
        company = _company(request)
        if not WorkspaceCategory.objects.filter(company=company).exists():
            return Response(
                {"detail": "Şablon kaydetmek için önce en az bir şerit tanımlayın."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = WorkspaceTemplateCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        template = WorkspaceTemplate.objects.create(
            company=company,
            name=serializer.validated_data["name"],
            description=serializer.validated_data.get("description", ""),
            config=_snapshot_workspace(company),
            created_by=request.user,
        )
        return Response(_template_summary(template), status=status.HTTP_201_CREATED)


class WorkspaceTemplateDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, pk):
        return WorkspaceTemplate.objects.filter(company=_company(request), pk=pk).first()

    def patch(self, request, pk):
        denied = _require_admin(request)
        if denied:
            return denied
        template = self._get(request, pk)
        if template is None:
            return Response({"detail": "Şablon bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
        serializer = WorkspaceTemplatePatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data.get("refresh"):
            if not WorkspaceCategory.objects.filter(company=_company(request)).exists():
                return Response(
                    {"detail": "Güncellemek için önce en az bir şerit tanımlayın."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            template.config = _snapshot_workspace(_company(request))
        if "name" in data:
            template.name = data["name"]
        if "description" in data:
            template.description = data["description"]
        template.save()
        return Response(_template_summary(template))

    def delete(self, request, pk):
        denied = _require_admin(request)
        if denied:
            return denied
        template = self._get(request, pk)
        if template is None:
            return Response({"detail": "Şablon bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
        company = _company(request)
        key = f"custom-{template.id}"
        with transaction.atomic():
            template.delete()
            if company.workspace_template == key:
                company.workspace_template = ""
                company.save(update_fields=["workspace_template"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class WorkspaceTemplateApplyView(APIView):
    """POST: yerleşik veya kullanıcının kaydettiği şablonu uygular."""

    permission_classes = [IsAuthenticated]

    def post(self, request, key):
        denied = _require_admin(request)
        if denied:
            return denied
        company = _company(request)
        if key in PROFILE_TEMPLATES:
            profile_template = PROFILE_TEMPLATES[key]
            with transaction.atomic():
                company.workspace_profile = profile_template["profile"]
                company.workspace_template = key
                company.save(update_fields=["workspace_profile", "workspace_template"])
                apply_status_preset(company, key, actor=request.user)
                reclassify_company_applications(company)
            return Response(
                {
                    "applied": key,
                    "profile": profile_template["profile"],
                    "categories": len(profile_template["categories"]),
                }
            )
        if key.startswith("custom-"):
            try:
                template_id = int(key.removeprefix("custom-"))
            except ValueError:
                template_id = None
            template = (
                WorkspaceTemplate.objects.filter(company=company, pk=template_id).first()
                if template_id is not None
                else None
            )
            if template is None:
                return Response({"detail": "Şablon bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
            config = template.config or {}
        else:
            template = TEMPLATES.get(key)
            if template is None:
                return Response({"detail": "Şablon bulunamadı."}, status=status.HTTP_404_NOT_FOUND)
            config = {
                "categories": template["categories"],
                "settings": template["settings"],
                "statuses": [
                    {"key": k, "label": label, "tone": tone}
                    for k, label, tone in STATUS_PRESETS[key]
                ],
            }
        if not (config.get("categories") or []):
            return Response(
                {"detail": "Bu şablonda uygulanacak şerit yok."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            _apply_workspace_config(company, config, actor=request.user)
            company.workspace_template = key
            update_fields = ["workspace_template"]
            if company.workspace_profile != "custom":
                company.workspace_profile = "custom"
                update_fields.append("workspace_profile")
            company.save(update_fields=update_fields)
            reclassify_company_applications(company)
        return Response(
            {
                "applied": key,
                "categories": WorkspaceCategory.objects.filter(company=company).count(),
            }
        )


class WorkspaceLearningResetView(APIView):
    """POST: şirketin öğrenilen tüm geri bildirim örneklerini temizler."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        company = _company(request)
        deleted, _details = CategoryFeedback.objects.filter(company=company).delete()
        return Response({"cleared": deleted})
