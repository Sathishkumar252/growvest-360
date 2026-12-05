"""Account deletion: user_id column irukkura ella tables-layum data delete (future tables-um cover aagum)."""
from ..extensions import db
from ..models.user import User


def delete_user_data(user_id):
    """Deletes every row that belongs to the user, then the user. Returns {table: rows deleted}."""
    removed = {}
    try:
        # Dependencies-ku thalai keezha: transactions munnaadi, financial_goals aprm
        for table in reversed(db.metadata.sorted_tables):
            if 'user_id' in table.c:
                result = db.session.execute(table.delete().where(table.c.user_id == user_id))
                if result.rowcount:
                    removed[table.name] = result.rowcount
        db.session.execute(User.__table__.delete().where(User.__table__.c.id == user_id))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return removed