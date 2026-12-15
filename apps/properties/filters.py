import django_filters

from .models import Unit


class UnitFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Unit.Status.choices)
    property = django_filters.NumberFilter(field_name="property_id")

    class Meta:
        model = Unit
        fields = ["status", "property"]
