from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import LoginSerializer, RegisterSerializer


@extend_schema(tags=["auth"])
class RegisterView(generics.CreateAPIView):
    """Register a new staff user."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []


@extend_schema(tags=["auth"])
class LoginView(TokenObtainPairView):
    """Exchange email + password for a JWT access/refresh token pair."""

    serializer_class = LoginSerializer


@extend_schema(tags=["auth"])
class RefreshView(TokenRefreshView):
    """Exchange a refresh token for a new access token."""
