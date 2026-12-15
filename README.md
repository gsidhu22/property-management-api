# Property Management API

A REST API for a property management system, built with Django, Django REST Framework and
PostgreSQL. Staff users register and log in with JWT, then manage properties, units, members
(tenants) and the contracts that link them.

- **Sample responses:** [docs/sample_responses.md](docs/sample_responses.md) (real requests and responses captured from a local run)
- **Interactive API docs:** `http://localhost:8000/api/docs` (Swagger UI, generated from the code)
- **Admin panel:** `http://localhost:8000/admin` (for checking the data by eye)

## Quick start

Requirements: Python 3.12+, and PostgreSQL 14+ (Docker is the quickest way to get one).

```bash
git clone https://github.com/gsidhu22/property-management-api.git
cd property-management-api

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env

docker compose up -d --wait        # starts PostgreSQL on localhost:5432 (only the DB runs in Docker)
python manage.py migrate
python manage.py seed_demo         # optional: demo login + sample data
python manage.py runserver
```

`seed_demo` creates the login `admin@example.com` / `admin12345!`, which works for both the API and `/admin`.

<details>
<summary>Without Docker (a local PostgreSQL instead)</summary>

```bash
brew install postgresql@16 && brew services start postgresql@16
psql postgres -c "CREATE USER pms WITH PASSWORD 'pms' CREATEDB;" -c "CREATE DATABASE pms OWNER pms;"
```

Any PostgreSQL works. Point `DATABASE_URL` in `.env` at it. `CREATEDB` lets the test runner create its own test database.
</details>

There are `make` shortcuts for the same steps: `make setup db migrate seed run` (and `make test`).

## Trying it out

```bash
# 1. Register and log in
curl -X POST "http://localhost:8000/api/auth/register" -H "Content-Type: application/json" \
  -d '{"email": "jane@example.com", "password": "Str0ng-passw0rd!"}'

TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" -H "Content-Type: application/json" \
  -d '{"email": "jane@example.com", "password": "Str0ng-passw0rd!"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access"])')

# 2. Use the token
curl "http://localhost:8000/api/contracts?active=true" -H "Authorization: Bearer $TOKEN"
```

Or open `/api/docs`, call `login`, click **Authorize**, paste the access token and try each endpoint
from the browser.

## Endpoints

Every endpoint except register and login needs `Authorization: Bearer <access token>` from a staff user.

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a staff user |
| POST | `/api/auth/login` | Email + password → `access` + `refresh` tokens |
| POST | `/api/auth/refresh` | Refresh token → new access token *(extra)* |
| POST | `/api/properties` | Create a property |
| GET | `/api/properties` | List properties, each with a `units_count`. `?search=` |
| GET | `/api/properties/:property_id` | Property detail including its units |
| POST | `/api/properties/:property_id/units` | Create a unit in a property |
| GET | `/api/units` | List units. `?status=available\|occupied`, `?property=` |
| POST | `/api/members` | Create a member (tenant) |
| GET | `/api/members` | List members. `?search=` (name/email) |
| POST | `/api/contracts` | Book a unit for a member |
| GET | `/api/contracts` | List contracts. `?active=true\|false`, `?unit=`, `?member=`, `?property=` |

All list endpoints are paginated (`?page=`, `?page_size=` up to 100) and support `?ordering=`.

Every error uses the same shape:

```json
{"error": {"code": "unit_already_booked", "message": "This unit is already booked for overlapping dates.", "details": {"conflicting_contract_id": 1}}}
```

| Status | When |
|---|---|
| 400 | Validation errors (`details` lists the problems per field) |
| 401 | Missing, invalid or expired token; wrong login |
| 403 | Authenticated, but not a staff user |
| 404 | Unknown property |
| 409 | The unit is already booked for overlapping dates |

## Project structure

The code is organised by domain. Each app owns its models, API, admin and tests. Business rules
live in service functions, not in views or serializers, so the API and the admin share them.

```
config/                 settings (all from environment variables), root URLs
apps/
  common/               base model, staff-only permission, pagination, error format, seed_demo
  accounts/             email-based staff User, register/login, staff group
  properties/           Property, Unit
  members/              Member
  contracts/
    models.py           Contract + database constraints, ContractQuerySet.active()
    pricing.py          pure functions: billable months, total value
    services.py         create_contract / delete_contract / unit status sync
    management/         sync_unit_statuses (daily job)
scripts/                generate_sample_responses.py
```

## Design decisions and assumptions

**Preventing double-booking.** This is the rule most likely to break in production, so it is
enforced at two levels:

1. `create_contract` locks the unit row (`SELECT ... FOR UPDATE`), so two bookings of the same unit
   run one at a time. It then checks for overlapping contracts and returns a clear `409` naming the
   conflicting contract.
