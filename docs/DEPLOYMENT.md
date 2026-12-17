# Deploying GrowVest 360 on PythonAnywhere (free account)

This guide is for the free "Beginner" account. Menu names on the site may change a little, follow what you see on screen.

## What the free account gives (checked December 2026)

| Item | Free account |
|---|---|
| Web apps | 1, with 1 worker, at `USERNAME.pythonanywhere.com` (HTTPS included) |
| Storage | 512 MiB. Files stay between restarts, so SQLite works |
| CPU | 100 CPU-seconds per day |
| Internet from your app | Allowlist only, HTTPS. `googleapis.com` is on it, so the Gemini assistant works. SMTP is blocked, so reset emails cannot be sent |
| Renewal | The web app must be extended about once a month |

## 1. Before you start

- Tests are green on GitHub and the code is pushed to `main`.
- You have a Gemini API key (a fresh one is best) and have never pasted it into GitHub or chat.
- Python 3.11 or newer must be available on PythonAnywhere (the Gemini SDK needs it). Choose the newest version listed.

## 2. Create the account

Sign up at pythonanywhere.com with a free Beginner account. Your username becomes the web address, so pick a professional one.

## 3. Get the code

Open **Consoles > Bash** and run:

```bash
git clone https://github.com/Sathishkumar252/growvest-360.git
cd growvest-360
```

## 4. Virtual environment and packages

```bash
python3.13 -m venv ~/growvest-venv
source ~/growvest-venv/bin/activate
pip install -r requirements.txt
```

Use the newest Python your account offers instead of `3.13` if needed. Install only once, because installing uses CPU-seconds.

## 5. Settings file

Generate a new secret key (do not reuse your local one):

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Create the settings file:

```bash
nano .env
```

Paste this, fill in your values, then press `Ctrl + O`, `Enter`, `Ctrl + X`:

```
SECRET_KEY=paste-the-new-key
GEMINI_API_KEY=paste-your-gemini-key
FORCE_HTTPS=1
APP_BASE_URL=https://USERNAME.pythonanywhere.com
TRUST_REAL_IP_HEADER=1
DEMO_EMAIL=demo@example.com
DEMO_NOTICE=1
```

Make it private:

```bash
chmod 600 .env
```

## 6. Create the database

```bash
flask --app run db upgrade
```

This creates `growvest.db` in the project folder.

## 7. Create the web app

1. Open the **Web** tab and choose **Add a new web app**.
2. Choose **Manual configuration** and the same Python version you used above.
3. Under **Virtualenv**, enter `/home/USERNAME/growvest-venv`.
4. Under **Code**, set **Source code** to `/home/USERNAME/growvest-360`.
5. Click the **WSGI configuration file** link, delete everything in it, and paste:

```python
import sys

path = '/home/USERNAME/growvest-360'
if path not in sys.path:
    sys.path.insert(0, path)

from wsgi import application  # noqa: E402,F401
```

6. Turn on **Force HTTPS**.
7. Optional: under **Static files** add URL `/static/` with directory `/home/USERNAME/growvest-360/app/static`.
8. Press the green **Reload** button.

Open `https://USERNAME.pythonanywhere.com`.

## 8. Demo account

Register an account with the email you set as `DEMO_EMAIL` and a password you are happy to share publicly. Add sample data (for example income 45,000, a few expenses, one goal, one saved plan). That account cannot change its password or be deleted. Visitors can still register their own accounts, and the banner asks them to use sample numbers only.

## 9. Check it works

- The site opens over HTTPS and the landing page loads with styles.
- Register, log in, add income and expenses, use a calculator, save a plan.
- Ask the assistant one question.
- On your own computer: `curl -I https://USERNAME.pythonanywhere.com` shows `Strict-Transport-Security` and `Content-Security-Policy`.
- The login page has no "Forgot password?" link (email is off on this host).

## Updating the site

```bash
cd ~/growvest-360
source ~/growvest-venv/bin/activate
git pull
pip install -r requirements.txt
flask --app run db upgrade
```

Then press **Reload** on the Web tab.

## Backup

```bash
mkdir -p ~/backups
cp ~/growvest-360/growvest.db ~/backups/growvest-$(date +%F).db
```

Scheduled tasks are not available on new free accounts, so do this by hand before updates.

## Keeping the site alive

Free web apps are switched off if you do not extend them. Open the **Web** tab about every month and press the **Run until / Extend** button. Put a reminder in your calendar.

## Troubleshooting

| Problem | What to check |
|---|---|
| Error page or blank page | **Web** tab > **Error log**, read the last traceback |
| `ModuleNotFoundError` | The **Virtualenv** path on the Web tab is wrong or empty |
| `SECRET_KEY missing` or `too short` | `.env` must be in `~/growvest-360`, with at least 32 characters in `SECRET_KEY` |
| Assistant says it is not set up correctly | Error log shows `Gemini call failed: ClientError 404` (set `GEMINI_MODEL` in `.env`), or a proxy / 403 error (the allowlist blocked the request) |
| Everyone gets "too many failed attempts" | `TRUST_REAL_IP_HEADER=1` is missing, so all visitors share one IP |
| Page has no styling | Add the static files mapping from step 7 |
| Site is slow or paused | The 100 CPU-seconds for the day may be used up, check the **Account** tab |
| Site says it is disabled | Extend the web app on the Web tab |

## Security notes

- Use a new `SECRET_KEY` and a fresh Gemini key on the server.
- Never commit `.env`. Keep it at `chmod 600`.
- This is a demo host. Anyone can register, so do not enter real financial details.