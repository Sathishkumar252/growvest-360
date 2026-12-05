import os
from flask import Flask, abort, session
from flask_wtf.csrf import CSRFProtect
from app.hardening import init_security

TEMPLATES = os.path.join(os.path.dirname(__file__), '..', 'app', 'templates')


def make_app(**config):
    app = Flask(__name__, template_folder=TEMPLATES)
    app.config.update(SECRET_KEY='x' * 40, TESTING=False, PROPAGATE_EXCEPTIONS=False, **config)
    init_security(app)

    @app.route('/')
    def home():
        return 'hello'

    @app.route('/forbidden')
    def forbidden():
        abort(403)

    @app.route('/limited')
    def limited():
        abort(429)

    @app.route('/boom')
    def boom():
        abort(500)

    @app.route('/login-as-user')
    def login_as_user():
        session['_user_id'] = '1:abc'
        return 'ok'

    @app.route('/submit', methods=['POST'])
    def submit():
        return 'saved'

    return app


def test_security_headers_are_present():
    r = make_app().test_client().get('/')
    h = r.headers
    assert "frame-ancestors 'none'" in h['Content-Security-Policy']
    assert "object-src 'none'" in h['Content-Security-Policy']
    assert "form-action 'self'" in h['Content-Security-Policy']
    assert h['X-Content-Type-Options'] == 'nosniff'
    assert h['X-Frame-Options'] == 'DENY'
    assert h['Referrer-Policy'] == 'strict-origin-when-cross-origin'
    assert 'camera=()' in h['Permissions-Policy']
    assert 'Strict-Transport-Security' not in h           # plain http local-la HSTS illa
    assert 'Cache-Control' not in h or 'no-store' not in h['Cache-Control']


def test_hsts_only_when_https_is_forced():
    r = make_app(SESSION_COOKIE_SECURE=True).test_client().get('/')
    assert 'max-age=31536000' in r.headers['Strict-Transport-Security']


def test_logged_in_pages_are_not_cached():
    c = make_app().test_client()
    c.get('/login-as-user')
    assert c.get('/').headers['Cache-Control'] == 'no-store'


def test_friendly_error_pages_without_internals():
    c = make_app().test_client()
    for url, code, title in (('/missing', 404, 'Page not found'), ('/forbidden', 403, 'Not allowed'),
                             ('/limited', 429, 'Too many requests'), ('/boom', 500, 'Something went wrong')):
        r = c.get(url)
        body = r.get_data(as_text=True)
        assert r.status_code == code and title in body
        assert 'Traceback' not in body and 'werkzeug' not in body.lower()
    assert c.post('/').status_code == 405


def test_csrf_failure_shows_friendly_message():
    app = make_app(WTF_CSRF_ENABLED=True)
    CSRFProtect(app)
    r = app.test_client().post('/submit', data={'a': '1'})
    assert r.status_code == 400
    assert 'form expired' in r.get_data(as_text=True)