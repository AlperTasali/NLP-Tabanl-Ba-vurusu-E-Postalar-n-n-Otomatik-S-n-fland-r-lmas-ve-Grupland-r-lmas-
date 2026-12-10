from django.http import Http404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Company
from .serializers import CompanySerializer


class CompanyDetailView(generics.RetrieveUpdateAPIView):
    """Yalnızca kullanıcının kendi şirketi. Başka şirket 404 döner (varlık gizlenir)."""

    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        company_id = getattr(self.request.user, "company_id", None)
        try:
            company = Company.objects.get(id=company_id)
        except (Company.DoesNotExist, ValueError, TypeError):
            raise Http404("Şirket bulunamadı.")
        if company.id != self.kwargs.get("pk"):
            raise Http404("Şirket bulunamadı.")
        return company
