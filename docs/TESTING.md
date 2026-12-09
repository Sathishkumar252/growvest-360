# Testing

## Run the tests

```bash
python -m pytest -q
```

Run one file or one test:

```bash
python -m pytest tests/test_pages_money.py -q
python -m pytest -q -k "goal_lifecycle"
```

## How the tests are organised

| File | Type | What it covers |
|---|---|---|
| `test_investment_engine.py`, `test_recommendation.py`, `test_goals.py`, `test_reports.py`, `test_formatting.py`, `test_history_helpers.py` | Unit | Calculation engines, rules, formatting, CSV safety |
| `test_security.py`, `test_hardening.py`, `test_account.py`, `test_assistant.py`, `test_investment_info.py` | Unit | Reset tokens, rate limiter, headers and error pages, account deletion, AI prompt safety and error mapping, Hub data |
| `test_pages_auth.py` | Page-level | Register, login, logout, lockout, open redirect, password reset, headers |
| `test_pages_money.py` | Page-level | Salary, dashboard, calculators, plan, goals |
| `test_pages_extras.py` | Page-level | Profile, reports and CSV, Hub, assistant, account, whole-navbar smoke test |

Page-level tests create the real app with `create_app()` and an in-memory SQLite database, so they exercise routing, forms, templates and the database together.

## Fixtures (tests/conftest.py)

| Fixture | Use |
|---|---|
| `app`, `client` | A fresh app and anonymous test client for each test |
| `make_user('alice')` | Creates a user (once) and returns the id |
| `login_as('alice')` | Returns a new test client logged in as that user |
| `run_db(lambda: ...)` | Runs a database query inside an app context |
| `fake_gemini` (in `test_pages_extras.py`) | Replaces the Gemini client so tests never call the network |

Rate limiters are cleared before every test.

## What the tests check

- Calculations against hand-checked values (for example a SIP of Rs 5,000 for 10 years at 12% gives Rs 11,61,695.38).
- Every protected page redirects anonymous visitors to login.
- **Data isolation:** one user can never see, change or delete another user's records.
- Validation rejects bad input and does not save it.
- The AI never receives a name, email or goal title, and numbers only when the user ticks the box. Failed AI answers are not saved. AI replies are HTML-escaped.
- Password reset links work once, and a password change logs out other devices.
- Deleting an account removes every row that belongs to the user and nothing else.

## What is not covered

- JavaScript and charts (Chart.js) in a real browser, and the Content Security Policy in a browser. Check these by hand.
- Real calls to the Gemini API and real email sending. The tests use fakes.
- Behaviour with several server processes (the rate limiter is per process).
- PostgreSQL.

## Manual checklist before a release

1. Open the browser console (F12) on Dashboard, a calculator, Reports and Assistant. There should be no Content Security Policy errors.
2. Phone width (375 px): the menu opens, no sideways scrolling.
3. Register a test account, add data, save a plan, delete the account.
4. Ask the assistant one question with and one without the numbers box ticked.

## A lesson from writing these tests

If a fixture keeps an application context open while requests run, Flask reuses it, and Flask-Login's `current_user` stays cached between requests. Different test clients then look logged in as the same user, and isolation tests can pass for the wrong reason. The `app` fixture here closes the context before yielding, and tests use `run_db` for database access.