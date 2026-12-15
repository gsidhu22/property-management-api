import pytest

from apps.properties.models import Property, Unit

from .factories import PropertyFactory, UnitFactory

pytestmark = pytest.mark.django_db


class TestCreateProperty:
    def test_creates_property(self, auth_client, staff_user):
        response = auth_client.post(
            "/api/properties",
            {"name": "Cantonment Residences", "address": "1 Cantonment Rd"},
            format="json",
        )

        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "Cantonment Residences"
        assert body["units_count"] == 0
        assert Property.objects.get(pk=body["id"]).created_by == staff_user

    @pytest.mark.parametrize("field", ["name", "address"])
    def test_requires_name_and_address(self, auth_client, field):
        payload = {"name": "A", "address": "B"}
        payload.pop(field)

        response = auth_client.post("/api/properties", payload, format="json")

        assert response.status_code == 400
        assert field in response.json()["error"]["details"]


class TestListProperties:
    def test_lists_properties_with_unit_counts(self, auth_client):
        first = PropertyFactory()
        UnitFactory.create_batch(3, property=first)
        PropertyFactory()

        response = auth_client.get("/api/properties")

        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 2
        assert [p["units_count"] for p in body["results"]] == [3, 0]

    def test_is_paginated(self, auth_client):
        PropertyFactory.create_batch(3)

        response = auth_client.get("/api/properties?page_size=2")

        body = response.json()
        assert body["count"] == 3
        assert len(body["results"]) == 2
        assert body["next"] is not None

    def test_search_by_name(self, auth_client):
        PropertyFactory(name="Marina View")
        PropertyFactory(name="Orchard Loft")

        response = auth_client.get("/api/properties?search=marina")

        assert [p["name"] for p in response.json()["results"]] == ["Marina View"]


class TestRetrieveProperty:
    def test_includes_units(self, auth_client):
        prop = PropertyFactory()
        UnitFactory(property=prop, unit_number="02")
        UnitFactory(property=prop, unit_number="01")

        response = auth_client.get(f"/api/properties/{prop.id}")

        assert response.status_code == 200
        body = response.json()
        assert body["units_count"] == 2
        assert [u["unit_number"] for u in body["units"]] == ["01", "02"]

    def test_uses_constant_number_of_queries(self, auth_client, django_assert_max_num_queries):
        prop = PropertyFactory()
        UnitFactory.create_batch(10, property=prop)

        # user lookup + property + prefetched units
        with django_assert_max_num_queries(3):
            auth_client.get(f"/api/properties/{prop.id}")

    def test_unknown_property_returns_404(self, auth_client):
        response = auth_client.get("/api/properties/999999")

        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


class TestCreateUnit:
    def test_creates_unit_under_property(self, auth_client):
        prop = PropertyFactory()

        response = auth_client.post(
            f"/api/properties/{prop.id}/units",
            {"unit_number": "12-01", "monthly_rent": "2400.50"},
            format="json",
        )

        assert response.status_code == 201
        body = response.json()
        assert body["property_id"] == prop.id
        assert body["monthly_rent"] == "2400.50"
        assert body["status"] == Unit.Status.AVAILABLE

    def test_status_cannot_be_set_by_client(self, auth_client):
        prop = PropertyFactory()

        response = auth_client.post(
            f"/api/properties/{prop.id}/units",
            {"unit_number": "1", "monthly_rent": "100", "status": "occupied"},
            format="json",
        )

        assert response.status_code == 201
        assert response.json()["status"] == Unit.Status.AVAILABLE

    def test_unknown_property_returns_404(self, auth_client):
        response = auth_client.post(
            "/api/properties/999999/units",
            {"unit_number": "1", "monthly_rent": "100"},
            format="json",
        )

        assert response.status_code == 404

    def test_rejects_duplicate_unit_number_in_same_property(self, auth_client):
        unit = UnitFactory(unit_number="A1")

        response = auth_client.post(
            f"/api/properties/{unit.property_id}/units",
            {"unit_number": "a1", "monthly_rent": "100"},
            format="json",
        )

        assert response.status_code == 400
        assert "unit_number" in response.json()["error"]["details"]

    def test_allows_same_unit_number_in_different_property(self, auth_client):
        UnitFactory(unit_number="A1")
        other = PropertyFactory()

        response = auth_client.post(
            f"/api/properties/{other.id}/units",
            {"unit_number": "A1", "monthly_rent": "100"},
            format="json",
        )

        assert response.status_code == 201

    @pytest.mark.parametrize("rent", ["0", "-10", "abc"])
    def test_rejects_invalid_rent(self, auth_client, rent):
        prop = PropertyFactory()

        response = auth_client.post(
            f"/api/properties/{prop.id}/units",
            {"unit_number": "1", "monthly_rent": rent},
            format="json",
        )

        assert response.status_code == 400
        assert "monthly_rent" in response.json()["error"]["details"]


class TestListUnits:
    def test_lists_all_units(self, auth_client):
        UnitFactory.create_batch(3)

        response = auth_client.get("/api/units")

        assert response.status_code == 200
        assert response.json()["count"] == 3

    @pytest.mark.parametrize("status", [Unit.Status.AVAILABLE, Unit.Status.OCCUPIED])
    def test_filters_by_status(self, auth_client, status):
        UnitFactory(status=Unit.Status.AVAILABLE)
        UnitFactory(status=Unit.Status.OCCUPIED)
        UnitFactory(status=Unit.Status.OCCUPIED)

        response = auth_client.get(f"/api/units?status={status}")

        results = response.json()["results"]
        assert results
        assert {u["status"] for u in results} == {status}

    def test_rejects_unknown_status(self, auth_client):
        response = auth_client.get("/api/units?status=demolished")

        assert response.status_code == 400

    def test_filters_by_property(self, auth_client):
        unit = UnitFactory()
        UnitFactory()

        response = auth_client.get(f"/api/units?property={unit.property_id}")

        assert [u["id"] for u in response.json()["results"]] == [unit.id]
