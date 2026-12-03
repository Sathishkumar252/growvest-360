"""Saved assistant conversation: last 50 per user, user can clear it any time."""
from ..extensions import db
from ..models.assistant import AssistantMessage

MAX_MESSAGES = 50
PROMPT_EXCHANGES = 3


def save_exchange(user_id, question, answer, used_numbers):
    row = AssistantMessage(user_id=user_id, question=question[:500], answer=answer, used_numbers=bool(used_numbers))
    db.session.add(row)
    db.session.flush()
    ids = db.session.scalars(
        db.select(AssistantMessage.id).where(AssistantMessage.user_id == user_id)
        .order_by(AssistantMessage.id.desc())).all()
    for old_id in ids[MAX_MESSAGES:]:
        db.session.delete(db.session.get(AssistantMessage, old_id))
    db.session.commit()
    return row


def recent_pairs(user_id, limit=PROMPT_EXCHANGES):
    """Last few (question, answer) pairs, oldest first, for follow-up questions."""
    rows = db.session.scalars(
        db.select(AssistantMessage).where(AssistantMessage.user_id == user_id)
        .order_by(AssistantMessage.id.desc()).limit(limit)).all()
    return [(r.question, r.answer) for r in reversed(rows)]


def list_messages(user_id):
    return db.session.scalars(
        db.select(AssistantMessage).where(AssistantMessage.user_id == user_id)
        .order_by(AssistantMessage.id.desc())).all()


def clear_history(user_id):
    count = db.session.query(AssistantMessage).filter_by(user_id=user_id).delete()
    db.session.commit()
    return count