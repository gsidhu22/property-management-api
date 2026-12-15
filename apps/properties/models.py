from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.functions import Lower

from apps.common.models import TimeStampedModel


class Property(TimeStampedModel):
    name = models.CharField(max_length=255)
    address = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.name


class Unit(TimeStampedModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        OCCUPIED = "occupied", "Occupied"

    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="units")
    unit_number = models.CharField(max_length=50)
    monthly_rent = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
        help_text="Derived from contracts; maintained by the contracts domain.",
    )

    class Meta:
        ordering = ["property_id", "unit_number"]
        constraints = [
            models.UniqueConstraint(
                models.F("property"),
                Lower("unit_number"),
                name="properties_unit_number_ci_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(monthly_rent__gt=0), name="properties_unit_rent_positive"
            ),
        ]

    def __str__(self):
        return f"{self.property.name} - {self.unit_number}"
