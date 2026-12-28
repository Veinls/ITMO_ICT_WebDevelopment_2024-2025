from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view
from rest_framework.response import Response
from warriors import views


@api_view(["GET"])
def api_root(request):
    return Response(
        {
            "skills": request.build_absolute_uri("/api/skills/"),
            "professions": request.build_absolute_uri("/api/professions/"),
            "warriors": request.build_absolute_uri("/api/warriors/"),
            "warriors_with_professions": request.build_absolute_uri("/api/warriors/professions/"),
            "warriors_with_skills": request.build_absolute_uri("/api/warriors/skills/"),
        }
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api_root),
    path("api/skills/", views.SkillAPIView.as_view()),
    path("api/professions/", views.ProfessionListCreateAPIView.as_view()),
    path("api/professions/create/", views.ProfessionCreateAPIView.as_view()),
    path("api/warriors/", views.WarriorListCreateAPIView.as_view()),
    path("api/warriors/basic/", views.WarriorAPIView.as_view()),
    path("api/warriors/professions/", views.WarriorProfessionListAPIView.as_view()),
    path("api/warriors/skills/", views.WarriorSkillListAPIView.as_view()),
    path("api/warriors/<int:pk>/", views.WarriorDetailAPIView.as_view()),
    path("api-auth/", include("rest_framework.urls")),
]
