from datetime import date
from decimal import Decimal
from flask import Blueprint, render_template, current_app
from flask_login import login_required, current_user
from google import genai
from ..extensions import db
from ..models.finance import Income, Expense, EXPENSE_CATEGORIES
from ..models.goals import FinancialGoal, GOAL_CATEGORIES
from ..services.assistant import ask, clean_question, format_user_context, format_app_facts
from ..services.finance_engine import summarize_budget
from ..services.goals import goal_snapshot
from ..services.investment_info import OPTIONS, AS_OF
from ..services.recommendation import ESSENTIAL_CATEGORIES
from ..services.security import RateLimiter
from .forms import AskForm

assistant_bp = Blueprint('assistant', __name__, url_prefix='/assistant')

# Free-tier quota save panna: ovvoru user-ku 8 questions / 5 nimisham, 60 questions / naal
short_limiter = RateLimiter(limit=8, window=5 * 60)
daily_limiter = RateLimiter(limit=60, window=24 * 60 * 60)

EXPENSE_LABELS = dict(EXPENSE_CATEGORIES)
GOAL_LABELS = dict(GOAL_CATEGORIES)


def get_client():
    """Gemini client (key .env-la irundhu). Tests-la idhai maathi fake client kudukkalaam."""
    key = current_app.config.get('GEMINI_API_KEY')
    return genai.Client(api_key=key) if key else None


def load_user_context():
    """Current user-oda numbers-ah GrowVest engines-la kanakku panni tharum. Peru / email / goal titles illa."""
    month = date.today().replace(day=1)
    # Ella query-yum current_user.id vechu filter (data isolation)
    incomes = db.session.scalars(db.select(Income).filter_by(user_id=current_user.id)).all()
    expenses = db.session.scalars(
        db.select(Expense).filter_by(user_id=current_user.id, month=month)).all()
    goals = db.session.scalars(
        db.select(FinancialGoal).filter_by(user_id=current_user.id).order_by(FinancialGoal.deadline)).all()
    summary = summarize_budget(incomes, expenses)
    by_cat = summary['by_category']
    essentials = sum((v for k, v in by_cat.items() if k in ESSENTIAL_CATEGORIES), Decimal('0'))
    s = current_user.settings
    months = s.emergency_target_months if s else 6
    base = essentials if essentials > 0 else summary['total_expenses']
    snaps = []
    for g in goals:
        snap = goal_snapshot(g.target_amount, g.starting_amount, g.transactions,
                             g.created_on, g.deadline, date.today())
        snaps.append({
            'category': GOAL_LABELS.get(g.category, g.category), 'target': snap['target'],
            'saved': snap['saved'], 'progress_pct': snap['progress_pct'], 'status': snap['label'],
            'months_left': snap['months_left'], 'monthly_needed': snap['monthly_needed'],
        })
    return {
        'income': summary['monthly_income'], 'expenses': summary['total_expenses'],
        'essentials': essentials, 'flexible': summary['total_expenses'] - essentials,
        'surplus': summary['remaining'], 'savings_rate': summary['savings_rate'],
        'emergency_target': base * months, 'target_months': months,
        'risk': s.risk_tolerance if s else 'medium', 'horizon_years': s.horizon_years if s else 5,
        'family_members': s.family_members if s else 1,
        'categories': {EXPENSE_LABELS.get(k, k): v for k, v in by_cat.items()},
        'goals': snaps,
    }


@assistant_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = AskForm()
    answer = None
    error = None
    configured = bool(current_app.config.get('GEMINI_API_KEY'))

    if form.validate_on_submit():
        key = str(current_user.id)
        if not configured:
            error = 'The AI assistant is not set up yet. Add GEMINI_API_KEY to the server settings.'
        elif not short_limiter.hit(key) or not daily_limiter.hit(key):
            error = 'You have asked a lot of questions. Please wait a few minutes before asking again.'
        else:
            question = clean_question(form.question.data)
            context = format_user_context(load_user_context()) if form.use_numbers.data else None
            ok, text = ask(get_client(), current_app.config['GEMINI_MODEL'], question, context,
                           format_app_facts(OPTIONS, AS_OF), logger=current_app.logger)
            if ok:
                answer = text
            else:
                error = text
    return render_template('assistant/index.html', form=form, answer=answer, error=error,
                           configured=configured, asked=form.question.data if answer else None)