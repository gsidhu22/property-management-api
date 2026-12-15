"""Contract use-cases. Views and the admin call these; they never write contracts directly."""

from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.members.models import Member
from apps.properties.models import Unit

from .exceptions import InvalidContractDates, UnitAlreadyBooked
from .models import Contract


@transaction.atomic
def create_contract(
    *,
    member: Member,
    unit: Unit,
    start_date: date,
    end_date: date,
    monthly_rent: Decimal | None = None,
    created_by=None,
    today: date | None = None,
) -> Contract:
    """Book ``unit`` for ``member`` between the given (inclusive) dates.

    * ``monthly_rent`` defaults to the unit's current rent.
    * Overlapping bookings for the unit are rejected (409 at the API layer).
    * The unit's status is refreshed afterwards.
    """
    if end_date < start_date:
        raise InvalidContractDates("End date must be on or after the start date.")

    # Lock the unit row so concurrent bookings of the same unit run one at a time.
    # The exclusion constraint is the final safety net if anything slips through.
    unit = Unit.objects.select_for_update().get(pk=unit.pk)

    conflict = Contract.objects.overlapping(unit.pk, start_date, end_date).first()
    if conflict is not None:
        raise UnitAlreadyBooked(conflict.pk)

    contract = Contract(
        member=member,
        unit=unit,
        start_date=start_date,
        end_date=end_date,
        monthly_rent=unit.monthly_rent if monthly_rent is None else monthly_rent,
        created_by=created_by,
    )
    try:
        with transaction.atomic():
            contract.save()
    except IntegrityError as exc:
        if "contracts_no_overlapping_bookings" in str(exc):
            raise UnitAlreadyBooked() from exc
        raise

    refresh_unit_status(unit, today=today)
    return contract


@transaction.atomic
def delete_contract(contract: Contract, *, today: date | None = None) -> None:
    unit = Unit.objects.select_for_update().get(pk=contract.unit_id)
    contract.delete()
    refresh_unit_status(unit, today=today)


def refresh_unit_status(unit: Unit, *, today: date | None = None) -> Unit:
    """Set the unit to occupied if a contract is active on ``today``, else available."""
    occupied = Contract.objects.active(today).filter(unit_id=unit.pk).exists()
    new_status = Unit.Status.OCCUPIED if occupied else Unit.Status.AVAILABLE
    if unit.status != new_status:
        unit.status = new_status
        unit.save(update_fields=["status", "updated_at"])
    return unit


def sync_unit_statuses(*, today: date | None = None) -> int:
    """Bring every unit's status in line with its contracts on ``today``.

    Statuses change with the calendar (contracts start and expire), so this is
    meant to run once a day (see the ``sync_unit_statuses`` management command).
    Returns the number of units updated.
    """
    now = timezone.now()
    active_unit_ids = Contract.objects.active(today).values("unit_id")
    occupied = (
        Unit.objects.filter(pk__in=active_unit_ids)
        .exclude(status=Unit.Status.OCCUPIED)
        .update(status=Unit.Status.OCCUPIED, updated_at=now)
    )
    freed = (
        Unit.objects.exclude(pk__in=active_unit_ids)
        .exclude(status=Unit.Status.AVAILABLE)
        .update(status=Unit.Status.AVAILABLE, updated_at=now)
    )
    return occupied + freed
