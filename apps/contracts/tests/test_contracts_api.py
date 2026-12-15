from datetime import date
from decimal import Decimal

import pytest
from freezegun import freeze_time

from apps.contracts.models import Contract
from apps.members.tests.factories import MemberFactory
from apps.properties.models import Unit
from apps.properties.tests.factories import UnitFactory

from .factories import ContractFactory

pytestmark = pytest.mark.django_db

URL = "/api/contracts"
TODAY = "2026-06-15"


@pytest.fixture(autouse=True)
def frozen_today():
    # Autouse so the clock is frozen before the JWT in `auth_client` is minted.
    with freeze_time(TODAY):
        yield


def payload(member, unit, start="2026-06-01", end="2026-11-30", **extra):
    return {
        "member_id": member.id,
        "unit_id": unit.id,
        "start_date": start,
        "end_date": end,
        **extra,
    }


class TestCreateContract:
    def test_defaults_rent_to_unit_rent_and_calculates_total(self, auth_client, staff_user):
        member = MemberFactory()
        unit = UnitFactory(monthly_rent=Decimal("2000.00"))

        response = auth_client.post(URL, payload(member, unit), format="json")

        assert response.status_code == 201
        body = response.json()
        assert body["monthly_rent"] == "2000.00"
        assert body["billable_months"] == 6
        assert body["total_value"] == "12000.00"
        assert body["is_active"] is True
        assert body["member"] == {
            "id": member.id,
            "full_name": member.full_name,
            "email": member.email,
        }
        assert body["unit"]["id"] == unit.id
        assert body["unit"]["property_name"] == unit.property.name
        assert Contract.objects.get(pk=body["id"]).created_by == staff_user

    def test_uses_custom_rent_when_given(self, auth_client):
        unit = UnitFactory(monthly_rent=Decimal("2000.00"))

        response = auth_client.post(
            URL, payload(MemberFactory(), unit, monthly_rent="1800.00"), format="json"
        )

        assert response.status_code == 201
        assert response.json()["monthly_rent"] == "1800.00"
        assert response.json()["total_value"] == "10800.00"

    def test_null_rent_falls_back_to_unit_rent(self, auth_client):
        unit = UnitFactory(monthly_rent=Decimal("2000.00"))

        response = auth_client.post(
            URL, payload(MemberFactory(), unit, monthly_rent=None), format="json"
        )

        assert response.status_code == 201
        assert response.json()["monthly_rent"] == "2000.00"

    def test_rent_is_snapshotted(self, auth_client):
        unit = UnitFactory(monthly_rent=Decimal("2000.00"))
        contract_id = auth_client.post(URL, payload(MemberFactory(), unit), format="json").json()[
            "id"
        ]

        unit.monthly_rent = Decimal("2500.00")
        unit.save()

        contract = Contract.objects.get(pk=contract_id)
        assert contract.monthly_rent == Decimal("2000.00")
        assert contract.total_value == Decimal("12000.00")

    def test_marks_unit_occupied_when_contract_is_active_today(self, auth_client):
        unit = UnitFactory()

        auth_client.post(URL, payload(MemberFactory(), unit), format="json")

        unit.refresh_from_db()
        assert unit.status == Unit.Status.OCCUPIED

    def test_future_contract_leaves_unit_available(self, auth_client):
        unit = UnitFactory()

        response = auth_client.post(
            URL,
            payload(MemberFactory(), unit, start="2027-01-01", end="2027-12-31"),
            format="json",
        )

        assert response.status_code == 201
        assert response.json()["is_active"] is False
        unit.refresh_from_db()
        assert unit.status == Unit.Status.AVAILABLE

    def test_rejects_end_date_before_start_date(self, auth_client):
        response = auth_client.post(
            URL,
            payload(MemberFactory(), UnitFactory(), start="2026-06-10", end="2026-06-09"),
            format="json",
        )

        assert response.status_code == 400
        assert "end_date" in response.json()["error"]["details"]

    def test_allows_single_day_contract(self, auth_client):
        response = auth_client.post(
            URL, payload(MemberFactory(), UnitFactory(), start=TODAY, end=TODAY), format="json"
        )

        assert response.status_code == 201
        assert response.json()["billable_months"] == 1

    @pytest.mark.parametrize("rent", ["0", "-1"])
    def test_rejects_non_positive_rent(self, auth_client, rent):
        response = auth_client.post(
            URL, payload(MemberFactory(), UnitFactory(), monthly_rent=rent), format="json"
        )

        assert response.status_code == 400
        assert "monthly_rent" in response.json()["error"]["details"]

    @pytest.mark.parametrize("field", ["member_id", "unit_id"])
    def test_rejects_unknown_member_or_unit(self, auth_client, field):
        body = payload(MemberFactory(), UnitFactory())
        body[field] = 999999

        response = auth_client.post(URL, body, format="json")

        assert response.status_code == 400
        assert field in response.json()["error"]["details"]

    @pytest.mark.parametrize("field", ["member_id", "unit_id", "start_date", "end_date"])
    def test_requires_fields(self, auth_client, field):
        body = payload(MemberFactory(), UnitFactory())
        body.pop(field)

        response = auth_client.post(URL, body, format="json")

        assert response.status_code == 400
        assert field in response.json()["error"]["details"]


