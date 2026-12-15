from django.db.models import Count
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics

from .filters import UnitFilter
from .models import Property, Unit
from .serializers import PropertyDetailSerializer, PropertySerializer, UnitSerializer


@extend_schema(tags=["properties"])
class PropertyListCreateView(generics.ListCreateAPIView):
    """List all properties or create a new one."""

    serializer_class = PropertySerializer
    search_fields = ["name", "address"]
    ordering_fields = ["id", "name", "created_at"]

    def get_queryset(self):
        return Property.objects.annotate(units_count=Count("units")).order_by("id")

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        instance.units_count = 0  # a brand-new property has no units yet


@extend_schema(tags=["properties"])
class PropertyDetailView(generics.RetrieveAPIView):
    """Retrieve a property together with its units."""

    serializer_class = PropertyDetailSerializer
    lookup_url_kwarg = "property_id"

    def get_queryset(self):
        return Property.objects.annotate(units_count=Count("units")).prefetch_related("units")


@extend_schema(tags=["units"])
class PropertyUnitCreateView(generics.CreateAPIView):
    """Create a unit under the given property."""

    serializer_class = UnitSerializer

    def get_property(self):
        if not hasattr(self, "_property"):
            self._property = get_object_or_404(Property, pk=self.kwargs["property_id"])
        return self._property

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if "property_id" in self.kwargs:
            context["property"] = self.get_property()
        return context

    def perform_create(self, serializer):
        serializer.save(property=self.get_property())


@extend_schema(tags=["units"])
class UnitListView(generics.ListAPIView):
    """List units across all properties. Filter with `?status=available|occupied`."""

    serializer_class = UnitSerializer
    queryset = Unit.objects.all()
    filterset_class = UnitFilter
    search_fields = ["unit_number", "property__name"]
    ordering_fields = ["id", "unit_number", "monthly_rent"]
