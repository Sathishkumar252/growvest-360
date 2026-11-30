import hashlib
import hmac
from datetime import datetime, timezone
from flask import current_app
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def password_fingerprint(self):
        """Password-oda short fingerprint. Password maarinaa idhu maarum, so pazhaiya
        reset links-um pazhaiya login sessions-um thaanaave invalid aagidum."""
        key = current_app.config['SECRET_KEY'].encode()
        return hmac.new(key, self.password_hash.encode(), hashlib.sha256).hexdigest()[:20]

    def get_id(self):
        return '{}:{}'.format(self.id, self.password_fingerprint())


@login_manager.user_loader
def load_user(session_id):
    try:
        user_id, fingerprint = session_id.split(':', 1)
        user = db.session.get(User, int(user_id))
    except (ValueError, AttributeError):
        return None
    if user is None or not hmac.compare_digest(fingerprint, user.password_fingerprint()):
        return None
    return user