from django.http import Http404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from applications.demo import demo_guard

from .models import Company
from .serializers import CompanySerializer


class CompanyDetailView(generics.RetrieveUpdateAPIView):
    """Yalnızca kullanıcının kendi şirketi. Başka şirket 404 döner (varlık gizlenir).

    - ``workspace_profile`` yalnızca admin rolüyle değiştirilebilir (demo hesabında kilitli).
    - ``name``, ``tax_number`` ve ``is_active`` yalnızca admin tarafından değiştirilebilir;
      diğer kullanıcılar iletişim alanlarını (e-posta/telefon/adres) güncelleyebilir.
    """

    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    @staticmethod
    def _same_value(current, incoming):
        if isinstance(current, bool):
            if isinstance(incoming, str):
                incoming = incoming.strip().lower() in ('1', 'true', 'yes', 'on')
            return bool(incoming) == current
        return str(current if current is not None else '').strip() == str(
            incoming if incoming is not None else ''
        ).strip()

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        old_profile = instance.workspace_profile
        role_code = getattr(request.user.role, "code", None) if request.user.role else None
        is_admin = role_code == "admin"

        if "workspace_profile" in request.data:
            denied = demo_guard(request)
            if denied:
                return denied
            if not is_admin:
                return Response(
                    {"workspace_profile": ["Bu alanı yalnızca şirket yöneticisi değiştirebilir."]},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if not is_admin:
            protected = ("name", "tax_number", "is_active")
            changed = [
                field
                for field in protected
                if field in request.data
                and not self._same_value(getattr(instance, field), request.data.get(field))
            ]
            if changed:
                return Response(
                    {
                        "detail": "Şirket adı, vergi no ve aktiflik yalnızca şirket yöneticisi tarafından değiştirilebilir.",
                        "fields": changed,
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        response = super().update(request, *args, **kwargs)
        if response.status_code == 200 and "workspace_profile" in request.data:
            instance.refresh_from_db()
            if instance.workspace_profile != old_profile:
                if instance.workspace_template:
                    instance.workspace_template = ""
                    instance.save(update_fields=["workspace_template"])
                from applications.reclassify import reclassify_company_applications
                from applications.statuses import apply_status_preset

                apply_status_preset(instance, actor=request.user)
                reclassify_company_applications(instance)
        return response

    def get_object(self):
        company_id = getattr(self.request.user, "company_id", None)
        try:
            company = Company.objects.get(id=company_id)
        except (Company.DoesNotExist, ValueError, TypeError):
            raise Http404("Şirket bulunamadı.")
        if company.id != self.kwargs.get("pk"):
            raise Http404("Şirket bulunamadı.")
        return company
