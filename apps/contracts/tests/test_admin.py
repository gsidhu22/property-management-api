from datetime import date
from decimal import Decimal

import pytest
from freezegun import freeze_time

from apps.accounts.services import register_staff_user
from apps.contracts.models import Contract
from apps.members.tests.factories import MemberFactory
from apps.properties.models import Unit
from apps.properties.tests.factories import UnitFactory

from .factories import ContractFactory

pytestmark = pytest.mark.django_db

ADD_URL = "/admin/contracts/contract/add/"


@pytest.fixture
def admin_client_for_staff(client):
    """A Django test client logged in as a regular (non-superuser) registered staff user."""
    user = register_staff_user(email="manager@example.com", password="S3cure-pass!")
    client.force_login(user)
    return client


@pytest.mark.parametrize(
    "url",
    [
        "/admin/properties/property/",
        "/admin/properties/unit/",
        "/admin/members/member/",
        "/admin/contracts/contract/",
        "/admin/contracts/contract/?active=true",
        ADD_URL,
    ],
)
def test_registered_staff_can_open_admin_pages(admin_client_for_staff, url):
    assert admin_client_for_staff.get(url).status_code == 200


@freeze_time("2026-06-15")
def test_adding_contract_in_admin_applies_business_rules(admin_client_for_staff):
    unit = UnitFactory(monthly_rent=Decimal("1200.00"))
    member = MemberFactory()

    response = admin_client_for_staff.post(
        ADD_URL,
        {
            "member": member.pk,
            "unit": unit.pk,
            "start_date": "2026-06-01",
            "end_date": "2026-08-31",
            "monthly_rent": "",
        },
    )

    assert response.status_code == 302
    contract = Contract.objects.get()
    assert contract.monthly_rent == Decimal("1200.00")
    assert contract.total_value == Decimal("3600.00")
    unit.refresh_from_db()
    assert unit.status == Unit.Status.OCCUPIED


def test_admin_rejects_overlapping_contract(admin_client_for_staff):
    existing = ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))

    response = admin_client_for_staff.post(
        ADD_URL,
        {
            "member": MemberFactory().pk,
            "unit": existing.unit_id,
            "start_date": "2026-03-01",
            "end_date": "2026-03-31",
            "monthly_rent": "",
        },
    )

    assert response.status_code == 200
    assert "already booked for overlapping dates" in response.content.decode()
    assert Contract.objects.count() == 1
