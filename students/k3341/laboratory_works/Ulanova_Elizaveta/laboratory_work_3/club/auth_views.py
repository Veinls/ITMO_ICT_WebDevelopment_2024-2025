from djoser.views import TokenCreateView, TokenDestroyView
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers


class DocumentedTokenCreateView(TokenCreateView):
    @extend_schema(
        responses={200: inline_serializer("AuthToken", {"auth_token": serializers.CharField()})}
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class DocumentedTokenDestroyView(TokenDestroyView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
