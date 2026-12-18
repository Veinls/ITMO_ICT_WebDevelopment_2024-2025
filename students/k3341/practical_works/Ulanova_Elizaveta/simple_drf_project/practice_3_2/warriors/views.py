from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Profession, Skill, Warrior
from .serializers import (
    ProfessionSerializer,
    SkillSerializer,
    WarriorReadSerializer,
    WarriorWriteSerializer,
)


def warrior_queryset():
    return (
        Warrior.objects.select_related("profession")
        .prefetch_related("skill", "skill_levels__skill")
        .order_by("id")
    )


class SkillAPIView(APIView):
    """GET/POST на основе APIView, как в первом задании практики."""

    def get(self, request):
        return Response({"Skills": SkillSerializer(Skill.objects.order_by("id"), many=True).data})

    def post(self, request):
        data = request.data
        if isinstance(data, dict):
            data = data.get("skill", data)
        serializer = SkillSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProfessionCreateAPIView(APIView):
    def post(self, request):
        data = request.data
        if isinstance(data, dict):
            data = data.get("profession", data)
        serializer = ProfessionSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProfessionListCreateAPIView(generics.ListCreateAPIView):
    queryset = Profession.objects.order_by("id")
    serializer_class = ProfessionSerializer


class WarriorAPIView(APIView):
    def get(self, request):
        return Response({"Warriors": WarriorReadSerializer(warrior_queryset(), many=True).data})


class WarriorListCreateAPIView(generics.ListCreateAPIView):
    def get_queryset(self):
        return warrior_queryset()

    def get_serializer_class(self):
        return WarriorReadSerializer if self.request.method == "GET" else WarriorWriteSerializer


class WarriorProfessionListAPIView(generics.ListAPIView):
    serializer_class = WarriorReadSerializer

    def get_queryset(self):
        return warrior_queryset()


class WarriorSkillListAPIView(generics.ListAPIView):
    serializer_class = WarriorReadSerializer

    def get_queryset(self):
        return warrior_queryset()


class WarriorDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return warrior_queryset()

    def get_serializer_class(self):
        return WarriorReadSerializer if self.request.method == "GET" else WarriorWriteSerializer
