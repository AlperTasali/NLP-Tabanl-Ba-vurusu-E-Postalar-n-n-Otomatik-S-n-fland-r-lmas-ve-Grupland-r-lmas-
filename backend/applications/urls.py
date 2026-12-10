from django.urls import path

from .views import (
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
        "",
        EmailApplicationListCreateView.as_view(),
        name="application-list-create",
    ),
    path(
        "<int:pk>/",
        EmailApplicationDetailView.as_view(),
        name="application-detail",
    ),
]
