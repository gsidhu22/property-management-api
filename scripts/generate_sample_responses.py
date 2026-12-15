#!/usr/bin/env python3
"""Call every endpoint of a running server and record real responses as Markdown.

Usage (against a fresh database, with the server running):

    python manage.py flush --no-input
    python scripts/generate_sample_responses.py [--base-url http://localhost:8000]

Writes docs/sample_responses.md. Standard library only.
"""

import argparse
import json
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "sample_responses.md"


class Recorder:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.token = None
        self.sections = []

    def call(self, title, method, path, body=None, auth=True, note=None):
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if auth and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request) as resp:
                status, raw = resp.status, resp.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, err.read()
        payload = json.loads(raw) if raw else None
        self.sections.append((title, method, path, body, auth, note, status, payload))
        return payload

    def render(self):
        today = date.today().isoformat()
        lines = [
            "# Sample API responses",
            "",
            "Real requests and responses captured from a local server by",
            "`scripts/generate_sample_responses.py` against a fresh database.",
            f"Captured on **{today}**. Contract dates are relative to that day, so",
            "`is_active` and the unit statuses reflect it.",
            "",
            "JWT tokens are shortened for readability. Authenticated requests send",
            "`Authorization: Bearer <access token>`.",
            "",
            "## Contents",
            "",
        ]
        for i, (title, method, path, *_rest) in enumerate(self.sections, 1):
            anchor = f"{i}-{title}".lower()
            anchor = "".join(c for c in anchor if c.isalnum() or c in " -").replace(" ", "-")
            lines.append(f"{i}. [{title}](#{anchor}) `{method} {path}`")
        lines.append("")

        for i, (title, method, path, body, auth, note, status, payload) in enumerate(
            self.sections, 1
        ):
            lines += [f"## {i}. {title}", ""]
            if note:
                lines += [note, ""]
            curl = [f'curl -X {method} "http://localhost:8000{path}"']
            if auth:
                curl.append('  -H "Authorization: Bearer $TOKEN"')
            if body is not None:
                curl.append('  -H "Content-Type: application/json"')
                curl.append(f"  -d '{json.dumps(body)}'")
            lines += ["```bash", " \\\n".join(curl), "```", "", f"**Response: `{status}`**", ""]
            lines += ["```json", json.dumps(_shorten_tokens(payload), indent=2), "```", ""]
        return "\n".join(lines)


