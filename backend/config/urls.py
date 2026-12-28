from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.analytics.dashboard import DashboardView
from apps.matching.simulator import SimulatorView

from .catalogs import RoleCatalog, SkillCatalog
from .health import HealthView, ReadinessView

urlpatterns = [
    path("api/v1/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/v1/simulator/", SimulatorView.as_view(), name="simulator"),
    path("api/v1/", include("apps.assessments.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/profile/", include("apps.profiles.urls")),
    path("api/v1/resumes/", include("apps.resumes.urls")),
    path("api/v1/jobs/", include("apps.jobs.urls")),
    path("api/v1/matches/", include("apps.matching.urls")),
    path("api/v1/roadmaps/", include("apps.roadmaps.urls")),
    path("api/v1/roles/", RoleCatalog.as_view(), name="role-catalog"),
    path("api/v1/skills/", SkillCatalog.as_view(), name="skill-catalog"),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/health/live/", HealthView.as_view(), name="health-live"),
    path("api/v1/health/ready/", ReadinessView.as_view(), name="health-ready"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
