from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    EmailApplicationViewSet,
    ImapSettingsView,
    ImapSyncView,
    ImapTestConnectionView,
)

router = DefaultRouter()
router.register("emails", EmailApplicationViewSet, basename="email")

urlpatterns = [
    path("mailbox/settings/", ImapSettingsView.as_view(), name="imap-settings"),
    path(
        "mailbox/test-connection/",
        ImapTestConnectionView.as_view(),
        name="imap-test-connection",
    ),
    path("mailbox/sync/", ImapSyncView.as_view(), name="imap-sync"),
    path("", include(router.urls)),
]
