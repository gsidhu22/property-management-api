from django import forms
from django.contrib import admin
from django.utils import timezone

from . import services
from .models import Contract


class ContractAdminForm(forms.ModelForm):
    """Lets staff leave monthly rent blank to default to the unit's rent.

    Overlap and date-order checks come from the model's database constraints,
    which Django validates on the form before saving.
    """

    class Meta:
        model = Contract
        fields = ["member", "unit", "start_date", "end_date", "monthly_rent"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["monthly_rent"].required = False
        self.fields["monthly_rent"].help_text = "Leave blank to use the unit's monthly rent."

    def clean(self):
        cleaned = super().clean()
        unit = cleaned.get("unit")
        if cleaned.get("monthly_rent") in (None, "") and unit is not None:
            cleaned["monthly_rent"] = unit.monthly_rent
        return cleaned


class ActiveListFilter(admin.SimpleListFilter):
    title = "active today"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return [("true", "Active"), ("false", "Inactive")]

    def queryset(self, request, queryset):
        if self.value() == "true":
            return queryset.active()
        if self.value() == "false":
            return queryset.inactive()
        return queryset


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    form = ContractAdminForm
    list_display = [
        "id",
        "member",
        "unit",
        "start_date",
        "end_date",
        "monthly_rent",
        "total_value",
        "active_today",
    ]
    list_filter = [ActiveListFilter, "unit__property"]
    search_fields = ["member__full_name", "member__email", "unit__unit_number"]
    list_select_related = ["member", "unit__property"]
    autocomplete_fields = ["member", "unit"]
    readonly_fields = ["total_value", "created_by", "created_at", "updated_at"]
    date_hierarchy = "start_date"

    @admin.display(boolean=True, description="Active")
    def active_today(self, obj):
        return obj.is_active(timezone.localdate())

    # Contracts are immutable once signed (matching the API): create or delete only.
    def has_change_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        created = services.create_contract(
            member=obj.member,
            unit=obj.unit,
            start_date=obj.start_date,
            end_date=obj.end_date,
            monthly_rent=obj.monthly_rent,
            created_by=request.user,
        )
        obj.pk = created.pk
        obj.total_value = created.total_value

    def delete_model(self, request, obj):
        services.delete_contract(obj)

    def delete_queryset(self, request, queryset):
        for contract in queryset:
            services.delete_contract(contract)
