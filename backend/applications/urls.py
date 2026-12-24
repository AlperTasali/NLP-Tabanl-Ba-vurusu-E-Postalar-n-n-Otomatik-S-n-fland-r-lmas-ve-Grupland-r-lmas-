from django.urls import path

from .analytics import AnalyticsView
from .status_views import (
    ApplicationStatusDetailView,
    ApplicationStatusListCreateView,
)
from .stand import (
    ExhibitionResetView,
    StandCardDeleteView,
    StandClearView,
    StandInfoView,
    StandStatusView,
    StandSubmitView,
    StandToggleView,
)
from .views import (
    ActivityFeedView,
    DiscoverView,
    TaxonomyView,
    ApplicationAttachmentDownloadView,
    ApplicationHistoryView,
    ApplicationNotesView,
    ApplicationsBulkView,
    ApplicationsExportView,
    ApplicationsSummaryView,
    EmailApplicationDetailView,
    EmailApplicationListCreateView,
    ProcessingLogView,
)

urlpatterns = [
    # Stant köprüsü: özel yollar <token> yakalayıcısından ÖNCE gelmeli
    path(
        "exhibition/reset/",
        ExhibitionResetView.as_view(),
        name="exhibition-reset",
    ),
    path("stand/status/", StandStatusView.as_view(), name="stand-status"),
    path("stand/toggle/", StandToggleView.as_view(), name="stand-toggle"),
    path("stand/clear/", StandClearView.as_view(), name="stand-clear"),
    path(
        "stand/<int:pk>/",
        StandCardDeleteView.as_view(),
        name="stand-card-delete",
    ),
    path("stand/<str:token>/", StandInfoView.as_view(), name="stand-info"),
    path(
        "stand/<str:token>/submit/",
        StandSubmitView.as_view(),
        name="stand-submit",
    ),
    path(
        "analytics/",
        AnalyticsView.as_view(),
        name="application-analytics",
    ),
    path(
        "summary/",
        ApplicationsSummaryView.as_view(),
        name="application-summary",
    ),
    path(
        "statuses/",
        ApplicationStatusListCreateView.as_view(),
        name="application-status-list",
    ),
    path(
        "statuses/<int:pk>/",
        ApplicationStatusDetailView.as_view(),
        name="application-status-detail",
    ),
    path(
        "taxonomy/",
        TaxonomyView.as_view(),
        name="application-taxonomy",
    ),
    path(
        "discover/",
        DiscoverView.as_view(),
        name="application-discover",
    ),
    path(
        "activity/",
        ActivityFeedView.as_view(),
        name="application-activity",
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
        "<int:pk>/processing-log/",
        ProcessingLogView.as_view(),
        name="application-processing-log",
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
