from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from club import views
from club.auth_views import DocumentedTokenCreateView, DocumentedTokenDestroyView

router = DefaultRouter()
for prefix, view in [
    ("players", views.PlayerViewSet),
    ("games", views.GameViewSet),
    ("venues", views.VenueViewSet),
    ("meetings", views.MeetingViewSet),
    ("participations", views.ParticipationViewSet),
    ("rounds", views.RoundViewSet),
    ("results", views.ResultViewSet),
]:
    router.register(prefix, view)
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/auth/", include("djoser.urls")),
    re_path(r"^api/auth/token/login/?$", DocumentedTokenCreateView.as_view(), name="login"),
    re_path(r"^api/auth/token/logout/?$", DocumentedTokenDestroyView.as_view(), name="logout"),
    path("api/analytics/", views.AnalyticsView.as_view()),
    path("api/analytics/popular-games/", views.PopularGamesView.as_view()),
    path("api/analytics/meeting-occupancy/", views.MeetingOccupancyView.as_view()),
    path("api/analytics/player-attendance/", views.PlayerAttendanceView.as_view()),
    path("api/analytics/leaderboard/", views.LeaderboardView.as_view()),
    path("api/", include(router.urls)),
    path("api-auth/", include("rest_framework.urls")),
]
