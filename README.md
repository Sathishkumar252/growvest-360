# GrowVest 360

[![Tests](https://github.com/Sathishkumar252/growvest-360/actions/workflows/tests.yml/badge.svg)](https://github.com/Sathishkumar252/growvest-360/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-blue)

**A personal finance planner for salaried people in India.** Add your income and expenses, see what is left, compare SIP, gold, FD and RD side by side, get a rule-based budget plan, track goals and ask an AI assistant to explain things in plain English.

> Live demo: _coming soon_
> Educational tool, not regulated investment advice.

## Why I built it

Many people get a salary but do not know how much to save, how much to keep for emergencies, or how options like SIP, RD, FD and gold compare. GrowVest 360 turns a salary into a clear monthly plan, with honest and clearly labelled estimates.

## Screenshots

| Dashboard | Budget plan |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Budget plan](docs/screenshots/plan.png) |

| Compare options | AI assistant |
|---|---|
| ![Compare](docs/screenshots/compare.png) | ![Assistant](docs/screenshots/assistant.png) |

## Features

- **Salary analyzer:** income (monthly or annual) and expenses by category and month, remaining balance, savings rate.
- **Dashboard:** key numbers, financial health message, 6-month chart, goals summary, last planned investing.
- **Calculators:** SIP, FD, RD, compound interest, gold scenarios, and a side-by-side comparison of SIP, RD, gold and a savings account with a growth chart.
- **Investment Hub:** plain-language guides for six options with risk, return basis, liquidity, advantages, disadvantages and tax rules (dated, "as of 28 November 2026").
- **Budget plan:** a rule-based split of your monthly surplus. The emergency fund comes first, the investing split follows your risk comfort and time horizon, and you can adjust it.
- **Goal tracker:** goals with deposits and withdrawals, status (on track, behind, overdue, completed) and the monthly amount needed.
- **History and reports:** saved plans and calculations, annual report, print to PDF, CSV export of your data.
- **AI assistant (Google Gemini):** explains concepts and your numbers in simple English. Your numbers are sent only when you tick a box.
- **Accounts:** register, login, forgot password (signed one-time links), change password, delete account and all data.
- **Responsive dark UI** with Indian number format (₹4,20,000.00).

## Design principles

1. **The AI explains, the code calculates.** Every number comes from deterministic Python functions using exact `Decimal` arithmetic. The AI never does the maths.
2. **Honest labels.** Results are marked as assumed, estimated or fixed by the bank. Nothing is presented as a guaranteed return.
3. **Privacy by design.** Name, email and goal names are never sent to the AI. Numbers are sent only if the user opts in for that question. Users can export or delete everything.
4. **Safety first.** The plan never suggests investing money needed for essentials, and it builds the emergency fund before investing.

## Tech stack

Python, Flask (app factory and blueprints), Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-Login, Flask-WTF (CSRF), SQLite, Bootstrap 5, Chart.js 4, `google-genai` (Gemini), pytest, GitHub Actions.

## Architecture

```
Browser (Bootstrap, Chart.js)
        |
Flask blueprints  (auth, salary, calculators, plan, goals, assistant, ...)
        |
Services          (pure functions: finance_engine, investment_engine,
        |          recommendation, goals, reports, assistant prompts)
SQLAlchemy models --> SQLite
```

Blueprints handle HTTP, forms and permissions. Services hold the maths and rules and do not depend on Flask, so they are easy to unit test.

## Project structure

```
growvest-360/
├── app/
│   ├── __init__.py        # create_app() factory
│   ├── extensions.py      # db, login manager, CSRF, migrate
│   ├── hardening.py       # security headers, error pages
│   ├── models/            # users, finance, goals, history, assistant
│   ├── services/          # calculation engines, rules, helpers
│   ├── auth/ recovery/ account/ profile/ salary/ dashboard/
│   ├── calculators/ hub/ plan/ goals/ history/ reports/ assistant/ main/
│   ├── templates/
│   └── static/css/
├── migrations/            # Alembic migrations
├── tests/                 # unit and page-level tests
├── docs/                  # TESTING.md, screenshots
├── config.py
├── run.py
└── requirements.txt
```

## Getting started

Needs Python 3.12 or newer.

```bash
git clone https://github.com/Sathishkumar252/growvest-360.git
cd growvest-360
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python -c "import secrets; print(secrets.token_hex(32))"
```

Create a file named `.env` in the project folder (never commit it):

```
SECRET_KEY=paste-the-generated-key-here
GEMINI_API_KEY=
```

Create the database and start the app:

```bash
flask --app run db upgrade
python run.py
```

Open http://127.0.0.1:5000. The AI assistant needs a free Gemini API key from Google AI Studio. Without it the rest of the app works normally.

### Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | yes | Signs sessions and reset links. At least 32 random characters. |
| `DATABASE_URL` | no | Database URL. Default is a local SQLite file. |
| `GEMINI_API_KEY` | no | Enables the AI assistant. |
| `GEMINI_MODEL` | no | Model name. Default `gemini-3.6-flash`. Change it if Google renames models. |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM` | no | SMTP settings for password reset emails. Without them the reset link is printed in the terminal in debug mode. |
| `APP_BASE_URL` | production | Base URL used in reset links, so the Host header is not trusted. |
| `FORCE_HTTPS` | production | Set to `1` behind HTTPS to mark cookies `Secure` and enable HSTS. |

## How the calculations work

- **SIP:** instalments at the start of each month, monthly compounding. `FV = P x (((1+i)^n - 1) / i) x (1+i)` with `i = annual rate / 12`.
- **FD:** `A = P (1 + r/n)^(n t)`, quarterly compounding by default.
- **RD:** every monthly deposit compounds until maturity.
- **Gold:** a what-if with three scenarios (your rate minus 3, your rate, plus 3 percentage points). It is not a forecast.
- **Budget plan:** emergency fund target = essential expenses x target months.

| Emergency fund stage | Emergency | Investing | Wants |
|---|---|---|---|
| Below 3 months of essentials | 80% | 0% | 20% |
| Between 3 months and target | 40% | 50% | 10% |
| Target reached | 0% | 85% | 15% |

Money is rounded half-up to paise. The monthly amount a goal needs is rounded up so it never falls short.

## Tests

```bash
python -m pytest -q
```

100+ automated tests: unit tests for the calculation engines and helpers, and page-level tests that run the real app against an in-memory database (login, validation, data isolation between users, calculators, plan, goals, assistant, account deletion). GitHub Actions runs them on Python 3.12 and 3.14 for every push. See [docs/TESTING.md](docs/TESTING.md).

## Security

- Passwords hashed (Werkzeug). CSRF protection on every form.
- Login lockout after repeated failures, equal timing for unknown emails, open-redirect protection.
- Password reset links are signed, expire in 30 minutes, work once, and a password change logs out all other sessions.
- Every query is filtered by the logged-in user. Other users' records return 404.
- Security headers (CSP, X-Frame-Options, nosniff, Referrer-Policy), HttpOnly and SameSite cookies, 2-hour idle timeout, friendly error pages without stack traces.
- CSV exports are protected against spreadsheet formula injection.
- The AI never receives name, email or goal names, and its replies are HTML-escaped.

## Known limitations

- Rate limiting is in memory, so it resets when the server restarts and is per process.
- The Content Security Policy allows inline scripts (`unsafe-inline`) because some templates use small inline scripts.
- No email verification or two-factor login yet.
- SQLite by default. PostgreSQL is intended via `DATABASE_URL` but not tested yet.
- Income is stored as recurring entries, not per month, so reports use the current income for every month.
- Tax rules and scheme rates change. The Hub shows an "as of" date and links no official source yet. Always verify before acting.
- Saved history lines and AI text use international number format.

## Roadmap

Deployment with a persistent database, real mutual fund data, an investments tracker, government bonds in the Hub, email verification, nonce-based CSP.

## Disclaimer

GrowVest 360 is an educational project. It does not give regulated investment, tax or legal advice. Market-linked returns are not guaranteed.

## Author

Built by Sathishkumar M ([@Sathishkumar252](https://github.com/Sathishkumar252)). See [LICENSE](LICENSE).