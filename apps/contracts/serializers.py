from decimal import Decimal

from rest_framework import serializers

from apps.members.models import Member
from apps.properties.models import Unit

from .models import Contract


class ContractMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["id", "full_name", "email"]


class ContractUnitSerializer(serializers.ModelSerializer):
    property_id = serializers.IntegerField(read_only=True)
    property_name = serializers.CharField(source="property.name", read_only=True)

    class Meta:
        model = Unit
        fields = ["id", "unit_number", "property_id", "property_name"]


class ContractSerializer(serializers.ModelSerializer):
    """Read representation of a contract."""

    member = ContractMemberSerializer(read_only=True)
    unit = ContractUnitSerializer(read_only=True)
    billable_months = serializers.IntegerField(read_only=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Contract
        fields = [
            "id",
            "member",
            "unit",
            "start_date",
            "end_date",
            "monthly_rent",
            "billable_months",
            "total_value",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_is_active(self, obj) -> bool:
        return obj.is_active()


class ContractCreateSerializer(serializers.Serializer):
    """Input for booking a unit. ``monthly_rent`` defaults to the unit's rent."""

    member_id = serializers.PrimaryKeyRelatedField(queryset=Member.objects.all(), source="member")
    unit_id = serializers.PrimaryKeyRelatedField(queryset=Unit.objects.all(), source="unit")
    start_date = serializers.DateField()
    end_date = serializers.DateField(help_text="Inclusive: the tenant's last day.")
    monthly_rent = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
        allow_null=True,
        help_text="Defaults to the unit's monthly rent.",
    )

    def validate(self, attrs):
        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError(
                {"end_date": "End date must be on or after the start date."}
            )
        return attrs