def _shorten_tokens(payload):
    if isinstance(payload, dict):
        return {
            k: (v[:24] + "...") if k in {"access", "refresh"} and isinstance(v, str) else v
            for k, v in payload.items()
        }
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()

    r = Recorder(args.base_url)
    today = date.today()

    def d(days):
        return (today + timedelta(days=days)).isoformat()

    # --- Auth -----------------------------------------------------------------
    staff = {
        "email": "jane.manager@example.com",
        "password": "Str0ng-passw0rd!",
        "first_name": "Jane",
        "last_name": "Manager",
    }
    r.call("Register a staff user", "POST", "/api/auth/register", staff, auth=False)
    r.call(
        "Register with an existing email (validation error)",
        "POST",
        "/api/auth/register",
        {"email": "JANE.manager@example.com", "password": "123"},
        auth=False,
        note="Emails are compared case-insensitively.",
    )
    tokens = r.call(
        "Log in",
        "POST",
        "/api/auth/login",
        {"email": staff["email"], "password": staff["password"]},
        auth=False,
    )
    r.call(
        "Log in with a wrong password",
        "POST",
        "/api/auth/login",
        {"email": staff["email"], "password": "wrong"},
        auth=False,
    )
    r.call(
        "Call a protected endpoint without a token",
        "GET",
        "/api/properties",
        auth=False,
    )
    r.token = tokens["access"]

    # --- Properties & units -----------------------------------------------------
    tower = r.call(
        "Create a property",
        "POST",
        "/api/properties",
        {"name": "Marina Tower", "address": "10 Marina Blvd, Singapore 018983"},
    )
    loft = r.call(
        "Create another property",
        "POST",
        "/api/properties",
        {"name": "Orchard Lofts", "address": "238 Orchard Rd, Singapore 238851"},
    )
    u1 = r.call(
        "Create a unit in a property",
        "POST",
        f"/api/properties/{tower['id']}/units",
        {"unit_number": "01-01", "monthly_rent": "2800.00"},
    )
    u2 = _quiet(
        r,
        "POST",
        f"/api/properties/{tower['id']}/units",
        {"unit_number": "01-02", "monthly_rent": "3100.00"},
    )
    u3 = _quiet(
        r,
        "POST",
        f"/api/properties/{loft['id']}/units",
        {"unit_number": "A", "monthly_rent": "1900.00"},
    )
    r.call(
        "Create a duplicate unit number (validation error)",
        "POST",
        f"/api/properties/{tower['id']}/units",
        {"unit_number": "01-01", "monthly_rent": "2800.00"},
        note="Unit numbers are unique per property (case-insensitive).",
    )
    r.call(
        "Create a unit in a non-existent property",
        "POST",
        "/api/properties/999999/units",
        {"unit_number": "X", "monthly_rent": "1000.00"},
    )
    r.call("List properties", "GET", "/api/properties")
    r.call("Retrieve a property with its units", "GET", f"/api/properties/{tower['id']}")

    # --- Members ---------------------------------------------------------------
    alice = r.call(
        "Create a member",
        "POST",
        "/api/members",
        {"full_name": "Alice Tan", "email": "alice.tan@example.com"},
    )
    ben = _quiet(r, "POST", "/api/members", {"full_name": "Ben Lim", "email": "ben@example.com"})
    chloe = _quiet(
        r, "POST", "/api/members", {"full_name": "Chloe Ng", "email": "chloe@example.com"}
    )
    r.call("List members", "GET", "/api/members")

    # --- Contracts --------------------------------------------------------------
    first = r.call(
        "Create a contract (rent defaults to the unit's rent)",
        "POST",
        "/api/contracts",
        {"member_id": alice["id"], "unit_id": u1["id"], "start_date": d(-30), "end_date": d(334)},
        note="Total value = monthly rent x billable months (partial months round up). "
        "The unit becomes `occupied` because the contract is active today.",
    )
    r.call(
        "Create a contract with a negotiated rent",
        "POST",
        "/api/contracts",
        {
            "member_id": ben["id"],
            "unit_id": u2["id"],
            "start_date": d(-10),
            "end_date": d(170),
            "monthly_rent": "2950.00",
        },
    )
    r.call(
        "Create a future contract",
        "POST",
        "/api/contracts",
        {"member_id": chloe["id"], "unit_id": u3["id"], "start_date": d(30), "end_date": d(394)},
        note="Not active yet, so the unit stays `available` until the start date "
        "(the daily `sync_unit_statuses` job flips it).",
    )
    r.call(
        "Double-book a unit for overlapping dates (conflict)",
        "POST",
        "/api/contracts",
        {
            "member_id": chloe["id"],
            "unit_id": u1["id"],
            "start_date": first["end_date"],
            "end_date": d(400),
        },
        note="Starts on the last day of the existing contract, so the dates overlap.",
    )
    r.call(
        "Create a contract that ends before it starts (validation error)",
        "POST",
        "/api/contracts",
        {"member_id": chloe["id"], "unit_id": u2["id"], "start_date": d(500), "end_date": d(499)},
    )
    r.call("List units filtered by status=occupied", "GET", "/api/units?status=occupied")
    r.call("List units filtered by status=available", "GET", "/api/units?status=available")
    r.call("List all contracts", "GET", "/api/contracts")
    r.call("List active contracts", "GET", "/api/contracts?active=true")

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(r.render())
    print(f"Wrote {len(r.sections)} samples to {OUTPUT}")


def _quiet(recorder, method, path, body):
    """Make a setup call without recording it in the output."""
    payload = recorder.call("", method, path, body)
    recorder.sections.pop()
    return payload


if __name__ == "__main__":
    main()
