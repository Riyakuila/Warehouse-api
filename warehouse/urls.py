from django.urls import path
from .views import (
    AdminUserDetailView,
    AdminUserListCreateView,
    AuditorDashboardView,
    LoadPalletView,
    LoginView,
    MeView,
    ShuttleStatusView,
    UnloadPalletView,
    WarehouseMapView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("warehouse/map/", WarehouseMapView.as_view(), name="warehouse-map"),
    path("warehouse/load/", LoadPalletView.as_view(), name="warehouse-load"),
    path("warehouse/unload/", UnloadPalletView.as_view(), name="warehouse-unload"),
    path("shuttle/", ShuttleStatusView.as_view(), name="shuttle-status"),
    path("auditor/dashboard/", AuditorDashboardView.as_view(), name="auditor-dashboard"),
    path("admin/users/", AdminUserListCreateView.as_view(), name="admin-users"),
    path("admin/users/<int:user_id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
]