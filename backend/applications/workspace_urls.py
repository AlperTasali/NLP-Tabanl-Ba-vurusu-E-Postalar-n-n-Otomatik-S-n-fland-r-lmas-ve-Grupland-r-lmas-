from django.urls import path

from .workspace import (
    WorkspaceCategoriesView,
    WorkspaceCategoryDetailView,
    WorkspaceSettingsView,
    WorkspaceTemplateApplyView,
    WorkspaceTemplatesView,
)

urlpatterns = [
    path("categories/", WorkspaceCategoriesView.as_view(), name="workspace-categories"),
    path(
        "categories/<int:pk>/",
        WorkspaceCategoryDetailView.as_view(),
        name="workspace-category-detail",
    ),
    path("settings/", WorkspaceSettingsView.as_view(), name="workspace-settings"),
    path("templates/", WorkspaceTemplatesView.as_view(), name="workspace-templates"),
    path(
        "templates/<str:key>/apply/",
        WorkspaceTemplateApplyView.as_view(),
        name="workspace-template-apply",
    ),
]
