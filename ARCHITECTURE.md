# Architecture

How the LEP platform is structured, how country data is kept separate, how headquarters gets
consolidated figures, and how it would be deployed across Westeros, Essos and Ulthos. The database
schema is at the end.

## 1. Overview

The platform is a single Django application with one database shared by all countries. Every piece of
country-owned data is linked to its country, and every query a user triggers is filtered to the countries
that user is allowed to see.

There are two ways in:

- **Web dashboard** for people. Users sign in and see beneficiary figures for their countries. LEP
  administrators see all countries.
- **REST API** under `/api/v1/` for country systems, scripts and the browser. Systems authenticate with
  a token, and browser users with their login session.

Both use the same access rules (`core/access.py`) and the same aggregation code (`core/stats.py`), so the
web dashboard and the API always agree on what a user may see.

## 2. How the application is structured

| Part | Responsibility |
|---|---|
| `core/models.py` | Countries, districts, programs, beneficiaries, operational records, users and role memberships |
| `core/access.py` | Tenant isolation: which countries a user may see, administer or create records in |
| `core/stats.py` | Dashboard aggregations, shared by web and API |
| `core/views.py`, templates | Web dashboard |
| `api/` | REST API (Django REST Framework): views, serializers, permissions, URLs |
| `ve_platform/settings.py` | Configuration from environment variables, authentication, pagination, rate limits |

`core` owns the data and the rules, and `api` is a thin layer over it. Every request is authenticated,
checked against the user's role, filtered to the user's countries through `access.py`, and rate limited
on the API.

## 3. Multi-tenancy and data isolation

**Approach: shared database, row-level tenancy.** Each country is a row in `Country`, and every table
with country data has a `country` foreign key. Users get roles per country through `Membership`
(LEP Administrator for all countries, Country Administrator or Country Officer for assigned countries).
What each role can do is listed in [API.md](API.md#authorization).

**How isolation is enforced**

- **One place for the rules.** Views and serializers get their countries from `access.py` instead of
  writing their own checks.
- **Scoped queries.** Data is filtered before it is loaded, so another country's objects are simply not
  found and the API returns `404`, the same as for an id that does not exist.
- **Database checks.** A record's district, program and beneficiary must belong to its country, checked on
  every save, and unique constraints prevent duplicates within a country. Tests cover the isolation rules.


## 4. Country customisation

Countries differ through data, not code branches such as `if country == "Essos"`. Each country has its
own reference data, its programs and districts, managed in the admin without code changes.

Further customisation (per-country settings and workflows) is discussed in
[TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md).

## 5. Deployment and maintenance across countries

**Setup**

- **One codebase and one release process.** Countries differ through data and configuration, never
  through separate code branches.
- **Central deployment by default.** One deployment and one PostgreSQL database serve all countries,
  which is simplest to operate and gives HQ direct reporting.
- **Separate deployment where required.** If a country's data must stay in the country, it gets its own
  deployment of the same code and its own database in that region. HQ reads its figures through the API.

**Maintenance**

- Tests run on every change, and releases go to staging before each production environment.
- Migrations ship with the code and run on every deploy.
- Onboarding a new country is data entry in the admin, not a code change.

## 6. Database schema

All tables except `User` have `created_at` and `updated_at`.

| Model | Key fields | Relationships | Rules |
|---|---|---|---|
| `Country` | `name`, `is_active` | Has districts, programs, beneficiaries, records, memberships | Name unique. Deactivated, not deleted |
| `District` | `name` | Country (protected) | Name unique per country |
| `Program` | `name`, `is_active` | Country (protected) | Name unique per country |
| `Beneficiary` | `reference` | Country (protected) | Reference unique per country. No personal data |
| `OperationalRecord` | `status` (`registered`, `verified`, `enrolled`), `registration_date` | Country, beneficiary, program, district (all protected) | One record per beneficiary and program. All links in the same country. Indexed on (country, status) and (country, registration date) |
| `User` | Django's standard user fields | Has memberships | Project-owned model so fields can be added later |
| `Membership` | `role` (`lep_admin`, `country_admin`, `country_officer`) | User, country (nullable) | LEP administrators have no country, country roles must have one. One role per user per country |
| `Token` | API token | User | Provided by Django REST Framework. Delete to revoke |

- **Protected deletes:** countries, districts, programs and beneficiaries cannot be deleted while other
  data refers to them, so data is never lost as a side effect. 
- **Constraints in the database:** uniqueness hold for every way data is written (admin,
  API, scripts).
- **Migrations** are committed with the code and database-independent: the same files build the schema on
  SQLite (the local default) and PostgreSQL (selected with the `DB_*` environment variables, verified on
  PostgreSQL 16).
