from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.common.exceptions import ConflictError

from . import services
from .exceptions import InvalidContractDates, UnitAlreadyBooked
from .filters import ContractFilter
from .models import Contract
from .serializers import ContractCreateSerializer, ContractSerializer


@extend_schema(tags=["contracts"])
class ContractListCreateView(generics.ListCreateAPIView):
    """List contracts (filter with `?active=true`) or book a unit for a member."""

    filterset_class = ContractFilter
    ordering_fields = ["id", "start_date", "end_date", "total_value"]
    search_fields = ["member__full_name", "member__email", "unit__unit_number"]

    def get_queryset(self):
        return Contract.objects.select_related("member", "unit__property")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ContractCreateSerializer
        return ContractSerializer

    @extend_schema(
        request=ContractCreateSerializer,
        responses={
            201: ContractSerializer,
            400: OpenApiResponse(description="Validation error"),
            409: OpenApiResponse(description="Unit already booked for overlapping dates"),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = ContractCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            contract = services.create_contract(
                **serializer.validated_data, created_by=request.user
            )
        except InvalidContractDates as exc:
            raise ValidationError({"end_date": [str(exc)]}) from exc
        except UnitAlreadyBooked as exc:
            raise ConflictError(
                str(exc),
                code="unit_already_booked",
                details={"conflicting_contract_id": exc.conflicting_contract_id},
            ) from exc
        return Response(ContractSerializer(contract).data, status=status.HTTP_201_CREATED)
