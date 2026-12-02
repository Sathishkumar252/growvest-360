import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'growvest.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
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