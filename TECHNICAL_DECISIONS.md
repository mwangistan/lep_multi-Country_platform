# Technical decisions

The main choices behind the platform, the alternatives considered and their trade-offs, followed by
answers to the assessment questions. Architecture and schema are described in
[ARCHITECTURE.md](ARCHITECTURE.md), and the API in [API.md](API.md).

## 1. Multi-tenancy and access

| Decision | Alternatives considered | Why, and the trade-off |
|---|---|---|
| All access rules in `core/access.py` (`visible_countries`, `admin_countries`, `writable_countries`) | Checks written in each view, or an access-scope class | One small module to review and test. Plain functions returning querysets are easy to read and reuse in web views, the API and serializers |
| Roles through a `Membership(user, country, role)` table | Django groups and permissions, a `country` field on the user | Groups cannot express "administrator of Westeros only", and a single country field rules out staff working in two countries. Database constraints keep memberships valid |
| Custom `User` model, empty for now | Django's built-in user | Django recommends it at the start of a project. Changing it later is a painful migration |
| LEP administrators have read-only access to records | Full write access everywhere | HQ oversees and country staff enter operational data, so mistakes in one country cannot come from HQ. Easy to change if LEP needs it |

## 2. Data model

| Decision | Alternatives considered | Why, and the trade-off |
|---|---|---|
| `District` and `Program` as per-country tables | Free-text fields on the record | Prevents spelling variants that split dashboard figures, and lets each country manage its own lists |
| Protected deletes (`on_delete=PROTECT`) and an `is_active` flag on countries | Cascading deletes | Deleting a country or program can never silently remove operational data. Countries are deactivated instead |
| Fixed record statuses (`registered`, `verified`, `enrolled`) | Configurable statuses and workflows | Enough for the prototype. The configurable design is described in section 4 |
| SQLite by default, PostgreSQL when the `DB_*` environment variables are set | PostgreSQL only, or PostgreSQL in Docker | Reviewers can run the project without installing a database, and the same code runs on PostgreSQL (migrations and tests verified on PostgreSQL 16). Docker was left out to keep setup simple |

## 3. API and security

| Decision | Alternatives considered | Why, and the trade-off |
|---|---|---|
| DRF token authentication plus the login session | JWT, API keys, HTTP Basic | Built in, no extra package, revocable per user. Tokens do not expire, so JWT with short-lived access tokens is the planned upgrade. |
| Pagination on every list endpoint (25 per page) | Only on records | One response shape for all lists, and no endpoint can return an unbounded list by accident |
| Demo data through a `seed_demo` command that refuses to run when `DEBUG` is off | Data migrations | Repeatable local setup with the PDF's figures. Demo accounts can never be created in production |

## 4. What was not built

The brief favours a well-structured solution over a large one, so these were designed but left out.

**Configurable workflows.** Statuses and transitions stored as data:

- `Workflow`: a named, reusable status flow
- `WorkflowStatus`: the statuses of a workflow, each mapped to a shared category (pending, active,
  completed, closed) so HQ can still compare countries
- `WorkflowTransition`: allowed moves between statuses, optionally restricted to country administrators
- Each country has a default workflow, and a program can use a different one. Records follow their
  program's workflow.

This was postponed because records currently have three linear statuses, so a workflow engine would add
models and rules without changing any behaviour the brief asks for.

**Audit history.** Timestamps show when rows changed, and the Django admin logs who changed what there.
A full change history (who changed which field through the API) would use a history table or
`django-simple-history`.

## 5. Assessment questions

### 1. How would you deploy and maintain this application across Westeros, Essos and Ulthos?

One codebase and one release process for all countries, with countries differing only through data and
configuration. By default a single deployment with one PostgreSQL database serves all three, which is the
simplest to run and gives HQ direct reporting. If a country's regulations require its data to stay in
the country, it gets its own deployment of the same code in that region, and HQ reads its figures
through the API.

### 2. How would you accommodate a country introducing a substantially different operational workflow?

It depends on what differs:

- **Different steps or approvals:** build the workflow tables from section 4 and give that country (or
  only the affected programs) its own workflow. Existing countries keep theirs, and the shared status
  categories keep HQ figures comparable.
- **Different data to collect:** add per-country fields, either as typed settings or as validated extra
  fields stored in a JSON column on the beneficiary or record.

In every case the rule is the same: no `if country == ...` branches in shared code.

### 3. What are the biggest architectural or technical risks in your implementation?

1. **Tokens do not expire.** A leaked token works until someone deletes it. Replacing DRF tokens with
   JWT (short-lived access tokens plus refresh tokens) would limit how long a leaked token is usable.
2. **Limited audit trail.** Records created through the API store when they changed, but not who changed
   them (changes made in the Django admin are logged with the user). An audit log library such as
   `django-simple-history` or `django-auditlog` would record who changed what, through any interface.
3. **One shared database** means one outage or one bad migration affects every country, and it may not
   satisfy data-residency rules without the separate-deployment option.

### 4. If you had another week, what would you improve and why?

1. **JWT authentication** with short-lived access tokens and refresh rotation, to remove the
   non-expiring token risk.
2. **Docker Compose for local development** (the app and PostgreSQL started with one command, with
   credentials read from an untracked `.env` file), so everyone develops on the same database as
   production without installing PostgreSQL by hand.
3. **PostgreSQL row-level security** as a database-enforced isolation layer, because isolation is the
   most important property of the platform.
4. **Configurable workflows and per-country settings** from section 4, to show country customisation
   beyond reference data.
5. **Audit history** of who changed which record, which matters for beneficiary data.
6. **More tests and CI:** broader API and view tests