import pytest

from .factories import MemberFactory

pytestmark = pytest.mark.django_db


class TestCreateMember:
    def test_creates_member(self, auth_client):
        response = auth_client.post(
            "/api/members",
            {"full_name": "  Jane Tan ", "email": "Jane.Tan@Example.com"},
            format="json",
        )

        assert response.status_code == 201
        body = response.json()
        assert body["full_name"] == "Jane Tan"
        assert body["email"] == "jane.tan@example.com"

    def test_rejects_duplicate_email_case_insensitively(self, auth_client):
        MemberFactory(email="jane@example.com")

        response = auth_client.post(
            "/api/members", {"full_name": "Jane", "email": "JANE@example.com"}, format="json"
        )

        assert response.status_code == 400
        assert "email" in response.json()["error"]["details"]

    @pytest.mark.parametrize(
        "payload,field",
        [
            ({"email": "a@example.com"}, "full_name"),
            ({"full_name": "   ", "email": "a@example.com"}, "full_name"),
            ({"full_name": "A"}, "email"),
            ({"full_name": "A", "email": "not-an-email"}, "email"),
        ],
    )
    def test_validates_input(self, auth_client, payload, field):
        response = auth_client.post("/api/members", payload, format="json")

        assert response.status_code == 400
        assert field in response.json()["error"]["details"]


class TestListMembers:
    def test_lists_members(self, auth_client):
        MemberFactory.create_batch(2)

        response = auth_client.get("/api/members")

        assert response.status_code == 200
        assert response.json()["count"] == 2

    def test_search_by_name_or_email(self, auth_client):
        MemberFactory(full_name="Alice Lim", email="alice@example.com")
        MemberFactory(full_name="Bob Ong", email="bob@corp.io")

        by_name = auth_client.get("/api/members?search=alice").json()["results"]
        by_email = auth_client.get("/api/members?search=corp.io").json()["results"]

        assert [m["full_name"] for m in by_name] == ["Alice Lim"]
        assert [m["full_name"] for m in by_email] == ["Bob Ong"]
