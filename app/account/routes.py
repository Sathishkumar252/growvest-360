from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user, login_user, logout_user
from ..extensions import db
from ..services.account import delete_user_data
from ..services.deploy import is_demo_user
from ..services.security import RateLimiter
from .forms import ChangePasswordForm, DeleteAccountForm

account_bp = Blueprint('account', __name__, url_prefix='/account')

# Thappaana current-password attempts (thirudan session-oda brute force thadukka)
password_failures = RateLimiter(limit=5, window=15 * 60)

DEMO_MESSAGE = ('This is the shared demo account, so this action is switched off. '
                'Create your own account to try it.')


def render_page(password_form=None, delete_form=None, status=200):
    return render_template(
        'account/index.html',
        password_form=password_form or ChangePasswordForm(),
        delete_form=delete_form or DeleteAccountForm(),
    ), status


@account_bp.route('/')
@login_required
def index():
    return render_page()


@account_bp.route('/password', methods=['POST'])
@login_required
def change_password():
    if is_demo_user(current_user):
        flash(DEMO_MESSAGE, 'warning')
        return redirect(url_for('account.index'))
    form = ChangePasswordForm()
    key = 'user:{}'.format(current_user.id)
    if form.validate_on_submit():
        if password_failures.blocked(key):
            flash('Too many wrong attempts. Please wait a few minutes and try again.', 'warning')
            return render_page(password_form=form, status=429)
        user = current_user._get_current_object()
        if not user.check_password(form.current_password.data):
            password_failures.hit(key)
            form.current_password.errors.append('Current password is not correct.')
            return render_page(password_form=form)
        password_failures.reset(key)
        user.set_password(form.new_password.data)
        db.session.commit()
        # Password maarina aprm ellaa pazhaiya sessions-um invalid. Idha device-ah mattum thirumba login panni vekkurom.
        login_user(user)
        flash('Password changed. Other devices have been logged out.', 'success')
        return redirect(url_for('account.index'))
    return render_page(password_form=form)


@account_bp.route('/delete', methods=['POST'])
@login_required
def delete_account():
    if is_demo_user(current_user):
        flash(DEMO_MESSAGE, 'warning')
        return redirect(url_for('account.index'))
    form = DeleteAccountForm()
    key = 'user:{}'.format(current_user.id)
    if form.validate_on_submit():
        if password_failures.blocked(key):
            flash('Too many wrong attempts. Please wait a few minutes and try again.', 'warning')
            return render_page(delete_form=form, status=429)
        user = current_user._get_current_object()
        if not user.check_password(form.delete_password.data):
            password_failures.hit(key)
            form.delete_password.errors.append('Password is not correct.')
            return render_page(delete_form=form)
        user_id = user.id
        logout_user()
        delete_user_data(user_id)
        flash('Your account and all your data have been deleted.', 'info')
        return redirect(url_for('main.index'))
    return render_page(delete_form=form)