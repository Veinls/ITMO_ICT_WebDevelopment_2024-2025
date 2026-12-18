from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from club import views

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
    path("api/auth/", include("djoser.urls")),
    path("api/auth/", include("djoser.urls.authtoken")),
    path("api/analytics/", views.AnalyticsView.as_view()),
    path("api/", include(router.urls)),
    path("api-auth/", include("rest_framework.urls")),
]
