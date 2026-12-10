from django.urls import path

from .views import (
    ApplicationAttachmentDownloadView,
    ApplicationHistoryView,
    ApplicationNotesView,
    ApplicationsBulkView,
    ApplicationsExportView,
    ApplicationsSummaryView,
    EmailApplicationDetailView,
    EmailApplicationListCreateView,
)

urlpatterns = [
    path(
        "summary/",
        ApplicationsSummaryView.as_view(),
        name="application-summary",
    ),
    path(
        "export/",
        ApplicationsExportView.as_view(),
        name="application-export",
    ),
    path(
        "bulk/",
        ApplicationsBulkView.as_view(),
        name="application-bulk",
    ),
    path(
        "",
        EmailApplicationListCreateView.as_view(),
        name="application-list-create",
    ),
    path(
        "<int:pk>/",
        EmailApplicationDetailView.as_view(),
        name="application-detail",
    ),
    path(
        "<int:pk>/history/",
        ApplicationHistoryView.as_view(),
        name="application-history",
    ),
    path(
        "<int:pk>/notes/",
        ApplicationNotesView.as_view(),
        name="application-notes",
    ),
    path(
        "<int:pk>/attachments/<int:aid>/download/",
        ApplicationAttachmentDownloadView.as_view(),
        name="application-attachment-download",
    ),
]
