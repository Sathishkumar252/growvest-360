"""Tiny SMTP mailer (standard library only, free). Without MAIL_SERVER nothing is sent."""
import smtplib
import ssl
from email.message import EmailMessage
from flask import current_app


def send_email(to, subject, body):
    cfg = current_app.config
    if not cfg.get('MAIL_SERVER'):
        return False
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = cfg.get('MAIL_FROM') or cfg.get('MAIL_USERNAME')
    msg['To'] = to
    msg.set_content(body)
    try:
        with smtplib.SMTP(cfg['MAIL_SERVER'], cfg.get('MAIL_PORT', 587), timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if cfg.get('MAIL_USERNAME'):
                smtp.login(cfg['MAIL_USERNAME'], cfg.get('MAIL_PASSWORD') or '')
            smtp.send_message(msg)
        return True
    except Exception:
        current_app.logger.exception('Could not send email')
        return False


def send_reset_email(to, link):
    body = (
        'Hello,\n\n'
        'We received a request to reset your GrowVest 360 password. Use the link below within 30 minutes:\n\n'
        '{}\n\n'
        'If you did not ask for this, you can ignore this email. Your password will stay the same.\n'
    ).format(link)
    sent = send_email(to, 'Reset your GrowVest 360 password', body)
    if not sent and not current_app.config.get('MAIL_SERVER') and (current_app.debug or current_app.testing):
        # Local development only: email setup illa, so link-ah terminal-la kaattum
        print('\n[DEV ONLY] Password reset link for {}:\n{}\n'.format(to, link))
    return sent