from datetime import date
from decimal import Decimal
import pytest
from flask import Flask
from app.extensions import db
from app.models import (User, UserSettings, Income, Expense, FinancialGoal, Transaction,
                        SavedPlan, CalculationHistory, AssistantMessage)
from app.services.account import delete_user_data


@pytest.fixture()
def app():
    app = Flask(__name__)
    app.config.update(SECRET_KEY='x' * 40, SQLALCHEMY_DATABASE_URI='sqlite://')
    db.init_app(app)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()


def add_everything(user_id):
    goal = FinancialGoal(user_id=user_id, title='g', category='bike', target_amount=Decimal('100'),
                         starting_amount=Decimal('0'), deadline=date(2030, 1, 1))
    db.session.add_all([
        UserSettings(user_id=user_id, family_members=1),
        Income(user_id=user_id, source='s', amount=Decimal('10'), frequency='monthly'),
        Expense(user_id=user_id, category='rent', amount=Decimal('5'), month=date(2026, 11, 1)),
        goal,
        SavedPlan(user_id=user_id, month=date(2026, 11, 1), saved_emergency=0, income=1, expenses=1, surplus=0,
                  emergency_amount=0, invest_amount=0, buffer_amount=0, risk='low', horizon_years=1,
                  target_months=3, tier='A', details={}),
        CalculationHistory(user_id=user_id, calc_type='sip', title='t', inputs=[], result={}),
        AssistantMessage(user_id=user_id, question='q', answer='a', used_numbers=False),
    ])
    db.session.flush()
    db.session.add(Transaction(user_id=user_id, goal_id=goal.id, type='deposit', amount=Decimal('1')))


def count(model, user_id=None):
    q = db.select(db.func.count()).select_from(model)
    if user_id is not None and hasattr(model, 'user_id'):
        q = q.where(model.user_id == user_id)
    return db.session.scalar(q)


def test_delete_user_data_removes_everything_of_one_user_only(app):
    for n in (1, 2):
        u = User(username='u%d' % n, email='u%d@x.com' % n)
        u.set_password('password-%d' % n)
        db.session.add(u)
    db.session.commit()
    add_everything(1)
    add_everything(2)
    db.session.commit()

    removed = delete_user_data(1)

    models = (UserSettings, Income, Expense, FinancialGoal, Transaction, SavedPlan, CalculationHistory, AssistantMessage)
    for m in models:
        assert count(m, 1) == 0, m.__name__
        assert count(m, 2) == 1, m.__name__            # user 2 data safe
    assert db.session.get(User, 1) is None
    assert db.session.get(User, 2) is not None
    assert removed['transactions'] == 1 and removed['financial_goals'] == 1


def test_delete_covers_every_table_that_has_a_user_id(app):
    """Future-la pudhu table (user_id-oda) vandhaalum idhu fail aagum, adhai delete list-la sethukka ninaivu paduthum."""
    covered = {UserSettings, Income, Expense, FinancialGoal, Transaction, SavedPlan, CalculationHistory, AssistantMessage}
    tables_with_user_id = {t.name for t in db.metadata.sorted_tables if 'user_id' in t.c}
    assert tables_with_user_id == {m.__table__.name for m in covered}