class TestDoubleBooking:
    """Existing booking: 2026-06-01 .. 2026-11-30 (inclusive)."""

    @pytest.fixture
    def existing(self):
        return ContractFactory(start_date=date(2026, 6, 1), end_date=date(2026, 11, 30))

    @pytest.mark.parametrize(
        "start,end",
        [
            ("2026-06-01", "2026-11-30"),  # identical
            ("2026-05-01", "2026-06-01"),  # ends on the existing start day
            ("2026-11-30", "2027-03-31"),  # starts on the existing end day
            ("2026-07-01", "2026-07-31"),  # inside
            ("2026-01-01", "2026-12-31"),  # surrounds
        ],
    )
    def test_rejects_overlapping_dates(self, auth_client, existing, start, end):
        response = auth_client.post(
            URL, payload(MemberFactory(), existing.unit, start=start, end=end), format="json"
        )

        assert response.status_code == 409
        error = response.json()["error"]
        assert error["code"] == "unit_already_booked"
        assert error["details"] == {"conflicting_contract_id": existing.id}
        assert Contract.objects.count() == 1

    @pytest.mark.parametrize(
        "start,end",
        [("2026-01-01", "2026-05-31"), ("2026-12-01", "2027-05-31")],
    )
    def test_allows_back_to_back_contracts(self, auth_client, existing, start, end):
        response = auth_client.post(
            URL, payload(MemberFactory(), existing.unit, start=start, end=end), format="json"
        )

        assert response.status_code == 201

    def test_allows_same_dates_on_a_different_unit(self, auth_client, existing):
        response = auth_client.post(
            URL,
            payload(existing.member, UnitFactory(), start="2026-06-01", end="2026-11-30"),
            format="json",
        )

        assert response.status_code == 201


class TestListContracts:
    @pytest.fixture
    def contracts(self):
        return {
            "past": ContractFactory(start_date=date(2025, 1, 1), end_date=date(2025, 12, 31)),
            "active": ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 12, 31)),
            "ends_today": ContractFactory(start_date=date(2026, 1, 1), end_date=date(2026, 6, 15)),
            "starts_today": ContractFactory(
                start_date=date(2026, 6, 15), end_date=date(2026, 12, 31)
            ),
            "future": ContractFactory(start_date=date(2026, 7, 1), end_date=date(2027, 6, 30)),
        }

    def ids(self, response):
        return {c["id"] for c in response.json()["results"]}

    def test_lists_all_contracts(self, auth_client, contracts):
        response = auth_client.get(URL)

        assert response.status_code == 200
        assert self.ids(response) == {c.id for c in contracts.values()}

    def test_filters_active_contracts(self, auth_client, contracts):
        response = auth_client.get(f"{URL}?active=true")

        expected = {contracts[k].id for k in ("active", "ends_today", "starts_today")}
        assert self.ids(response) == expected
        assert all(c["is_active"] for c in response.json()["results"])

    def test_filters_inactive_contracts(self, auth_client, contracts):
        response = auth_client.get(f"{URL}?active=false")

        assert self.ids(response) == {contracts["past"].id, contracts["future"].id}

    def test_filters_by_unit_member_and_property(self, auth_client, contracts):
        target = contracts["active"]

        for query in (
            f"unit={target.unit_id}",
            f"member={target.member_id}",
            f"property={target.unit.property_id}",
        ):
            assert self.ids(auth_client.get(f"{URL}?{query}")) == {target.id}

    def test_avoids_n_plus_one_queries(self, auth_client, contracts, django_assert_max_num_queries):
        # user lookup + count + page of contracts joined with member/unit/property
        with django_assert_max_num_queries(3):
            auth_client.get(URL)
