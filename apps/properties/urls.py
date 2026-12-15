from django.urls import path

from .views import PropertyDetailView, PropertyListCreateView, PropertyUnitCreateView, UnitListView

urlpatterns = [
    path("properties", PropertyListCreateView.as_view(), name="property-list"),
    path("properties/<int:property_id>", PropertyDetailView.as_view(), name="property-detail"),
    path(
        "properties/<int:property_id>/units",
        PropertyUnitCreateView.as_view(),
        name="property-unit-create",
    ),
    path("units", UnitListView.as_view(), name="unit-list"),
]
