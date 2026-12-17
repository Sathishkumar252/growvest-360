"""Small deployment helpers: real client IP behind a proxy, and whether reset emails can work."""
from flask import request, current_app


def client_ip():
    """IP used for rate limiting. Proxy-ku pinnaadi irundhaa (TRUST_REAL_IP_HEADER=1) X-Real-IP, illa na socket IP."""
    if current_app.config.get('TRUST_REAL_IP_HEADER'):
        forwarded = (request.headers.get('X-Real-IP') or '').strip()
        if forwarded:
            return forwarded[:64]
    return request.remote_addr or 'unknown'


def reset_available(app=None):
    """Password reset email velai seiyum-aa? SMTP set pannirundha, illa local debug / test-la mattum."""
    app = app or current_app
    return bool(app.config.get('MAIL_SERVER')) or app.debug or app.testing


def is_demo_user(user):
    demo = current_app.config.get('DEMO_EMAIL')
    return bool(demo) and user.email.lower() == demo