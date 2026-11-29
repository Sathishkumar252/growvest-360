from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models.history import SavedPlan, CalculationHistory

history_bp = Blueprint('history', __name__, url_prefix='/history')


def _own(model, item_id):
    # Current user-oda record mattum (vera user-oda ID guess panninaalum 404)
    row = db.session.scalar(db.select(model).filter_by(id=item_id, user_id=current_user.id))
    if row is None:
        abort(404)
    return row


@history_bp.route('/')
@login_required
def index():
    plans = db.session.scalars(
        db.select(SavedPlan).filter_by(user_id=current_user.id)
        .order_by(SavedPlan.id.desc()).limit(50)).all()
    calculations = db.session.scalars(
        db.select(CalculationHistory).filter_by(user_id=current_user.id)
        .order_by(CalculationHistory.id.desc()).limit(50)).all()
    return render_template('history/index.html', plans=plans, calculations=calculations)


@history_bp.route('/plan/<int:plan_id>')
@login_required
def plan_detail(plan_id):
    return render_template('history/plan.html', p=_own(SavedPlan, plan_id))


@history_bp.route('/plan/<int:plan_id>/delete', methods=['POST'])
@login_required
def delete_plan(plan_id):
    db.session.delete(_own(SavedPlan, plan_id))
    db.session.commit()
    flash('Saved plan deleted.', 'info')
    return redirect(url_for('history.index'))


@history_bp.route('/calculation/<int:item_id>/delete', methods=['POST'])
@login_required
def delete_calculation(item_id):
    db.session.delete(_own(CalculationHistory, item_id))
    db.session.commit()
    flash('Calculation deleted.', 'info')
    return redirect(url_for('history.index'))