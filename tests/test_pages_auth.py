import re
from app.extensions import db
from app.models import User
from conftest import PASSWORD

PROTECTED = ['/dashboard/', '/profile/', '/salary/', '/plan/', '/goals/', '/history/', '/reports/',
             '/calculators/', '/calculators/sip', '/calculators/gold', '/calculators/compare',
             '/hub/', '/assistant/', '/account/']


def test_register_login_dashboard_logout_flow(client, run_db):
    r = client.post('/auth/register', data={'username': 'sathish', 'email': 'S@Example.com',
                                            'password': PASSWORD, 'confirm': PASSWORD})
    assert r.status_code == 302 and '/auth/login' in r.headers['Location']
    assert run_db(lambda: db.session.scalar(db.select(User).filter_by(email='s@example.com'))) is not None   # email lowercase
    r = client.post('/auth/login', data={'email': 's@example.com', 'password': PASSWORD})
    assert r.status_code == 302 and r.headers['Location'].endswith('/dashboard/')
    page = client.get('/dashboard/')
    assert page.status_code == 200 and 'Welcome, sathish' in page.get_data(as_text=True)
    assert client.post('/auth/logout').status_code == 302
    after = client.get('/dashboard/')
    assert after.status_code == 302 and '/auth/login' in after.headers['Location']


def test_passwords_are_stored_hashed(run_db, make_user):
    uid = make_user('alice')
    stored = run_db(lambda: db.session.get(User, uid).password_hash)
    assert stored != PASSWORD and PASSWORD not in stored


def test_every_protected_page_redirects_anonymous_users_to_login(client):
    for url in PROTECTED:
        r = client.get(url)
        assert r.status_code == 302 and '/auth/login' in r.headers['Location'], url


def test_registration_validation_and_duplicates(client, make_user):
    make_user('alice')
    bad = [
        {'username': 'alice', 'email': 'new@example.com', 'password': PASSWORD, 'confirm': PASSWORD},       # username taken
        {'username': 'newbie', 'email': 'ALICE@example.com', 'password': PASSWORD, 'confirm': PASSWORD},    # email taken
        {'username': 'newbie', 'email': 'x@example.com', 'password': 'short', 'confirm': 'short'},          # too short
        {'username': 'newbie', 'email': 'x@example.com', 'password': PASSWORD, 'confirm': 'different-one'},  # mismatch
        {'username': 'bad name!', 'email': 'x@example.com', 'password': PASSWORD, 'confirm': PASSWORD},     # characters
    ]
    for data in bad:
        r = client.post('/auth/register', data=data)
        assert r.status_code == 200 and 'is-invalid' in r.get_data(as_text=True), data


def test_wrong_password_and_unknown_email_look_the_same(client, make_user):
    make_user('alice')
    a = client.post('/auth/login', data={'email': 'alice@example.com', 'password': 'wrong-password'})
    b = client.post('/auth/login', data={'email': 'ghost@example.com', 'password': 'wrong-password'})
    assert 'Invalid email or password' in a.get_data(as_text=True)
    assert 'Invalid email or password' in b.get_data(as_text=True)


def test_login_lockout_after_five_failures_even_with_the_right_password(client, make_user):
    make_user('alice')
    for i in range(5):
        r = client.post('/auth/login', data={'email': 'alice@example.com', 'password': 'wrong-%d' % i})
        assert r.status_code == 200
    r = client.post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD})
    assert r.status_code == 429 and 'Too many failed login attempts' in r.get_data(as_text=True)


def test_open_redirect_is_blocked(client, make_user):
    make_user('alice')
    for target in ('//evil.example', '/\\evil.example', 'https://evil.example'):
        c = client.application.test_client()
        r = c.post('/auth/login?next=' + target, data={'email': 'alice@example.com', 'password': PASSWORD})
        assert r.headers['Location'].endswith('/dashboard/'), target
    c = client.application.test_client()
    r = c.post('/auth/login?next=/goals/', data={'email': 'alice@example.com', 'password': PASSWORD})
    assert r.headers['Location'] == '/goals/'


def test_password_reset_flow_is_one_time_and_logs_out_old_sessions(app, client, make_user, login_as, capsys):
    make_user('alice')
    old_session = login_as('alice')
    r = client.post('/auth/forgot', data={'email': 'alice@example.com'})
    assert r.status_code == 302
    link = re.search(r'(http\S+/auth/reset/\S+)', capsys.readouterr().out).group(1)
    path = '/auth/reset/' + link.rsplit('/', 1)[1]

    assert client.get(path).status_code == 200
    assert 'between 8' in client.post(path, data={'password': 'short', 'confirm': 'short'}).get_data(as_text=True)
    r = client.post(path, data={'password': 'brand-new-pass-1', 'confirm': 'brand-new-pass-1'})
    assert r.status_code == 302

    reuse = client.post(path, data={'password': 'another-pass-22', 'confirm': 'another-pass-22'})
    assert reuse.status_code == 302 and '/auth/forgot' in reuse.headers['Location']          # link is one-time
    assert old_session.get('/dashboard/').status_code == 302                                   # old login is dead
    assert 'Invalid' in client.post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD}).get_data(as_text=True)
    assert client.post('/auth/login', data={'email': 'alice@example.com', 'password': 'brand-new-pass-1'}).status_code == 302


def test_forgot_password_does_not_reveal_whether_an_email_exists(client, make_user, capsys):
    make_user('alice')
    known = client.post('/auth/forgot', data={'email': 'alice@example.com'}, follow_redirects=True)
    capsys.readouterr()
    unknown = client.post('/auth/forgot', data={'email': 'nobody@example.com'}, follow_redirects=True)
    out = capsys.readouterr().out
    message = 'If that email is registered'
    assert message in known.get_data(as_text=True) and message in unknown.get_data(as_text=True)
    assert 'nobody@example.com' not in out and 'reset' not in out.lower()


def test_bad_reset_token_is_rejected(client):
    r = client.get('/auth/reset/not-a-real-token', follow_redirects=True)
    assert 'invalid or has expired' in r.get_data(as_text=True)


def test_security_headers_and_friendly_error_page(client, login_as):
    r = client.get('/')
    assert "frame-ancestors 'none'" in r.headers['Content-Security-Policy']
    assert r.headers['X-Frame-Options'] == 'DENY' and r.headers['X-Content-Type-Options'] == 'nosniff'
    missing = client.get('/this-page-does-not-exist')
    assert missing.status_code == 404 and 'Page not found' in missing.get_data(as_text=True)
    assert 'Traceback' not in missing.get_data(as_text=True)
    assert login_as('alice').get('/dashboard/').headers['Cache-Control'] == 'no-store'


def test_landing_page_for_visitors_and_members(client, login_as):
    page = client.get('/').get_data(as_text=True)
    assert 'Plan your salary.' in page and 'Get Started' in page and 'Your data stays yours' in page
    member = login_as('alice').get('/').get_data(as_text=True)
    assert 'Go to Dashboard' in member and 'Get Started' not in member