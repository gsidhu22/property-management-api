import django_filters

from .models import Contract


class ContractFilter(django_filters.FilterSet):
    active = django_filters.BooleanFilter(
        method="filter_active",
        label="Only contracts in effect today (true) or not in effect today (false).",
    )
    unit = django_filters.NumberFilter(field_name="unit_id")
    member = django_filters.NumberFilter(field_name="member_id")
    property = django_filters.NumberFilter(field_name="unit__property_id")

    class Meta:
        model = Contract
        fields = ["active", "unit", "member", "property"]

    def filter_active(self, queryset, name, value):
        return queryset.active() if value else queryset.inactive()
