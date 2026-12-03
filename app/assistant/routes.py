from datetime import date
from decimal import Decimal
from flask import Blueprint, render_template, current_app, redirect, url_for, flash, request
from flask_login import login_required, current_user
from google import genai
from ..extensions import db
from ..models.finance import Income, Expense, EXPENSE_CATEGORIES
from ..models.goals import FinancialGoal, GOAL_CATEGORIES
from ..services.assistant import ask, clean_question, format_user_context, format_app_facts
from ..services.chat_history import save_exchange, recent_pairs, list_messages, clear_history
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

# Page-la irundhu 'Explain' links-ku (whitelist, URL-la arbitrary text accept pannaadhu)
TOPICS = {
    'plan': ('Explain my monthly budget plan in simple words and tell me what to focus on first.', True),
    'goals': ('Look at my goals and tell me which one needs attention first and why.', True),
    'budget': ('Is my spending healthy this month? Explain in simple words.', True),
    'emergency': ('How big should my emergency fund be, and why?', True),
    'sip-vs-rd': ('Explain the difference between a SIP and an RD for a 5-year goal.', False),
}

# (button label, question, uses my numbers?)
SUGGESTIONS = [
    ('What is an emergency fund?', 'What is an emergency fund and why do I need one?', False),
    ('How does a SIP work?', 'How does a SIP work? Explain with a simple example.', False),
    ('FD vs RD', 'What is the difference between an FD and an RD?', False),
    ('Is gold safe?', 'How risky is gold as an investment? Explain in simple words.', False),
    ('Is my budget healthy?', TOPICS['budget'][0], True),
    ('Check my goals', TOPICS['goals'][0], True),
    ('Explain my plan', TOPICS['plan'][0], True),
    ('Start with a small salary', 'How can I start saving and investing with a small salary?', False),
]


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
    error = None
    configured = bool(current_app.config.get('GEMINI_API_KEY'))

    if request.method == 'GET' and request.args.get('topic') in TOPICS:
        form.question.data, form.use_numbers.data = TOPICS[request.args['topic']]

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
                           format_app_facts(OPTIONS, AS_OF), logger=current_app.logger,
                           history=recent_pairs(current_user.id))
            if ok:
                save_exchange(current_user.id, question, text, bool(context))
                return redirect(url_for('assistant.index'))   # refresh-la thirumba submit aagaadhu
            error = text   # error-na question form-la appadiye irukkum

    return render_template('assistant/index.html', form=form, error=error, configured=configured,
                           messages=list_messages(current_user.id), suggestions=SUGGESTIONS)


@assistant_bp.route('/history/clear', methods=['POST'])
@login_required
def clear():
    clear_history(current_user.id)
    flash('Your assistant chat history has been cleared.', 'info')
    return redirect(url_for('assistant.index'))