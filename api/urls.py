from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("countries/", views.CountryListView.as_view(), name="country-list"),
]
