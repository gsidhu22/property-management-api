import threading
from datetime import date
from decimal import Decimal
from io import StringIO
from unittest import mock

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction

from apps.contracts import services
from apps.contracts.exceptions import InvalidContractDates, UnitAlreadyBooked
from apps.contracts.models import Contract, ContractQuerySet
from apps.members.tests.factories import MemberFactory
from apps.properties.models import Unit
from apps.properties.tests.factories import UnitFactory

from .factories import ContractFactory

TODAY = date(2026, 6, 15)


@pytest.mark.django_db
class TestDatabaseConstraints:
    def test_exclusion_constraint_blocks_overlaps_written_outside_the_service(self):
        existing = ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 6, 30))

        with pytest.raises(IntegrityError), transaction.atomic():
            ContractFactory(
                unit=existing.unit, start_date=date(2026, 6, 30), end_date=date(2026, 12, 31)
            )

    def test_check_constraint_blocks_inverted_dates(self):
        with pytest.raises(IntegrityError), transaction.atomic():
            Contract.objects.bulk_create(
                [
                    Contract(
                        member=MemberFactory(),
                        unit=UnitFactory(),
                        start_date=date(2026, 2, 1),
                        end_date=date(2026, 1, 1),
                        monthly_rent=Decimal("100"),
                        total_value=Decimal("0"),
                    )
                ]
            )

    def test_total_value_is_recalculated_on_every_save(self):
        contract = ContractFactory(
            monthly_rent=Decimal("1000"), start_date=date(2026, 1, 1), end_date=date(2026, 3, 31)
        )
        assert contract.total_value == Decimal("3000.00")

        contract.end_date = date(2026, 4, 30)
        contract.save(update_fields=["end_date"])

        contract.refresh_from_db()
        assert contract.total_value == Decimal("4000.00")


@pytest.mark.django_db
class TestCreateContractService:
    def test_rejects_inverted_dates(self):
        with pytest.raises(InvalidContractDates):
            services.create_contract(
                member=MemberFactory(),
                unit=UnitFactory(),
                start_date=date(2026, 2, 1),
                end_date=date(2026, 1, 1),
            )

    def test_database_constraint_is_the_safety_net_when_the_check_is_bypassed(self):
        existing = ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))

        # Simulate a race where the application-level check sees no conflict.
        with (
            mock.patch.object(
                ContractQuerySet, "overlapping", return_value=Contract.objects.none()
            ),
            pytest.raises(UnitAlreadyBooked),
        ):
            services.create_contract(
                member=MemberFactory(),
                unit=existing.unit,
                start_date=date(2026, 3, 1),
                end_date=date(2026, 3, 31),
            )

        assert Contract.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_bookings_of_the_same_unit_only_one_succeeds():
    unit = UnitFactory()
    members = MemberFactory.create_batch(2)
    barrier = threading.Barrier(2)
    results = []

    def book(member):
        try:
            barrier.wait(timeout=5)
            services.create_contract(
                member=member,
                unit=unit,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 12, 31),
                today=TODAY,
            )
            results.append("booked")
        except UnitAlreadyBooked:
            results.append("conflict")
        finally:
            connection.close()

    threads = [threading.Thread(target=book, args=(m,)) for m in members]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)

    assert sorted(results) == ["booked", "conflict"]
    assert Contract.objects.filter(unit=unit).count() == 1


@pytest.mark.django_db
class TestUnitStatus:
    def test_delete_contract_frees_the_unit(self):
        contract = services.create_contract(
            member=MemberFactory(),
            unit=UnitFactory(),
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            today=TODAY,
        )
        assert contract.unit.status == Unit.Status.OCCUPIED

        services.delete_contract(contract, today=TODAY)

        contract.unit.refresh_from_db()
        assert contract.unit.status == Unit.Status.AVAILABLE

    def test_sync_unit_statuses_follows_the_calendar(self):
        expired = ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 6, 14))
        starting = ContractFactory(start_date=date(2026, 6, 15), end_date=date(2026, 12, 31))
        ongoing = ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
        Unit.objects.filter(pk=expired.unit_id).update(status=Unit.Status.OCCUPIED)
        Unit.objects.filter(pk=ongoing.unit_id).update(status=Unit.Status.OCCUPIED)
        vacant = UnitFactory()

        updated = services.sync_unit_statuses(today=TODAY)

        assert updated == 2
        statuses = dict(Unit.objects.values_list("pk", "status"))
        assert statuses[expired.unit_id] == Unit.Status.AVAILABLE
        assert statuses[starting.unit_id] == Unit.Status.OCCUPIED
        assert statuses[ongoing.unit_id] == Unit.Status.OCCUPIED
        assert statuses[vacant.pk] == Unit.Status.AVAILABLE

    def test_management_command(self):
        contract = ContractFactory(start_date=date(2000, 1, 1), end_date=date(2999, 12, 31))
        out = StringIO()

        call_command("sync_unit_statuses", stdout=out)

        contract.unit.refresh_from_db()
        assert contract.unit.status == Unit.Status.OCCUPIED
        assert "Updated 1 unit(s)." in out.getvalue()


@pytest.mark.django_db
def test_seed_demo_is_idempotent():
    call_command("seed_demo", stdout=StringIO())
    call_command("seed_demo", stdout=StringIO())

    assert Contract.objects.count() == 4
    assert Contract.objects.active().count() == 2
    assert Unit.objects.filter(status=Unit.Status.OCCUPIED).count() == 2
