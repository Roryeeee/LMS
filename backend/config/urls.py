from django.contrib import admin
from django.urls import include, path

from circulation.cron import nightly
from .health import healthz, readyz

urlpatterns = [
    path("api/healthz", healthz),
    path("api/readyz", readyz),
    path("api/cron/nightly", nightly),
    path("admin/", admin.site.urls),
    path("api/", include("catalog.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("circulation.urls")),
]
