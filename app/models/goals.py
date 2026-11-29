from datetime import date, datetime, timezone
from ..extensions import db

GOAL_CATEGORIES = [
    ('bike', 'Buy a bike'),
    ('car', 'Buy a car'),
    ('education', 'Higher education'),
    ('emergency', 'Emergency fund'),
    ('house', 'House savings'),
    ('vacation', 'Vacation'),
    ('other', 'Other'),
]


class FinancialGoal(db.Model):
    __tablename__ = 'financial_goals'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(20), nullable=False, default='other')
    target_amount = db.Column(db.Numeric(12, 2), nullable=False)
    starting_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    deadline = db.Column(db.Date, nullable=False)
    created_on = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    transactions = db.relationship(
        'Transaction', backref='goal', cascade='all, delete-orphan',
        order_by='Transaction.id')


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    goal_id = db.Column(db.Integer, db.ForeignKey('financial_goals.id'), nullable=True, index=True)
    investment_id = db.Column(db.Integer, nullable=True)  # later: investments table
    type = db.Column(db.String(10), nullable=False)       # 'deposit' or 'withdraw'
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    note = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))