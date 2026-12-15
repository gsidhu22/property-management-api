from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeBoundary, RangeOperators
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel

from . import pricing


class DateRange(models.Func):
    """SQL ``daterange(start, end, '[]')`` with both bounds inclusive."""

    function = "DATERANGE"
    output_field = DateRangeField()


class ContractQuerySet(models.QuerySet):
    def active(self, on: date | None = None):
        """Contracts in effect on the given day (default: today)."""
        on = on or timezone.localdate()
        return self.filter(start_date__lte=on, end_date__gte=on)

    def inactive(self, on: date | None = None):
        """Contracts not in effect on the given day: expired or not started yet."""
        on = on or timezone.localdate()
        return self.exclude(start_date__lte=on, end_date__gte=on)

    def overlapping(self, unit_id: int, start_date: date, end_date: date):
        """Contracts on the unit whose (inclusive) date range intersects the given one."""
        return self.filter(unit_id=unit_id, start_date__lte=end_date, end_date__gte=start_date)


class Contract(TimeStampedModel):
    """A member (tenant) renting a unit for an inclusive date range."""

    member = models.ForeignKey("members.Member", on_delete=models.PROTECT, related_name="contracts")
    unit = models.ForeignKey("properties.Unit", on_delete=models.PROTECT, related_name="contracts")
    start_date = models.DateField()
    end_date = models.DateField(help_text="Inclusive: the tenant's last day.")
    monthly_rent = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Snapshot of the rent at signing. Defaults to the unit's rent.",
    )
    total_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        editable=False,
        help_text="monthly_rent x billable months. Calculated automatically.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    objects = ContractQuerySet.as_manager()

    class Meta:
        ordering = ["-start_date", "-id"]
        indexes = [models.Index(fields=["start_date", "end_date"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="contracts_end_on_or_after_start",
                violation_error_message="End date must be on or after the start date.",
            ),
            models.CheckConstraint(
                condition=models.Q(monthly_rent__gt=0),
                name="contracts_rent_positive",
                violation_error_message="Monthly rent must be greater than zero.",
            ),
            # The real guarantee against double-booking: Postgres rejects any two
            # contracts on the same unit whose date ranges overlap, even under
            # concurrent requests.
            ExclusionConstraint(
                name="contracts_no_overlapping_bookings",
                expressions=[
                    ("unit", RangeOperators.EQUAL),
                    (
                        DateRange("start_date", "end_date", RangeBoundary(True, True)),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                violation_error_message="This unit is already booked for overlapping dates.",
            ),
        ]

    def __str__(self):
        return f"Contract #{self.pk}: {self.unit} ({self.start_date} to {self.end_date})"

    @property
    def billable_months(self) -> int:
        return pricing.billable_months(self.start_date, self.end_date)

    def is_active(self, on: date | None = None) -> bool:
        on = on or timezone.localdate()
        return self.start_date <= on <= self.end_date

    def save(self, *args, **kwargs):
        # Always derive the total from the authoritative inputs so it can never drift.
        self.total_value = pricing.total_contract_value(
            self.monthly_rent, self.start_date, self.end_date
        )
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "total_value" not in update_fields:
            kwargs["update_fields"] = {*update_fields, "total_value"}
        super().save(*args, **kwargs)
