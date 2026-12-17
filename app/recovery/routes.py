from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import current_user
from ..extensions import db
from ..models.user import User
from ..services.deploy import client_ip, reset_available
from ..services.mailer import send_reset_email
from ..services.security import RateLimiter, make_reset_token, read_reset_token
from .forms import ForgotForm, ResetForm

recovery_bp = Blueprint('recovery', __name__, url_prefix='/auth')

# Oru IP-la irundhu 15 nimishathula max 5 reset requests (one server process-ku)
forgot_limiter = RateLimiter(limit=5, window=15 * 60)

GENERIC_MESSAGE = 'If that email is registered, a password reset link has been sent. The link works for 30 minutes.'


def reset_link(token):
    path = url_for('recovery.reset', token=token)
    base = current_app.config.get('APP_BASE_URL')
    # APP_BASE_URL irundha adhai use pannu (Host header-ah nambaadhu), illa na normal full URL
    return base.rstrip('/') + path if base else url_for('recovery.reset', token=token, _external=True)


def user_from_token(token):
    parsed = read_reset_token(current_app.config['SECRET_KEY'], token)
    if parsed is None:
        return None
    user_id, fingerprint = parsed
    user = db.session.get(User, user_id)
    # Password already maarirundha fingerprint match aagaadhu, so link oru thadavai thaan velai seiyum
    if user is None or fingerprint != user.password_fingerprint():
        return None
    return user


@recovery_bp.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if not reset_available():
        # Email setup illaadha server (e.g. free demo host). Form kaattaama nermaiya solrom.
        return render_template('recovery/forgot.html', form=ForgotForm(), unavailable=True)
    form = ForgotForm()
    if form.validate_on_submit():
        if not forgot_limiter.hit(client_ip()):
            flash('Too many requests. Please wait a few minutes and try again.', 'warning')
            return render_template('recovery/forgot.html', form=form), 429
        user = db.session.scalar(db.select(User).filter_by(email=form.email.data.strip().lower()))
        if user is not None:
            token = make_reset_token(current_app.config['SECRET_KEY'], user.id, user.password_fingerprint())
            send_reset_email(user.email, reset_link(token))
        # Email irundhaalum illaadhaalum same message (account irukka nu therinjukka mudiyaadhu)
        flash(GENERIC_MESSAGE, 'info')
        return redirect(url_for('auth.login'))
    return render_template('recovery/forgot.html', form=form)


@recovery_bp.route('/reset/<token>', methods=['GET', 'POST'])
def reset(token):
    user = user_from_token(token)
    if user is None:
        flash('This reset link is invalid or has expired. Please request a new one.', 'danger')
        return redirect(url_for('recovery.forgot'))
    form = ResetForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Password updated. Please log in with your new password.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('recovery/reset.html', form=form)