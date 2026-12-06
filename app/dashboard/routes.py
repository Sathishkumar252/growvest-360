from datetime import date
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from ..extensions import db
from ..models.goals import FinancialGoal
from ..models.history import SavedPlan
from ..salary.routes import month_arg
from ..services.dashboard_data import build_dashboard
from ..services.goals import goal_snapshot

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


def goals_summary(user_id):
    """Active goals-oda short summary (dashboard-ku). Current user-oda data mattum."""
    goals = db.session.scalars(
        db.select(FinancialGoal).filter_by(user_id=user_id).order_by(FinancialGoal.deadline)).all()
    items = [(g, goal_snapshot(g.target_amount, g.starting_amount, g.transactions,
                               g.created_on, g.deadline, date.today())) for g in goals]
    active = [(g, s) for g, s in items if s['status'] != 'completed']
    return {
        'total': len(items),
        'completed': len(items) - len(active),
        'top': active[:3],
    }


@dashboard_bp.route('/')
@login_required
def index():
    month = month_arg()
    data = build_dashboard(current_user.id, month, current_user.settings)
    last_plan = db.session.scalar(
        db.select(SavedPlan).filter_by(user_id=current_user.id).order_by(SavedPlan.id.desc()).limit(1))
    return render_template(
        'dashboard/index.html',
        d=data,
        month_value=month.strftime('%Y-%m'),
        month_label=month.strftime('%B %Y'),
        goals=goals_summary(current_user.id),
        last_plan=last_plan,
    )