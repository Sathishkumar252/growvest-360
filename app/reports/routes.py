from datetime import date
from flask import Blueprint, render_template, request, Response
from flask_login import login_required, current_user
from ..extensions import db
from ..models.finance import Income, Expense, EXPENSE_CATEGORIES
from ..models.goals import FinancialGoal, GOAL_CATEGORIES
from ..services.goals import goal_snapshot
from ..services.reports import monthly_report, safe_cell, to_csv

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')
EXPENSE_LABELS = dict(EXPENSE_CATEGORIES)
GOAL_LABELS = dict(GOAL_CATEGORIES)


def year_arg():
    try:
        year = int(request.args.get('year', ''))
    except ValueError:
        return date.today().year
    return year if 2000 <= year <= 2100 else date.today().year


def csv_response(filename, header, rows):
    return Response(
        to_csv(header, rows),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=' + filename},
    )


@reports_bp.route('/')
@login_required
def index():
    year = year_arg()
    # Ella query-yum current_user.id vechu filter (data isolation)
    incomes = db.session.scalars(
        db.select(Income).filter_by(user_id=current_user.id)).all()
    expenses = db.session.scalars(
        db.select(Expense).where(
            Expense.user_id == current_user.id,
            Expense.month >= date(year, 1, 1),
            Expense.month <= date(year, 12, 1))).all()
    report = monthly_report(incomes, expenses, year)

    chart = {
        'labels': [r['month'].strftime('%b') for r in report['rows']],
        'expenses': [float(r['expenses']) if r['has_data'] else None for r in report['rows']],
        'income': [float(r['income']) for r in report['rows']],
        'cat_labels': [EXPENSE_LABELS.get(c['key'], c['key']) for c in report['categories']],
        'cat_values': [float(c['amount']) for c in report['categories']],
    }
    return render_template('reports/index.html', r=report, chart=chart, labels=EXPENSE_LABELS,
                           has_income=bool(incomes))


@reports_bp.route('/export/expenses.csv')
@login_required
def export_expenses():
    rows = db.session.scalars(
        db.select(Expense).filter_by(user_id=current_user.id)
        .order_by(Expense.month, Expense.id)).all()
    return csv_response(
        'growvest-expenses.csv', ['Month', 'Category', 'Amount (INR)', 'Note'],
        [[e.month.strftime('%Y-%m'), EXPENSE_LABELS.get(e.category, e.category),
          str(e.amount), safe_cell(e.note)] for e in rows])


@reports_bp.route('/export/income.csv')
@login_required
def export_income():
    rows = db.session.scalars(
        db.select(Income).filter_by(user_id=current_user.id).order_by(Income.id)).all()
    return csv_response(
        'growvest-income.csv', ['Source', 'Amount (INR)', 'Frequency'],
        [[safe_cell(i.source), str(i.amount), i.frequency] for i in rows])


@reports_bp.route('/export/goals.csv')
@login_required
def export_goals():
    goals = db.session.scalars(
        db.select(FinancialGoal).filter_by(user_id=current_user.id)
        .order_by(FinancialGoal.deadline)).all()
    out = []
    for g in goals:
        s = goal_snapshot(g.target_amount, g.starting_amount, g.transactions,
                          g.created_on, g.deadline, date.today())
        out.append([safe_cell(g.title), GOAL_LABELS.get(g.category, g.category), str(s['target']),
                    str(s['saved']), str(s['progress_pct']), g.deadline.isoformat(), s['label']])
    return csv_response(
        'growvest-goals.csv',
        ['Goal', 'Type', 'Target (INR)', 'Saved (INR)', 'Progress (%)', 'Deadline', 'Status'], out)