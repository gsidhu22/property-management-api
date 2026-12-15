import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.accounts.services import STAFF_GROUP_NAME

from .factories import DEFAULT_PASSWORD, UserFactory

pytestmark = pytest.mark.django_db

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
REFRESH_URL = "/api/auth/refresh"


class TestRegister:
    def test_creates_staff_user(self, api_client):
        payload = {
            "email": "New.Staff@Example.com",
            "password": DEFAULT_PASSWORD,
            "first_name": "New",
            "last_name": "Staff",
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "new.staff@example.com"
        assert body["is_staff"] is True
        assert "password" not in body
        user = User.objects.get(email="new.staff@example.com")
        assert user.is_staff
        assert not user.is_superuser
        assert user.check_password(DEFAULT_PASSWORD)
        assert user.groups.filter(name=STAFF_GROUP_NAME).exists()

    def test_registered_staff_can_manage_domain_data_in_admin(self, api_client):
        api_client.post(
            REGISTER_URL, {"email": "a@example.com", "password": DEFAULT_PASSWORD}, format="json"
        )
        user = User.objects.get(email="a@example.com")

        assert user.has_perm("properties.add_property")
        assert user.has_perm("contracts.add_contract")
        assert not user.has_perm("accounts.add_user")

    def test_rejects_duplicate_email_case_insensitively(self, api_client):
        UserFactory(email="taken@example.com")

        response = api_client.post(
            REGISTER_URL,
            {"email": "TAKEN@example.com", "password": DEFAULT_PASSWORD},
            format="json",
        )

        assert response.status_code == 400
        assert "email" in response.json()["error"]["details"]

    def test_rejects_weak_password(self, api_client):
        response = api_client.post(
            REGISTER_URL, {"email": "weak@example.com", "password": "123"}, format="json"
        )

        assert response.status_code == 400
        assert "password" in response.json()["error"]["details"]

    @pytest.mark.parametrize("missing", ["email", "password"])
    def test_requires_email_and_password(self, api_client, missing):
        payload = {"email": "x@example.com", "password": DEFAULT_PASSWORD}
        payload.pop(missing)

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == 400
        assert missing in response.json()["error"]["details"]


class TestLogin:
    def test_returns_token_pair_and_user(self, api_client):
        user = UserFactory(email="login@example.com")

        response = api_client.post(
            LOGIN_URL, {"email": "Login@Example.com", "password": DEFAULT_PASSWORD}, format="json"
        )

        assert response.status_code == 200
        body = response.json()
        assert body["access"] and body["refresh"]
        assert body["user"]["id"] == user.id

    def test_rejects_wrong_password(self, api_client):
        UserFactory(email="login@example.com")

        response = api_client.post(
            LOGIN_URL, {"email": "login@example.com", "password": "wrong"}, format="json"
        )

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "no_active_account"

    def test_rejects_inactive_user(self, api_client):
        UserFactory(email="gone@example.com", is_active=False)

        response = api_client.post(
            LOGIN_URL, {"email": "gone@example.com", "password": DEFAULT_PASSWORD}, format="json"
        )

        assert response.status_code == 401

    def test_refresh_issues_new_access_token(self, api_client, staff_user):
        refresh = str(RefreshToken.for_user(staff_user))

        response = api_client.post(REFRESH_URL, {"refresh": refresh}, format="json")

        assert response.status_code == 200
        assert response.json()["access"]

    def test_access_token_grants_access_to_protected_endpoints(self, api_client):
        UserFactory(email="flow@example.com")
        tokens = api_client.post(
            LOGIN_URL, {"email": "flow@example.com", "password": DEFAULT_PASSWORD}, format="json"
        ).json()

        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = api_client.get("/api/properties")

        assert response.status_code == 200


class TestProtectedEndpoints:
    @pytest.mark.parametrize(
        "method,url",
        [
            ("get", "/api/properties"),
            ("post", "/api/properties"),
            ("get", "/api/properties/1"),
            ("post", "/api/properties/1/units"),
            ("get", "/api/units"),
            ("get", "/api/members"),
            ("post", "/api/members"),
            ("get", "/api/contracts"),
            ("post", "/api/contracts"),
        ],
    )
    def test_require_authentication(self, api_client, method, url):
        response = getattr(api_client, method)(url)

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "not_authenticated"

    def test_rejects_invalid_token(self, api_client):
        api_client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")

        response = api_client.get("/api/properties")

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "token_not_valid"

    def test_rejects_non_staff_user(self, api_client):
        user = UserFactory(is_staff=False)
        token = RefreshToken.for_user(user).access_token
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        response = api_client.get("/api/properties")

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "permission_denied"
