from datetime import datetime, timezone
from ..extensions import db


class AssistantMessage(db.Model):
    """One saved question and answer (no budget numbers are stored here)."""
    __tablename__ = 'assistant_messages'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    question = db.Column(db.String(500), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    used_numbers = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))