from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from . import views

app_name = "api"

urlpatterns = [
    path("auth/token/", obtain_auth_token, name="token"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("countries/", views.CountryListView.as_view(), name="country-list"),
    path("countries/<int:pk>/", views.CountryDetailView.as_view(), name="country-detail"),
    path(
        "countries/<int:pk>/dashboard/",
        views.CountryDashboardView.as_view(),
        name="country-dashboard",
    ),
    path("records/", views.RecordListCreateView.as_view(), name="record-list"),
    path("users/", views.UserListView.as_view(), name="user-list"),
]
