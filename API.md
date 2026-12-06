# LEP Platform API

REST API for country systems and the central LEP dashboard, built with Django REST Framework.

- **Base URL:** `/api/v1/` (local: `http://127.0.0.1:8000/api/v1/`)
- **Format:** JSON
- **Authentication:** token (`Authorization: Token <key>`) or the website's login session
- **Scope:** every response is limited to the countries the caller is allowed to see

## Endpoints

| Endpoint | Method | Who can call it | Returns |
|---|---|---|---|
| [`/auth/token/`](#post-authtoken) | POST | Anyone with valid credentials | The user's API token |
| [`/countries/`](#get-countries) | GET | Any user with a role | Countries the user can see |
| [`/countries/{id}/`](#get-countriesid) | GET | Any user with a role | One country, with programs and districts |
| [`/countries/{id}/dashboard/`](#get-countriesiddashboard) | GET | Any user with a role | Statistics for one country |
| [`/dashboard/`](#get-dashboard) | GET | LEP administrators | Consolidated statistics for all countries |
| [`/records/`](#get-records) | GET | Any user with a role | Operational records (filtered, paginated) |
| [`/records/`](#post-records) | POST | Country administrators and officers | Creates an operational record |
| [`/users/`](#get-users) | GET | LEP administrators, country administrators | Users the caller may see |

## Trying it in a browser

No token is needed for a quick look. Sign in on the website (for example as `westeros_admin`, see the
demo users in the [README](README.md#3-demo-users)), then open any endpoint in the same browser, e.g.
http://127.0.0.1:8000/api/v1/countries/. Django REST Framework shows a browsable page, and the login
session authenticates the requests, so the same roles and country limits apply. Sign in as another
user to see different data.

Tokens are for systems and scripts that call the API without a browser (see below).

## Authentication

API clients (for example a country's system) exchange a username and password for a token once, then
send the token with every request:

```http
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
```

Browser users who are logged in to the website are authenticated by their session, so the API is also
browsable at `/api/v1/` in a browser. HTTP Basic authentication is disabled, so passwords are never sent
with ordinary requests.

Tokens do not expire. To revoke one (for example if it leaks), delete it in the Django admin under
**Tokens**. The user's next login creates a new one. Short-lived tokens (JWT) are listed as an
improvement in [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md).

## Authorization

Access combines a **role** with a **country**. Users get roles through memberships, and a user can hold
roles in several countries.

| Role | Countries | Records | Consolidated dashboard | Users |
|---|---|---|---|---|
| LEP Administrator | All | Read only | ✅ | All users |
| Country Administrator | Assigned countries | Read + create | ❌ | Users in their countries |
| Country Officer | Assigned countries | Read + create | ❌ | ❌ |
| No role | None | ❌ | ❌ | ❌ |

Superusers are treated as LEP administrators. Inactive countries are hidden from country staff.

**Out-of-scope data returns 404, not 403.** A Westeros user asking for an Essos country or dashboard
gets the same `404` as for an id that does not exist, so the API never reveals which other countries
or records exist. Endpoints that are off-limits for a role (for example `/dashboard/` for a country
administrator) return `403`.

## Rate limiting

| Who | Limit | Counted per | Setting |
|---|---|---|---|
| Unauthenticated requests (including `/auth/token/`) | 20 per minute | IP address | `API_THROTTLE_ANON` |
| Authenticated requests | 120 per minute | User | `API_THROTTLE_USER` |

Requests over the limit get `429 Too Many Requests` with a `Retry-After` header (seconds):

```json
{"detail": "Request was throttled. Expected available in 42 seconds."}
```

Notes:

- Authentication and permissions are checked before throttling, so an unauthenticated request to a
  protected endpoint gets `401` before it is counted.
- Counters are stored in Django's cache. The default cache is per process, so production deployments
  with several workers should use a shared cache (for example Redis). Large-scale floods should also be
  limited at the proxy or load balancer.

## Errors

DRF's standard error bodies are used throughout.

| Status | When | Body |
|---|---|---|
| `400 Bad Request` | Invalid input or query parameters | Field name → list of messages |
| `401 Unauthorized` | Missing or invalid token | `{"detail": "Authentication credentials were not provided."}` or `{"detail": "Invalid token."}` |
| `403 Forbidden` | Role not allowed to use the endpoint | `{"detail": "Only LEP administrators can view consolidated data."}` |
| `404 Not Found` | Unknown id **or** outside the caller's countries | `{"detail": "No Country matches the given query."}` |
| `429 Too Many Requests` | Rate limit exceeded | `{"detail": "Request was throttled. ..."}` |

Validation error example:

```json
{
  "beneficiary_reference": ["This beneficiary is already registered in this program."],
  "registration_date": ["Registration date cannot be in the future."]
}
```

Error responses never include stack traces or internal details when `DJANGO_DEBUG=False` (the app
refuses to start in that mode without a real secret key).

## Pagination

Every list endpoint (`/countries/`, `/records/`, `/users/`) is paginated the same way: 25 items per
page, navigated with `?page=`.

```json
{
  "count": 36,
  "next": "http://127.0.0.1:8000/api/v1/records/?page=2&status=enrolled",
  "previous": null,
  "results": [ ... ]
}
```

Clients can therefore handle every list response with the same code, and a new list endpoint cannot
accidentally return an unbounded list.

## Versioning

The version is part of the URL (`/api/v1/`). Additive changes (new fields or endpoints) stay in v1.
A breaking change would be released as `/api/v2/` alongside v1, so each country system can upgrade on
its own schedule.

---

## Endpoint reference

Examples use the seeded demo data (`python manage.py seed_demo`). The easiest way to follow them is in a
browser: sign in on the website as the user mentioned, then open the URL. Systems send the same
requests with an `Authorization: Token <key>` header instead (see [POST /auth/token/](#post-authtoken)).

### POST /auth/token/

For systems and scripts (browser users are already authenticated by their login).

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token/ \
     -H "Content-Type: application/json" \
     -d '{"username": "westeros_admin", "password": "development-only-demo-password"}'
```

```json
{"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}
```

Wrong credentials return `400` with `{"non_field_errors": ["Unable to log in with provided credentials."]}`.

### GET /countries/

Countries the caller can see. Signed in as `westeros_admin`:

Open http://127.0.0.1:8000/api/v1/countries/

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [{"id": 1, "name": "Westeros", "is_active": true}]
}
```

An LEP administrator gets all three countries.

### GET /countries/{id}/

One country with its programs and districts (the ids needed to create records).

Open http://127.0.0.1:8000/api/v1/countries/1/

```json
{
  "id": 1,
  "name": "Westeros",
  "is_active": true,
  "programs": [{"id": 1, "name": "Cash Transfer"}, {"id": 2, "name": "School Feeding"}],
  "districts": [
    {"id": 1, "name": "Westeros District 1"},
    {"id": 2, "name": "Westeros District 2"},
    {"id": 3, "name": "Westeros District 3"}
  ]
}
```

`/countries/2/` (Essos) returns `404` for `westeros_admin`.

### GET /countries/{id}/dashboard/

Operational statistics for one country.

Open http://127.0.0.1:8000/api/v1/countries/1/dashboard/

```json
{
  "country": {"id": 1, "name": "Westeros"},
  "beneficiaries": 120,
  "records": 120,
  "by_status": {"enrolled": 36, "registered": 47, "verified": 37},
  "by_program": [
    {"program": "Cash Transfer", "beneficiaries": 64},
    {"program": "School Feeding", "beneficiaries": 56}
  ]
}
```

`beneficiaries` counts distinct people, and `records` counts registrations (a beneficiary can be in several
programs).

### GET /dashboard/

Consolidated statistics across all countries. LEP administrators only. Other roles get `403`.
Signed in as `lep_admin`:

Open http://127.0.0.1:8000/api/v1/dashboard/

```json
{
  "totals": {"countries": 3, "beneficiaries": 300, "records": 300},
  "countries": [
    {"name": "Essos", "beneficiaries": 85},
    {"name": "Ulthos", "beneficiaries": 95},
    {"name": "Westeros", "beneficiaries": 120}
  ],
  "by_program": [
    {"country_name": "Essos", "program_name": "Cash Transfer", "beneficiaries": 37},
    {"country_name": "Essos", "program_name": "School Feeding", "beneficiaries": 48}
  ]
}
```

(`by_program` shortened.)

### GET /records/

Records in the caller's countries, newest registration first.

| Query parameter | Example | Filters by |
|---|---|---|
| `country` | `?country=1` | Country id |
| `program` | `?program=2` | Program id |
| `district` | `?district=3` | District id |
| `status` | `?status=enrolled` | `registered`, `verified` or `enrolled` |
| `page` | `?page=2` | Pagination (25 per page) |

Filters only narrow the caller's own scope: a Westeros user filtering by the Essos id gets an empty list.
Invalid values (for example `?country=abc` or `?status=unknown`) return `400`.

Open http://127.0.0.1:8000/api/v1/records/?status=enrolled

```json
{
  "count": 36,
  "next": "http://127.0.0.1:8000/api/v1/records/?page=2&status=enrolled",
  "previous": null,
  "results": [
    {
      "id": 78,
      "country": 1,
      "country_name": "Westeros",
      "beneficiary_reference": "0078",
      "program": 1,
      "program_name": "Cash Transfer",
      "district": 3,
      "district_name": "Westeros District 3",
      "status": "enrolled",
      "registration_date": "2026-11-26",
      "created_at": "2026-12-06T09:32:41.922762+02:00"
    },
    ...
  ]
}
```

### POST /records/

Registers a beneficiary in a program. Country administrators and officers only (LEP administrators get
`403`, because HQ has read-only access to operational data).

| Field | Required | Notes |
|---|---|---|
| `country` | ✅ | Must be one of the caller's countries |
| `beneficiary_reference` | ✅ | Created in that country if it does not exist yet |
| `program` | ✅ | Must belong to `country` |
| `district` | ✅ | Must belong to `country` |
| `registration_date` | ✅ | `YYYY-MM-DD`, not in the future |
| `status` | | Defaults to `registered` |

Signed in as `westeros_officer`, open http://127.0.0.1:8000/api/v1/records/ and use the form at the
bottom of the page (the **Raw data** tab accepts JSON), or send the same body from a system with a token:

```json
{
  "country": 1,
  "beneficiary_reference": "0500",
  "program": 1,
  "district": 1,
  "registration_date": "2026-12-01"
}
```

`201 Created`:

```json
{
  "id": 301,
  "country": 1,
  "country_name": "Westeros",
  "beneficiary_reference": "0500",
  "program": 1,
  "program_name": "Cash Transfer",
  "district": 1,
  "district_name": "Westeros District 1",
  "status": "registered",
  "registration_date": "2026-12-01",
  "created_at": "2026-12-06T15:10:00.000000+03:00"
}
```

Rejected with `400`:

| Case | Error field |
|---|---|
| Country outside the caller's countries (it looks non-existent) | `country` |
| Program or district from another country | `program` / `district` |
| Same beneficiary already registered in the program | `beneficiary_reference` |
| Registration date in the future | `registration_date` |
| Missing required fields | each missing field |

### GET /users/

LEP administrators see every user. Country administrators see users who have a role in a country they
administer, and only those memberships: a user who is also an officer in another country does not have
that role shown. Country officers get `403`.

Open http://127.0.0.1:8000/api/v1/users/

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 2,
      "username": "westeros_admin",
      "first_name": "",
      "last_name": "",
      "email": "",
      "is_active": true,
      "memberships": [{"country": "Westeros", "role": "country_admin"}]
    },
    {
      "id": 3,
      "username": "westeros_officer",
      "first_name": "",
      "last_name": "",
      "email": "",
      "is_active": true,
      "memberships": [{"country": "Westeros", "role": "country_officer"}]
    }
  ]
}
```
