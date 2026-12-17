from types import SimpleNamespace
from flask import Flask
from app.services.deploy import client_ip, reset_available, is_demo_user


def make_app(**config):
    app = Flask(__name__)
    app.config.update(config)
    return app


def ip_for(app, headers=None, remote='10.0.0.9'):
    with app.test_request_context('/', headers=headers or {}, environ_base={'REMOTE_ADDR': remote}):
        return client_ip()


def test_client_ip_ignores_the_header_unless_a_proxy_is_trusted():
    app = make_app()
    assert ip_for(app, {'X-Real-IP': '1.2.3.4'}) == '10.0.0.9'      # anyone could fake this header


def test_client_ip_uses_x_real_ip_behind_a_trusted_proxy():
    app = make_app(TRUST_REAL_IP_HEADER=True)
    assert ip_for(app, {'X-Real-IP': ' 203.0.113.7 '}) == '203.0.113.7'
    assert ip_for(app) == '10.0.0.9'                                  # header missing, socket IP is used
    assert len(ip_for(app, {'X-Real-IP': 'x' * 500})) == 64           # never store a huge value


def test_reset_available_only_when_email_can_really_be_sent_or_in_dev():
    assert reset_available(make_app()) is False                                       # production without SMTP
    assert reset_available(make_app(MAIL_SERVER='smtp.example.com')) is True
    assert reset_available(make_app(DEBUG=True)) is True                              # local dev prints the link
    assert reset_available(make_app(TESTING=True)) is True


def test_is_demo_user_matches_the_configured_email_only():
    user = SimpleNamespace(email='Demo@Example.com')
    other = SimpleNamespace(email='alice@example.com')
    with make_app(DEMO_EMAIL='demo@example.com').app_context():
        assert is_demo_user(user) is True and is_demo_user(other) is False
    with make_app(DEMO_EMAIL=None).app_context():
        assert is_demo_user(user) is False
    with make_app().app_context():
        assert is_demo_user(user) is False