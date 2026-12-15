from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.services import get_staff_group
from apps.contracts import services as contract_services
from apps.contracts.models import Contract
from apps.members.models import Member
from apps.properties.models import Property, Unit

User = get_user_model()

DEMO_EMAIL = "admin@example.com"
DEMO_PASSWORD = "admin12345!"


class Command(BaseCommand):
    help = "Create a demo superuser plus sample properties, units, members and contracts."

    @transaction.atomic
    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            email=DEMO_EMAIL, defaults={"is_staff": True, "is_superuser": True}
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        user.groups.add(get_staff_group())

        if Property.objects.exists():
            self.stdout.write("Data already present; skipped sample data.")
            self._summary()
            return

        today = timezone.localdate()
        tower = Property.objects.create(
            name="Marina Tower", address="10 Marina Blvd, Singapore 018983", created_by=user
        )
        loft = Property.objects.create(
            name="Orchard Lofts", address="238 Orchard Rd, Singapore 238851", created_by=user
        )
        units = [
            Unit.objects.create(property=tower, unit_number="01-01", monthly_rent=Decimal("2800")),
            Unit.objects.create(property=tower, unit_number="01-02", monthly_rent=Decimal("3100")),
            Unit.objects.create(property=tower, unit_number="02-01", monthly_rent=Decimal("3500")),
            Unit.objects.create(property=loft, unit_number="A", monthly_rent=Decimal("1900")),
            Unit.objects.create(property=loft, unit_number="B", monthly_rent=Decimal("2100")),
        ]
        members = [
            Member.objects.create(full_name="Alice Tan", email="alice.tan@example.com"),
            Member.objects.create(full_name="Ben Lim", email="ben.lim@example.com"),
            Member.objects.create(full_name="Chloe Ng", email="chloe.ng@example.com"),
        ]

        bookings = [
            # (member, unit, start offset days, length days, custom rent)
            (members[0], units[0], -90, 365, None),  # active
            (members[1], units[1], -30, 180, Decimal("2950")),  # active, negotiated rent
            (members[2], units[3], -400, 300, None),  # expired
            (members[2], units[3], 30, 365, None),  # upcoming
        ]
        for member, unit, offset, length, rent in bookings:
            start = today + timedelta(days=offset)
            contract_services.create_contract(
                member=member,
                unit=unit,
                start_date=start,
                end_date=start + timedelta(days=length - 1),
                monthly_rent=rent,
                created_by=user,
            )

        self.stdout.write(self.style.SUCCESS("Sample data created."))
        self._summary()

    def _summary(self):
        self.stdout.write(
            f"Properties: {Property.objects.count()}, Units: {Unit.objects.count()}, "
            f"Members: {Member.objects.count()}, Contracts: {Contract.objects.count()} "
            f"(active: {Contract.objects.active().count()})"
        )
        self.stdout.write(f"Login: {DEMO_EMAIL} / {DEMO_PASSWORD}  (API and /admin)")
