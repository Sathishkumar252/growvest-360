from datetime import date, datetime, timezone
from ..extensions import db


class SavedPlan(db.Model):
    """Saved budget recommendation (spec table: recommendations)."""
    __tablename__ = 'recommendations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    month = db.Column(db.Date, nullable=False)
    saved_emergency = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    income = db.Column(db.Numeric(12, 2), nullable=False)
    expenses = db.Column(db.Numeric(12, 2), nullable=False)
    surplus = db.Column(db.Numeric(12, 2), nullable=False)
    emergency_amount = db.Column(db.Numeric(12, 2), nullable=False)
    invest_amount = db.Column(db.Numeric(12, 2), nullable=False)
    buffer_amount = db.Column(db.Numeric(12, 2), nullable=False)
    risk = db.Column(db.String(10), nullable=False)
    horizon_years = db.Column(db.Integer, nullable=False)
    target_months = db.Column(db.Integer, nullable=False)
    tier = db.Column(db.String(1), nullable=False)
    details = db.Column(db.JSON, nullable=False, default=dict)  # allocations, split, warnings
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class CalculationHistory(db.Model):
    __tablename__ = 'calculation_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    calc_type = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(80), nullable=False)
    inputs = db.Column(db.JSON, nullable=False, default=list)   # [[label, value], ...]
    result = db.Column(db.JSON, nullable=False, default=dict)   # {'lines': [...]}
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))