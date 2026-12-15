from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

api_patterns = [
    path("auth/", include("apps.accounts.urls")),
    path("", include("apps.properties.urls")),
    path("", include("apps.members.urls")),
    path("", include("apps.contracts.urls")),
    path("schema", SpectacularAPIView.as_view(permission_classes=[AllowAny]), name="schema"),
    path(
        "docs",
        SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]),
        name="swagger-ui",
    ),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(api_patterns)),
]

admin.site.site_header = "Property Management Admin"
admin.site.site_title = "Property Management"
