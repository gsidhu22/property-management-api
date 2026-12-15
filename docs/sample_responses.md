# Sample API responses

Real requests and responses captured from a local server by
`scripts/generate_sample_responses.py` against a fresh database.
Captured on **2026-12-15**. Contract dates are relative to that day, so
`is_active` and the unit statuses reflect it.

JWT tokens are shortened for readability. Authenticated requests send
`Authorization: Bearer <access token>`.

## Contents

1. [Register a staff user](#1-register-a-staff-user) `POST /api/auth/register`
2. [Register with an existing email (validation error)](#2-register-with-an-existing-email-validation-error) `POST /api/auth/register`
3. [Log in](#3-log-in) `POST /api/auth/login`
4. [Log in with a wrong password](#4-log-in-with-a-wrong-password) `POST /api/auth/login`
5. [Call a protected endpoint without a token](#5-call-a-protected-endpoint-without-a-token) `GET /api/properties`
6. [Create a property](#6-create-a-property) `POST /api/properties`
7. [Create another property](#7-create-another-property) `POST /api/properties`
8. [Create a unit in a property](#8-create-a-unit-in-a-property) `POST /api/properties/1/units`
9. [Create a duplicate unit number (validation error)](#9-create-a-duplicate-unit-number-validation-error) `POST /api/properties/1/units`
10. [Create a unit in a non-existent property](#10-create-a-unit-in-a-non-existent-property) `POST /api/properties/999999/units`
11. [List properties](#11-list-properties) `GET /api/properties`
12. [Retrieve a property with its units](#12-retrieve-a-property-with-its-units) `GET /api/properties/1`
13. [Create a member](#13-create-a-member) `POST /api/members`
14. [List members](#14-list-members) `GET /api/members`
15. [Create a contract (rent defaults to the unit's rent)](#15-create-a-contract-rent-defaults-to-the-units-rent) `POST /api/contracts`
16. [Create a contract with a negotiated rent](#16-create-a-contract-with-a-negotiated-rent) `POST /api/contracts`
17. [Create a future contract](#17-create-a-future-contract) `POST /api/contracts`
18. [Double-book a unit for overlapping dates (conflict)](#18-double-book-a-unit-for-overlapping-dates-conflict) `POST /api/contracts`
19. [Create a contract that ends before it starts (validation error)](#19-create-a-contract-that-ends-before-it-starts-validation-error) `POST /api/contracts`
20. [List units filtered by status=occupied](#20-list-units-filtered-by-statusoccupied) `GET /api/units?status=occupied`
21. [List units filtered by status=available](#21-list-units-filtered-by-statusavailable) `GET /api/units?status=available`
22. [List all contracts](#22-list-all-contracts) `GET /api/contracts`
23. [List active contracts](#23-list-active-contracts) `GET /api/contracts?active=true`

## 1. Register a staff user

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email": "jane.manager@example.com", "password": "Str0ng-passw0rd!", "first_name": "Jane", "last_name": "Manager"}'
```

**Response: `201`**

```json
{
  "id": 1,
  "email": "jane.manager@example.com",
  "first_name": "Jane",
  "last_name": "Manager",
  "is_staff": true,
  "date_joined": "2026-12-15T12:12:56.864592Z"
}
```

## 2. Register with an existing email (validation error)

Emails are compared case-insensitively.

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email": "JANE.manager@example.com", "password": "123"}'
```

**Response: `400`**

```json
{
  "error": {
    "code": "invalid",
    "message": "Invalid input.",
    "details": {
      "email": [
        "A user with this email already exists."
      ]
    }
  }
}
```

## 3. Log in

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "jane.manager@example.com", "password": "Str0ng-passw0rd!"}'
```

**Response: `200`**

```json
{
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5...",
  "access": "eyJhbGciOiJIUzI1NiIsInR5...",
  "user": {
    "id": 1,
    "email": "jane.manager@example.com",
    "first_name": "Jane",
    "last_name": "Manager",
    "is_staff": true,
    "date_joined": "2026-12-15T12:12:56.864592Z"
  }
}
```

## 4. Log in with a wrong password

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "jane.manager@example.com", "password": "wrong"}'
```

**Response: `401`**

```json
{
  "error": {
    "code": "no_active_account",
    "message": "No active account found with the given credentials"
  }
}
```

## 5. Call a protected endpoint without a token

```bash
curl -X GET "http://localhost:8000/api/properties"
```

**Response: `401`**

```json
{
  "error": {
    "code": "not_authenticated",
    "message": "Authentication credentials were not provided."
  }
}
```

## 6. Create a property

```bash
curl -X POST "http://localhost:8000/api/properties" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Marina Tower", "address": "10 Marina Blvd, Singapore 018983"}'
```

**Response: `201`**

```json
{
  "id": 1,
  "name": "Marina Tower",
  "address": "10 Marina Blvd, Singapore 018983",
  "units_count": 0,
  "created_at": "2026-12-15T12:12:57.564678Z",
  "updated_at": "2026-12-15T12:12:57.564684Z"
}
```

## 7. Create another property

```bash
curl -X POST "http://localhost:8000/api/properties" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Orchard Lofts", "address": "238 Orchard Rd, Singapore 238851"}'
```

**Response: `201`**

```json
{
  "id": 2,
  "name": "Orchard Lofts",
  "address": "238 Orchard Rd, Singapore 238851",
  "units_count": 0,
  "created_at": "2026-12-15T12:12:57.578790Z",
  "updated_at": "2026-12-15T12:12:57.578798Z"
}
```

## 8. Create a unit in a property

```bash
curl -X POST "http://localhost:8000/api/properties/1/units" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"unit_number": "01-01", "monthly_rent": "2800.00"}'
```

**Response: `201`**

```json
{
  "id": 1,
  "property_id": 1,
  "unit_number": "01-01",
  "monthly_rent": "2800.00",
  "status": "available",
  "created_at": "2026-12-15T12:12:57.592885Z",
  "updated_at": "2026-12-15T12:12:57.592890Z"
}
```

## 9. Create a duplicate unit number (validation error)

Unit numbers are unique per property (case-insensitive).

```bash
curl -X POST "http://localhost:8000/api/properties/1/units" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"unit_number": "01-01", "monthly_rent": "2800.00"}'
```

**Response: `400`**

```json
{
  "error": {
    "code": "invalid",
    "message": "Invalid input.",
    "details": {
      "unit_number": [
        "A unit with this number already exists in this property."
      ]
    }
  }
}
```

## 10. Create a unit in a non-existent property

```bash
curl -X POST "http://localhost:8000/api/properties/999999/units" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"unit_number": "X", "monthly_rent": "1000.00"}'
```

**Response: `404`**

```json
{
  "error": {
    "code": "not_found",
    "message": "Not found."
  }
}
```

## 11. List properties

```bash
curl -X GET "http://localhost:8000/api/properties" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "Marina Tower",
      "address": "10 Marina Blvd, Singapore 018983",
      "units_count": 2,
      "created_at": "2026-12-15T12:12:57.564678Z",
      "updated_at": "2026-12-15T12:12:57.564684Z"
    },
    {
      "id": 2,
      "name": "Orchard Lofts",
      "address": "238 Orchard Rd, Singapore 238851",
      "units_count": 1,
      "created_at": "2026-12-15T12:12:57.578790Z",
      "updated_at": "2026-12-15T12:12:57.578798Z"
    }
  ]
}
```

## 12. Retrieve a property with its units

```bash
curl -X GET "http://localhost:8000/api/properties/1" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "id": 1,
  "name": "Marina Tower",
  "address": "10 Marina Blvd, Singapore 018983",
  "units_count": 2,
  "created_at": "2026-12-15T12:12:57.564678Z",
  "updated_at": "2026-12-15T12:12:57.564684Z",
  "units": [
    {
      "id": 1,
      "property_id": 1,
      "unit_number": "01-01",
      "monthly_rent": "2800.00",
      "status": "available",
      "created_at": "2026-12-15T12:12:57.592885Z",
      "updated_at": "2026-12-15T12:12:57.592890Z"
    },
    {
      "id": 2,
      "property_id": 1,
      "unit_number": "01-02",
      "monthly_rent": "3100.00",
      "status": "available",
      "created_at": "2026-12-15T12:12:57.604366Z",
      "updated_at": "2026-12-15T12:12:57.604371Z"
    }
  ]
}
```

## 13. Create a member

```bash
curl -X POST "http://localhost:8000/api/members" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"full_name": "Alice Tan", "email": "alice.tan@example.com"}'
```

**Response: `201`**

```json
{
  "id": 1,
  "full_name": "Alice Tan",
  "email": "alice.tan@example.com",
  "created_at": "2026-12-15T12:12:57.654233Z",
  "updated_at": "2026-12-15T12:12:57.654240Z"
}
```

## 14. List members

```bash
curl -X GET "http://localhost:8000/api/members" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "full_name": "Alice Tan",
      "email": "alice.tan@example.com",
      "created_at": "2026-12-15T12:12:57.654233Z",
      "updated_at": "2026-12-15T12:12:57.654240Z"
    },
    {
      "id": 2,
      "full_name": "Ben Lim",
      "email": "ben@example.com",
      "created_at": "2026-12-15T12:12:57.664900Z",
      "updated_at": "2026-12-15T12:12:57.664907Z"
    },
    {
      "id": 3,
      "full_name": "Chloe Ng",
      "email": "chloe@example.com",
      "created_at": "2026-12-15T12:12:57.674084Z",
      "updated_at": "2026-12-15T12:12:57.674092Z"
    }
  ]
}
```

## 15. Create a contract (rent defaults to the unit's rent)

Total value = monthly rent x billable months (partial months round up). The unit becomes `occupied` because the contract is active today.

```bash
curl -X POST "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id": 1, "unit_id": 1, "start_date": "2026-11-15", "end_date": "2027-11-14"}'
```

**Response: `201`**

```json
{
  "id": 1,
  "member": {
    "id": 1,
    "full_name": "Alice Tan",
    "email": "alice.tan@example.com"
  },
  "unit": {
    "id": 1,
    "unit_number": "01-01",
    "property_id": 1,
    "property_name": "Marina Tower"
  },
  "start_date": "2026-11-15",
  "end_date": "2027-11-14",
  "monthly_rent": "2800.00",
  "billable_months": 12,
  "total_value": "33600.00",
  "is_active": true,
  "created_at": "2026-12-15T12:12:57.694272Z",
  "updated_at": "2026-12-15T12:12:57.694279Z"
}
```

## 16. Create a contract with a negotiated rent

```bash
curl -X POST "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id": 2, "unit_id": 2, "start_date": "2026-12-05", "end_date": "2027-06-03", "monthly_rent": "2950.00"}'
```

**Response: `201`**

```json
{
  "id": 2,
  "member": {
    "id": 2,
    "full_name": "Ben Lim",
    "email": "ben@example.com"
  },
  "unit": {
    "id": 2,
    "unit_number": "01-02",
    "property_id": 1,
    "property_name": "Marina Tower"
  },
  "start_date": "2026-12-05",
  "end_date": "2027-06-03",
  "monthly_rent": "2950.00",
  "billable_months": 6,
  "total_value": "17700.00",
  "is_active": true,
  "created_at": "2026-12-15T12:12:57.710940Z",
  "updated_at": "2026-12-15T12:12:57.710947Z"
}
```

## 17. Create a future contract

Not active yet, so the unit stays `available` until the start date (the daily `sync_unit_statuses` job flips it).

```bash
curl -X POST "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id": 3, "unit_id": 3, "start_date": "2027-01-14", "end_date": "2028-01-13"}'
```

**Response: `201`**

```json
{
  "id": 3,
  "member": {
    "id": 3,
    "full_name": "Chloe Ng",
    "email": "chloe@example.com"
  },
  "unit": {
    "id": 3,
    "unit_number": "A",
    "property_id": 2,
    "property_name": "Orchard Lofts"
  },
  "start_date": "2027-01-14",
  "end_date": "2028-01-13",
  "monthly_rent": "1900.00",
  "billable_months": 12,
  "total_value": "22800.00",
  "is_active": false,
  "created_at": "2026-12-15T12:12:57.728167Z",
  "updated_at": "2026-12-15T12:12:57.728173Z"
}
```

## 18. Double-book a unit for overlapping dates (conflict)

Starts on the last day of the existing contract, so the dates overlap.

```bash
curl -X POST "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id": 3, "unit_id": 1, "start_date": "2027-11-14", "end_date": "2028-01-19"}'
```

**Response: `409`**

```json
{
  "error": {
    "code": "unit_already_booked",
    "message": "This unit is already booked for overlapping dates.",
    "details": {
      "conflicting_contract_id": 1
    }
  }
}
```

## 19. Create a contract that ends before it starts (validation error)

```bash
curl -X POST "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id": 3, "unit_id": 2, "start_date": "2028-04-28", "end_date": "2028-04-27"}'
```

**Response: `400`**

```json
{
  "error": {
    "code": "invalid",
    "message": "Invalid input.",
    "details": {
      "end_date": [
        "End date must be on or after the start date."
      ]
    }
  }
}
```

## 20. List units filtered by status=occupied

```bash
curl -X GET "http://localhost:8000/api/units?status=occupied" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "property_id": 1,
      "unit_number": "01-01",
      "monthly_rent": "2800.00",
      "status": "occupied",
      "created_at": "2026-12-15T12:12:57.592885Z",
      "updated_at": "2026-12-15T12:12:57.696188Z"
    },
    {
      "id": 2,
      "property_id": 1,
      "unit_number": "01-02",
      "monthly_rent": "3100.00",
      "status": "occupied",
      "created_at": "2026-12-15T12:12:57.604366Z",
      "updated_at": "2026-12-15T12:12:57.712454Z"
    }
  ]
}
```

## 21. List units filtered by status=available

```bash
curl -X GET "http://localhost:8000/api/units?status=available" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 3,
      "property_id": 2,
      "unit_number": "A",
      "monthly_rent": "1900.00",
      "status": "available",
      "created_at": "2026-12-15T12:12:57.614055Z",
      "updated_at": "2026-12-15T12:12:57.614060Z"
    }
  ]
}
```

## 22. List all contracts

```bash
curl -X GET "http://localhost:8000/api/contracts" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 3,
      "member": {
        "id": 3,
        "full_name": "Chloe Ng",
        "email": "chloe@example.com"
      },
      "unit": {
        "id": 3,
        "unit_number": "A",
        "property_id": 2,
        "property_name": "Orchard Lofts"
      },
      "start_date": "2027-01-14",
      "end_date": "2028-01-13",
      "monthly_rent": "1900.00",
      "billable_months": 12,
      "total_value": "22800.00",
      "is_active": false,
      "created_at": "2026-12-15T12:12:57.728167Z",
      "updated_at": "2026-12-15T12:12:57.728173Z"
    },
    {
      "id": 2,
      "member": {
        "id": 2,
        "full_name": "Ben Lim",
        "email": "ben@example.com"
      },
      "unit": {
        "id": 2,
        "unit_number": "01-02",
        "property_id": 1,
        "property_name": "Marina Tower"
      },
      "start_date": "2026-12-05",
      "end_date": "2027-06-03",
      "monthly_rent": "2950.00",
      "billable_months": 6,
      "total_value": "17700.00",
      "is_active": true,
      "created_at": "2026-12-15T12:12:57.710940Z",
      "updated_at": "2026-12-15T12:12:57.710947Z"
    },
    {
      "id": 1,
      "member": {
        "id": 1,
        "full_name": "Alice Tan",
        "email": "alice.tan@example.com"
      },
      "unit": {
        "id": 1,
        "unit_number": "01-01",
        "property_id": 1,
        "property_name": "Marina Tower"
      },
      "start_date": "2026-11-15",
      "end_date": "2027-11-14",
      "monthly_rent": "2800.00",
      "billable_months": 12,
      "total_value": "33600.00",
      "is_active": true,
      "created_at": "2026-12-15T12:12:57.694272Z",
      "updated_at": "2026-12-15T12:12:57.694279Z"
    }
  ]
}
```

## 23. List active contracts

```bash
curl -X GET "http://localhost:8000/api/contracts?active=true" \
  -H "Authorization: Bearer $TOKEN"
```

**Response: `200`**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 2,
      "member": {
        "id": 2,
        "full_name": "Ben Lim",
        "email": "ben@example.com"
      },
      "unit": {
        "id": 2,
        "unit_number": "01-02",
        "property_id": 1,
        "property_name": "Marina Tower"
      },
      "start_date": "2026-12-05",
      "end_date": "2027-06-03",
      "monthly_rent": "2950.00",
      "billable_months": 6,
      "total_value": "17700.00",
      "is_active": true,
      "created_at": "2026-12-15T12:12:57.710940Z",
      "updated_at": "2026-12-15T12:12:57.710947Z"
    },
    {
      "id": 1,
      "member": {
        "id": 1,
        "full_name": "Alice Tan",
        "email": "alice.tan@example.com"
      },
      "unit": {
        "id": 1,
        "unit_number": "01-01",
        "property_id": 1,
        "property_name": "Marina Tower"
      },
      "start_date": "2026-11-15",
      "end_date": "2027-11-14",
      "monthly_rent": "2800.00",
      "billable_months": 12,
      "total_value": "33600.00",
      "is_active": true,
      "created_at": "2026-12-15T12:12:57.694272Z",
      "updated_at": "2026-12-15T12:12:57.694279Z"
    }
  ]
}
```
