from django.contrib import admin

from .models import Property, Unit


class UnitInline(admin.TabularInline):
    model = Unit
    extra = 0
    fields = ["unit_number", "monthly_rent", "status"]
    readonly_fields = ["status"]


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "address", "created_at"]
    search_fields = ["name", "address"]
    readonly_fields = ["created_by", "created_at", "updated_at"]
    inlines = [UnitInline]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ["id", "property", "unit_number", "monthly_rent", "status"]
    list_filter = ["status", "property"]
    search_fields = ["unit_number", "property__name"]
    list_select_related = ["property"]
    readonly_fields = ["status", "created_at", "updated_at"]
