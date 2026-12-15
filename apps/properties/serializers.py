from rest_framework import serializers

from .models import Property, Unit


class UnitSerializer(serializers.ModelSerializer):
    property_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Unit
        fields = [
            "id",
            "property_id",
            "unit_number",
            "monthly_rent",
            "status",
            "created_at",
            "updated_at",
        ]
        # Status is derived from contracts, never set directly by clients.
        read_only_fields = ["id", "property_id", "status", "created_at", "updated_at"]

    def validate_unit_number(self, value):
        value = value.strip()
        property_obj = self.context["property"]
        if Unit.objects.filter(property=property_obj, unit_number__iexact=value).exists():
            raise serializers.ValidationError(
                "A unit with this number already exists in this property."
            )
        return value


class PropertySerializer(serializers.ModelSerializer):
    units_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Property
        fields = ["id", "name", "address", "units_count", "created_at", "updated_at"]
        read_only_fields = ["id", "units_count", "created_at", "updated_at"]


class PropertyDetailSerializer(PropertySerializer):
    units = UnitSerializer(many=True, read_only=True)

    class Meta(PropertySerializer.Meta):
        fields = PropertySerializer.Meta.fields + ["units"]
