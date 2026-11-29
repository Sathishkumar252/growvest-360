from datetime import date
from decimal import Decimal
from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models.goals import FinancialGoal, Transaction, GOAL_CATEGORIES
from ..services.goals import goal_snapshot, money
from .forms import GoalForm, DepositForm, WithdrawForm

goals_bp = Blueprint('goals', __name__, url_prefix='/goals')
CATEGORY_LABELS = dict(GOAL_CATEGORIES)


def get_goal_or_404(goal_id):
    # Current user-oda goal mattum (vera user-oda ID guess panninaalum 404)
    goal = db.session.scalar(
        db.select(FinancialGoal).filter_by(id=goal_id, user_id=current_user.id))
    if goal is None:
        abort(404)
    return goal


def snapshot(goal):
    return goal_snapshot(goal.target_amount, goal.starting_amount, goal.transactions,
                         goal.created_on, goal.deadline, date.today())


def render_detail(goal, deposit_form=None, withdraw_form=None):
    history = sorted(goal.transactions, key=lambda t: (t.date, t.id), reverse=True)
    return render_template(
        'goals/detail.html', goal=goal, snap=snapshot(goal), history=history,
        category=CATEGORY_LABELS.get(goal.category, goal.category),
        deposit_form=deposit_form or DepositForm(),
        withdraw_form=withdraw_form or WithdrawForm(),
    )


@goals_bp.route('/')
@login_required
def index():
    goals = db.session.scalars(
        db.select(FinancialGoal).filter_by(user_id=current_user.id)
        .order_by(FinancialGoal.deadline)).all()
    items = [(g, snapshot(g)) for g in goals]
    total_target = money(sum((s['target'] for _, s in items), Decimal('0')))
    total_saved = money(sum((s['saved'] for _, s in items), Decimal('0')))
    return render_template(
        'goals/index.html', items=items, labels=CATEGORY_LABELS,
        total_target=total_target, total_saved=total_saved,
        completed=sum(1 for _, s in items if s['status'] == 'completed'),
    )


@goals_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    form = GoalForm()
    if form.validate_on_submit():
        goal = FinancialGoal(
            user_id=current_user.id,
            title=form.title.data.strip(),
            category=form.category.data,
            target_amount=form.target_amount.data,
            starting_amount=form.starting_amount.data or Decimal('0'),
            deadline=form.deadline.data,
        )
        db.session.add(goal)
        db.session.commit()
        flash('Goal created.', 'success')
        return redirect(url_for('goals.detail', goal_id=goal.id))
    return render_template('goals/new.html', form=form)


@goals_bp.route('/<int:goal_id>')
@login_required
def detail(goal_id):
    return render_detail(get_goal_or_404(goal_id))


@goals_bp.route('/<int:goal_id>/add', methods=['POST'])
@login_required
def add_money(goal_id):
    goal = get_goal_or_404(goal_id)
    form = DepositForm()
    if form.validate_on_submit():
        db.session.add(Transaction(
            user_id=current_user.id, goal_id=goal.id, type='deposit',
            amount=form.deposit_amount.data,
            note=(form.deposit_note.data or '').strip() or None,
        ))
        db.session.commit()
        flash('Money added to your goal.', 'success')
        return redirect(url_for('goals.detail', goal_id=goal.id))
    return render_detail(goal, deposit_form=form)


@goals_bp.route('/<int:goal_id>/withdraw', methods=['POST'])
@login_required
def withdraw_money(goal_id):
    goal = get_goal_or_404(goal_id)
    form = WithdrawForm()
    if form.validate_on_submit():
        if form.withdraw_amount.data > snapshot(goal)['saved']:
            form.withdraw_amount.errors.append('You cannot take out more than the amount saved for this goal.')
            return render_detail(goal, withdraw_form=form)
        db.session.add(Transaction(
            user_id=current_user.id, goal_id=goal.id, type='withdraw',
            amount=form.withdraw_amount.data,
            note=(form.withdraw_note.data or '').strip() or None,
        ))
        db.session.commit()
        flash('Money taken out of your goal.', 'info')
        return redirect(url_for('goals.detail', goal_id=goal.id))
    return render_detail(goal, withdraw_form=form)


@goals_bp.route('/<int:goal_id>/delete', methods=['POST'])
@login_required
def delete(goal_id):
    goal = get_goal_or_404(goal_id)
    db.session.delete(goal)
    db.session.commit()
    flash('Goal deleted.', 'info')
    return redirect(url_for('goals.index'))