"""Security headers and friendly error pages."""
from flask import render_template, request, session
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

# 'unsafe-inline' irukku: namma pages-la chinna inline scripts / styles irukku. Adhai thavira
# external scripts jsdelivr-la irundhu mattum, framing / base tag / form target ellam lock.
CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data:; "
    "font-src 'self' data: https://cdn.jsdelivr.net; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

MESSAGES = {
    400: ('Bad request', 'Something was wrong with that request. Please go back and try again.'),
    403: ('Not allowed', 'You do not have permission to open this page.'),
    404: ('Page not found', 'We could not find the page you were looking for.'),
    405: ('Not allowed', 'That action is not allowed on this page.'),
    429: ('Too many requests', 'You are going a bit fast. Please wait a few minutes and try again.'),
    500: ('Something went wrong', 'Sorry, something broke on our side. Your data is safe. Please try again in a moment.'),
}


def render_error(code, text=None):
    title, default_text = MESSAGES.get(code, ('Something went wrong', MESSAGES[500][1]))
    return render_template('errors/error.html', code=code, title=title, text=text or default_text), code


def init_security(app):
    @app.after_request
    def add_security_headers(response):
        h = response.headers
        h.setdefault('Content-Security-Policy', CSP)
        h.setdefault('X-Content-Type-Options', 'nosniff')
        h.setdefault('X-Frame-Options', 'DENY')
        h.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        h.setdefault('Permissions-Policy', 'geolocation=(), camera=(), microphone=(), payment=()')
        if app.config.get('SESSION_COOKIE_SECURE'):
            h.setdefault('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
        # Login pannina user-oda pages cache aagaadhu (logout aprm back button-la paakka mudiyaadhu)
        if request.endpoint != 'static' and session.get('_user_id'):
            h['Cache-Control'] = 'no-store'
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_error(400, 'Your form expired or was opened in another tab. Please go back, refresh the page and try again.')

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code == 500:
            try:
                from .extensions import db
                db.session.rollback()
            except Exception:
                pass
            app.logger.error('Server error: %s', error)
        return render_error(error.code or 500)