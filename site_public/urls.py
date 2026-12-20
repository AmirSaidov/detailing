from django.urls import path

from . import views

app_name = "site_public"

urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("slots/", views.SlotsView.as_view(), name="slots"),
]
