import os
from datetime import timedelta
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'growvest.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Cookies and sessions ---
    # Production-la (HTTPS) FORCE_HTTPS=1 set pannunga. Local http-la 1 pottaa login velai seiyaadhu.
    FORCE_HTTPS = os.environ.get('FORCE_HTTPS') == '1'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = FORCE_HTTPS
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = FORCE_HTTPS
    REMEMBER_COOKIE_DURATION = timedelta(days=14)       # default 365 days romba athigam
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)     # 2 hours inactive-ah irundhaa auto logout
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 4                   # form token 4 hours

    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    # Model peru maarinaa .env-la GEMINI_MODEL maathunga (code maatha vendaam)
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL') or 'gemini-3.6-flash'

    # Password reset email (optional). Illa na reset link terminal-la print aagum (debug mode mattum).
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_FROM = os.environ.get('MAIL_FROM')
    # Deploy panna aprm: https://unga-site.com (reset link-ku, Host header-ah nambaama)
    APP_BASE_URL = os.environ.get('APP_BASE_URL')

    # --- Deployment (PythonAnywhere maathiri proxy-ku pinnaadi) ---
    # Proxy oru "X-Real-IP" header-ah set pannum-nu theriyum-bodhu mattum 1 vainga. Illa na yaarum IP-ah poi sollalaam.
    TRUST_REAL_IP_HEADER = os.environ.get('TRUST_REAL_IP_HEADER') == '1'
    # Public demo account (password maatha / delete panna mudiyaadhu)
    DEMO_EMAIL = (os.environ.get('DEMO_EMAIL') or '').strip().lower() or None
    # 1 pottaa "demo site, sample numbers mattum" banner varum
    DEMO_NOTICE = os.environ.get('DEMO_NOTICE') == '1'