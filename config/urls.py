from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("crm/", include("crm.urls")),
    path("", include("site_public.urls")),
]
