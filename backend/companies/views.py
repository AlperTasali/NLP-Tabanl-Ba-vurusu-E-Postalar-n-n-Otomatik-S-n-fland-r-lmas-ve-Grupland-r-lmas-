from django.http import Http404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from applications.demo import demo_guard

from .models import Company
from .serializers import CompanySerializer


class CompanyDetailView(generics.RetrieveUpdateAPIView):
    """Yalnızca kullanıcının kendi şirketi. Başka şirket 404 döner (varlık gizlenir).

    ``workspace_profile`` yalnızca admin rolüyle değiştirilebilir.
    """

    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    def update(self, request, *args, **kwargs):
        if "workspace_profile" in request.data:
            denied = demo_guard(request)
            if denied:
                return denied
            role_code = getattr(request.user.role, "code", None) if request.user.role else None
            if role_code != "admin":
                return Response(
                    {"workspace_profile": ["Bu alanı yalnızca şirket yöneticisi değiştirebilir."]},
                    status=status.HTTP_403_FORBIDDEN,
                )
        return super().update(request, *args, **kwargs)

    def get_object(self):
        company_id = getattr(self.request.user, "company_id", None)
        try:
            company = Company.objects.get(id=company_id)
        except (Company.DoesNotExist, ValueError, TypeError):
            raise Http404("Şirket bulunamadı.")
        if company.id != self.kwargs.get("pk"):
            raise Http404("Şirket bulunamadı.")
        return company
