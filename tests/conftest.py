"""Shared fixtures: real create_app() with an in-memory database for every test."""
import pytest
from config import Config
from app import create_app
from app.extensions import db
from app.models import User, UserSettings
from app.auth import routes as auth_routes
from app.account import routes as account_routes
from app.recovery import routes as recovery_routes
from app.assistant import routes as assistant_routes

PASSWORD = 'correct-horse-9'


class PytestConfig(Config):
    TESTING = True
    SECRET_KEY = 'pytest-secret-key-' + 'x' * 32
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    WTF_CSRF_ENABLED = False
    MAIL_SERVER = None
    APP_BASE_URL = None
    GEMINI_API_KEY = 'test-key'
    GEMINI_MODEL = 'test-model'


@pytest.fixture(autouse=True)
def reset_rate_limiters():
    """Rate limiters module-level, so every test starts with empty counters."""
    for limiter in (auth_routes.login_failures, auth_routes.ip_failures, auth_routes.register_limiter,
                    account_routes.password_failures, recovery_routes.forgot_limiter,
                    assistant_routes.short_limiter, assistant_routes.daily_limiter):
        limiter._hits.clear()


@pytest.fixture()
def app():
    # NOTE: requests-ku munnaadi app context-ah close pannidurom. Context-ah open-ah vechirundha Flask-Login-oda
    # current_user ellaa requests-layum "otti" kollum (vera client-um login aagiruka maadhiri theriyum).
    app = create_app(PytestConfig)
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def run_db(app):
    """run_db(lambda: ...) runs a database query inside an app context and returns the result."""
    def _run(fn):
        with app.app_context():
            return fn()
    return _run


@pytest.fixture()
def make_user(app):
    """make_user('alice') creates the user (once) and returns the user id."""
    def _make(name='alice', password=PASSWORD, with_profile=True):
        with app.app_context():
            user = db.session.scalar(db.select(User).filter_by(username=name))
            if user is None:
                user = User(username=name, email='{}@example.com'.format(name))
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
                if with_profile:
                    db.session.add(UserSettings(user_id=user.id, family_members=1, risk_tolerance='medium',
                                                horizon_years=5, emergency_target_months=6))
                    db.session.commit()
            return user.id
    return _make


@pytest.fixture()
def login_as(app, make_user):
    """login_as('alice') returns a NEW test client that is logged in as that user."""
    def _login(name='alice'):
        make_user(name)
        c = app.test_client()
        r = c.post('/auth/login', data={'email': '{}@example.com'.format(name), 'password': PASSWORD})
        assert r.status_code == 302, 'login failed for ' + name
        return c
    return _login


def count(model, user_id=None):
    q = db.select(db.func.count()).select_from(model)
    if user_id is not None:
        q = q.where(model.user_id == user_id)
    return db.session.scalar(q)