from django.contrib import admin
from django.urls import include, path

from applications.views import TestEmailView

from .views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/health/", health_check),
    path("api/companies/", include("companies.urls")),
    path("api/applications/", include("applications.urls")),
    path("api/test-emails/", TestEmailView.as_view(), name="test-email"),
    path("api/", include("mailbox.urls")),
]
