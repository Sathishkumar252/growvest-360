import pytest
from app import create_app
from app.extensions import db
from app.models import User
from conftest import PytestConfig, PASSWORD


class ProdLikeConfig(PytestConfig):
    """Free demo host maadhiri: email illa, proxy-ku pinnaadi, shared demo account."""
    TESTING = False
    MAIL_SERVER = None
    TRUST_REAL_IP_HEADER = True
    DEMO_EMAIL = 'demo@example.com'
    DEMO_NOTICE = True


@pytest.fixture()
def prod_app():
    app = create_app(ProdLikeConfig)
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


def add_user(app, name, email):
    with app.app_context():
        user = User(username=name, email=email)
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()


def test_forgot_password_is_hidden_when_email_is_not_set_up(prod_app):
    c = prod_app.test_client()
    assert 'Forgot password?' not in c.get('/auth/login').get_data(as_text=True)
    page = c.get('/auth/forgot').get_data(as_text=True)
    assert 'not switched on' in page and 'name="email"' not in page
    assert 'not switched on' in c.post('/auth/forgot', data={'email': 'x@example.com'}).get_data(as_text=True)


def test_forgot_password_link_is_shown_when_email_works(client):
    assert 'Forgot password?' in client.get('/auth/login').get_data(as_text=True)


def test_demo_banner_follows_the_setting(prod_app, client):
    assert 'Demo site' in prod_app.test_client().get('/').get_data(as_text=True)
    assert 'Demo site' not in client.get('/').get_data(as_text=True)


def test_shared_demo_account_cannot_change_password_or_be_deleted(prod_app):
    add_user(prod_app, 'demo', 'demo@example.com')
    c = prod_app.test_client()
    assert c.post('/auth/login', data={'email': 'demo@example.com', 'password': PASSWORD}).status_code == 302
    changed = c.post('/account/password', data={'current_password': PASSWORD, 'new_password': 'brand-new-pass-1',
                                                'confirm_password': 'brand-new-pass-1'}, follow_redirects=True)
    assert 'shared demo account' in changed.get_data(as_text=True)
    deleted = c.post('/account/delete', data={'delete_password': PASSWORD, 'understand': 'y'}, follow_redirects=True)
    assert 'shared demo account' in deleted.get_data(as_text=True)
    fresh = prod_app.test_client()
    assert fresh.post('/auth/login', data={'email': 'demo@example.com', 'password': PASSWORD}).status_code == 302


def test_login_lockout_uses_the_real_ip_header_behind_a_proxy(prod_app):
    add_user(prod_app, 'alice', 'alice@example.com')
    c = prod_app.test_client()
    first_visitor = {'X-Real-IP': '198.51.100.1'}
    for i in range(5):
        c.post('/auth/login', data={'email': 'alice@example.com', 'password': 'wrong-%d' % i}, headers=first_visitor)
    blocked = c.post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD}, headers=first_visitor)
    assert blocked.status_code == 429
    other = c.post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD},
                   headers={'X-Real-IP': '198.51.100.2'})
    assert other.status_code == 302                       # a different real visitor is not blocked