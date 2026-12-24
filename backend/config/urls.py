from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.common.views import APIRootView

urlpatterns = [
    path("", APIRootView.as_view(), name="api-root"),
    path("admin/", admin.site.urls),
    # OpenAPI Schema & Docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    # API v1
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/profile/", include("apps.students.urls")),
    path("api/v1/", include("apps.careers.urls")),
    path("api/v1/", include("apps.roadmap.urls")),
    path("api/v1/", include("apps.academics.urls")),
    path("api/v1/", include("apps.resumes.urls")),
    path("api/v1/", include("apps.jobs.urls")),
    path("api/v1/", include("apps.interviews.urls")),
    path("api/v1/github/", include("apps.github_portfolio.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/", include("apps.institutional.urls")),
]
