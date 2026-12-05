from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db
from ..models.user import User
from ..services.security import RateLimiter
from .forms import RegisterForm, LoginForm

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# Thappaana login attempts mattum count aagum (one server process-ku)
login_failures = RateLimiter(limit=5, window=15 * 60)    # oru IP + oru email
ip_failures = RateLimiter(limit=20, window=15 * 60)      # oru IP (neraya emails try pannaalum)
register_limiter = RateLimiter(limit=5, window=60 * 60)  # oru IP-la irundhu 1 mani neram-la 5 registrations

# User illa naalum password check-ku same neram aagum, adhanaala email irukka nu timing-la therinjukka mudiyaadhu
DUMMY_HASH = generate_password_hash('not-a-real-password')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    form = RegisterForm()
    if form.validate_on_submit():
        if not register_limiter.hit(request.remote_addr or 'unknown'):
            flash('Too many sign-ups from this network. Please try again later.', 'warning')
            return render_template('auth/register.html', form=form), 429
        user = User(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', form=form)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    form = LoginForm()
    if form.validate_on_submit():
        ip = request.remote_addr or 'unknown'
        email = form.email.data.strip().lower()
        pair_key, ip_key = 'pair:{}:{}'.format(ip, email), 'ip:{}'.format(ip)

        if login_failures.blocked(pair_key) or ip_failures.blocked(ip_key):
            flash('Too many failed login attempts. Please wait a few minutes and try again.', 'warning')
            return render_template('auth/login.html', form=form), 429

        user = db.session.scalar(db.select(User).filter_by(email=email))
        if user is None:
            check_password_hash(DUMMY_HASH, form.password.data)
            valid = False
        else:
            valid = user.check_password(form.password.data)

        if not valid:
            login_failures.hit(pair_key)
            ip_failures.hit(ip_key)
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html', form=form)

        login_failures.reset(pair_key)
        session.permanent = True   # 2 hours inactive-ah irundhaa session expire (config-la)
        login_user(user, remember=form.remember.data)
        user.last_login = datetime.now(timezone.utc)
        db.session.commit()
        next_page = request.args.get('next')
        # Open redirect protection: own site paths mattum allow
        if not next_page or not next_page.startswith('/') or next_page.startswith('//') or next_page.startswith('/\\'):
            next_page = url_for('dashboard.index')
        return redirect(next_page)
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))