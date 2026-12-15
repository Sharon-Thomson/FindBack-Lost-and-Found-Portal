from django.urls import path

from . import admin_views

urlpatterns = [
    path("", admin_views.admin_dashboard, name="admin_dashboard"),
    path("stats/", admin_views.admin_dashboard_stats, name="admin_dashboard_stats"),
    path("reports/", admin_views.admin_reports, name="admin_reports"),
    path("reports/<int:pk>/", admin_views.admin_report_detail, name="admin_report_detail"),
    path("reports/<int:pk>/edit/", admin_views.admin_report_edit, name="admin_report_edit"),
    path("reports/<int:pk>/status/", admin_views.admin_report_status, name="admin_report_status"),
    path("reports/<int:pk>/delete/", admin_views.admin_report_delete, name="admin_report_delete"),
    path("claims/", admin_views.admin_claims, name="admin_claims"),
    path("claims/<int:pk>/", admin_views.admin_claim_detail, name="admin_claim_detail"),
    path(
        "claims/<int:pk>/<str:decision>/",
        admin_views.admin_claim_decision,
        name="admin_claim_decision",
    ),
    path("users/", admin_views.admin_users, name="admin_users"),
    path("users/<int:pk>/", admin_views.admin_user_detail, name="admin_user_detail"),
    path("users/<int:pk>/delete/", admin_views.admin_user_delete, name="admin_user_delete"),
]
