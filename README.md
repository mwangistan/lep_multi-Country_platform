# LEP Multi-Country Platform

The original assessment brief is kept in [ASSESSMENT_BRIEF.md](ASSESSMENT_BRIEF.md).

## 1. Requirements

- Python 3.10+
- pip
- SQLite for local development (no setup needed), or PostgreSQL by setting the `DB_*` variables
  (see [Configuration](#6-configuration)). Tested with PostgreSQL 16.

## 2. Run locally

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # demo countries, records and users (see below)
python manage.py createsuperuser    # optional: your own account for /admin/
python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in with one of the demo users below. Log in as different users to
see country separation: `westeros_admin` only sees Westeros, `lep_admin` sees all countries.

The Django admin is at http://127.0.0.1:8000/admin/ (use the superuser account).

## 3. Demo users

`python manage.py seed_demo` creates Westeros, Essos and Ulthos with 120, 85 and 95 beneficiaries
(the illustrative figures), one operational record each, and these users:

| Username | Role | Country |
|---|---|---|
| `lep_admin` | LEP Administrator | All countries |
| `westeros_admin` | Country Administrator | Westeros |
| `westeros_officer` | Country Officer | Westeros |
| `essos_admin` | Country Administrator | Essos |
| `ulthos_officer` | Country Officer | Ulthos |

The demo users' password comes from the `DEMO_USER_PASSWORD` environment variable, defaulting to
`development-only-demo-password` (the same dev-only pattern as `DJANGO_SECRET_KEY`). The password is
only set when a user is first created.

The command is safe to re-run (it never deletes or duplicates data) and refuses to run when `DEBUG` is off.

## 4. Using the API

Get a token, then send it with each request:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token/ \
     -H "Content-Type: application/json" \
     -d '{"username": "westeros_admin", "password": "development-only-demo-password"}'
# {"token": "9944b09199c62bcf..."}

curl -H "Authorization: Token 9944b09199c62bcf..." http://127.0.0.1:8000/api/v1/countries/
```

When logged in through the website, the API is also browsable at http://127.0.0.1:8000/api/v1/countries/.
Full list of endpoints, permissions, examples, errors and rate limits: [API.md](API.md).

## 5. Running tests

```bash
python manage.py test
```

Tests cover the dashboard, token authentication, country scoping (other countries are invisible),
role permissions and record validation.

## 6. Configuration

Settings are read from environment variables. `.env.example` lists them. Export them in your shell

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_DEBUG` | `True` | Set to `False` in any shared environment or on Production|
| `DJANGO_SECRET_KEY` | dev-only key | **Required when `DJANGO_DEBUG=False`**. The app refuses to start with the default key |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated host names |
| `DEMO_USER_PASSWORD` | `development-only-demo-password` | Password for `seed_demo` users (local only) |
| `API_THROTTLE_ANON` | `20/minute` | Rate limit per IP for unauthenticated API requests (including login) |
| `API_THROTTLE_USER` | `120/minute` | Rate limit per user for authenticated API requests |
| `DB_NAME` | unset | PostgreSQL database name. When unset, the local SQLite file is used |
| `DB_USER`, `DB_PASSWORD` | empty | PostgreSQL credentials |
| `DB_HOST`, `DB_PORT` | `localhost`, `5432` | PostgreSQL server |

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Using PostgreSQL (optional)

SQLite needs no setup. To run on PostgreSQL instead, create a database and a user, then set the `DB_*`
variables. The user needs `CREATEDB` because Django's test runner creates a separate test database.
These steps were tested on Linux with PostgreSQL 16. Replace `choose-a-password` with your
own password.

```bash
sudo apt install postgresql
sudo -u postgres psql -c "CREATE ROLE lep LOGIN PASSWORD 'choose-a-password' CREATEDB"
sudo -u postgres psql -c "CREATE DATABASE lep OWNER lep"

export DB_NAME=lep DB_USER=lep DB_PASSWORD=choose-a-password
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

On macOS and Windows, install PostgreSQL with the platform's usual installer and create the same user and
database. A Docker Compose setup (planned, see [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md)) would
make this a single command on every platform.

## 7. Deployment notes

- Run with `DJANGO_DEBUG=False`, a unique `DJANGO_SECRET_KEY` per environment and the correct
  `DJANGO_ALLOWED_HOSTS`, behind HTTPS.
- Use PostgreSQL by setting `DB_NAME`, `DB_USER`, `DB_PASSWORD` and `DB_HOST`. Apply migrations with
  `python manage.py migrate` on every deploy.
- Rate-limit counters live in Django's cache. The default cache is per process, so use a shared cache
  (e.g. Redis) when running several workers.
- API tokens do not expire. Revoke one by deleting it in the admin (**Tokens**).

How the platform would be deployed and operated across countries is covered in
[ARCHITECTURE.md](ARCHITECTURE.md).

## 8. Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): application structure, multi-tenancy, deployment across countries, database schema
- [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md): decisions, alternatives and trade-offs
- [API.md](API.md): endpoints, authentication, permissions, examples, errors and rate limits
- [ASSESSMENT_BRIEF.md](ASSESSMENT_BRIEF.md): the original assessment brief

## 9. Use of AI tools

I designed the solution and made the technical decisions, using an AI assistant (GitHub Copilot) to
compare options, draft parts of the code and documentation, and review changes. I reviewed everything it produced
