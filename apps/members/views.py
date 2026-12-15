from drf_spectacular.utils import extend_schema
from rest_framework import generics

from .models import Member
from .serializers import MemberSerializer


@extend_schema(tags=["members"])
class MemberListCreateView(generics.ListCreateAPIView):
    """List all members (tenants) or create a new one. Search with `?search=`."""

    serializer_class = MemberSerializer
    queryset = Member.objects.all()
    search_fields = ["full_name", "email"]
    ordering_fields = ["id", "full_name", "created_at"]