2. A PostgreSQL **exclusion constraint** (`unit_id =` and `daterange(start, end, '[]') &&`, via
   `btree_gist`) makes overlapping contracts impossible at the database level. Writes that skip the
   service (a shell, a script, a future endpoint) are still blocked.

The tests cover both, including a real two-thread race where exactly one booking succeeds. This is
also why the project needs PostgreSQL rather than SQLite.

**Contract dates are inclusive.** `end_date` is the tenant's last day. A contract ending 31 Jan and
the next one starting 1 Feb are back-to-back and allowed. Contracts sharing any day overlap.
Single-day contracts are allowed. So are back-dated contracts, for recording existing leases.

**Total contract value** is `monthly_rent × billable months`, and any partial month counts as a
full month:

| Start | End | Billable months |
|---|---|---|
| 1 Jan | 31 Dec | 12 |
| 15 Jan | 14 Feb | 1 |
| 1 Jan | 10 Feb | 2 |
| 1 Jan | 1 Jan | 1 |

The value is stored on the contract, so it can be filtered and sorted. It is recalculated in
`Contract.save()` on every write, so it can't drift from the inputs. The calculation lives in
`contracts/pricing.py` as pure functions, so a different rule (for example daily proration)
would be a one-file change.

**Monthly rent** defaults to the unit's rent when not given. It is saved on the contract at signing,
so later changes to a unit's rent don't rewrite existing contracts.

**Active contract** means `start_date <= today <= end_date`, in the server's time zone (`TIME_ZONE`).
This rule lives in one place, `ContractQuerySet.active()`, which the API filter, the admin and the
status sync all use.

**Unit status.** The spec lists `status` as a field on Unit, so it is stored (fast to filter on).
It changes with the calendar, though: a contract can start in the future or expire. So:

- Creating or deleting a contract updates the unit straight away (`occupied` if a contract covers today).
- `python manage.py sync_unit_statuses` brings every unit in line with its contracts. In production
  it would run daily (cron or Celery beat) so units change status when contracts start or end.
- Clients can't set `status`. It is read-only in the API and the admin.

The alternative is to compute status on every read, which is always correct but harder to filter
and index. The daily job is a deliberate trade-off.

**Users and auth.**
- Users log in with email; a custom user model is set up from the first migration.
- As the spec says, anyone can register, and every registered user is a staff member (`is_staff=True`).
- Every endpoint requires an authenticated, active staff user.
- New staff join a "Property Managers" group with permissions on the domain models, so they can
  also use the Django admin.
- In a real deployment, registration would need an invite or an existing admin.

**Contracts can't be changed through the API.** The spec only asks for create and list. In the admin
you can create and delete contracts (both go through the same service) but not edit them, because
editing would mean re-checking overlaps and recalculating the value.

**Other details**
- Money uses `Decimal` and is returned as strings (`"2800.00"`), never floats.
- Member emails and unit numbers (within a property) are unique ignoring case. This is enforced
  in both the serializers and the database.
- A member may hold several contracts at once (e.g. renting two units).
- URLs have no trailing slash, to match the spec.
- One organisation: every staff user sees all data. Records note who created them (`created_by`).
- Deleting a property, unit or member that still has dependent records is blocked (`PROTECT`).

## Tests and quality checks

```bash
pytest              # 113 tests, run against PostgreSQL
make lint           # ruff check + ruff format --check
```

The tests cover:
- **Endpoints:** every endpoint, including auth, permissions (401/403), validation and 404s.
- **Pricing:** edge cases such as leap years, single days and year boundaries.
- **Double-booking:** every overlap case, plus back-to-back and different-unit bookings.
- **Database rules:** the constraints working on their own, without the service.
- **Concurrency:** two simultaneous bookings, where exactly one succeeds.
- **Active filter and unit status:** checked with the clock frozen at a fixed date.
- **Admin:** the admin flows, and query counts to catch N+1 queries.

CI (GitHub Actions) runs the linter, a migrations check, OpenAPI schema validation and the tests
against a PostgreSQL service.

To regenerate the sample responses, run a server against an empty database and then
`python scripts/generate_sample_responses.py`.

## What I'd add next

- Ending a contract early, plus update endpoints with re-validation (a cancelled status with an
  end-date change, rather than deletes).
- Invoicing and payments generated from contracts.
- Restricted registration (invites), logout via a refresh-token blacklist, and rate limiting on auth endpoints.
- Per-portfolio permissions, if staff should only see some properties.
- Scheduling `sync_unit_statuses` with Celery beat, plus an audit log of changes.
- A containerised app image and a production settings profile.
