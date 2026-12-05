"""Password reset tokens (signed, time-limited) and a tiny in-memory rate limiter."""
import time
from collections import defaultdict, deque
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

RESET_SALT = 'password-reset'
RESET_MAX_AGE = 30 * 60  # 30 minutes


def make_reset_token(secret_key, user_id, fingerprint):
    return URLSafeTimedSerializer(secret_key, salt=RESET_SALT).dumps({'uid': user_id, 'fp': fingerprint})


def read_reset_token(secret_key, token, max_age=RESET_MAX_AGE):
    """Returns (user_id, fingerprint) for a valid token, otherwise None."""
    try:
        data = URLSafeTimedSerializer(secret_key, salt=RESET_SALT).loads(token, max_age=max_age)
    except (SignatureExpired, BadSignature):
        return None
    if not isinstance(data, dict) or not isinstance(data.get('uid'), int) or not isinstance(data.get('fp'), str):
        return None
    return data['uid'], data['fp']


class RateLimiter:
    """Allow at most `limit` hits per `window` seconds for each key (one server process only)."""

    def __init__(self, limit, window, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._hits = defaultdict(deque)

    def hit(self, key):
        """True if allowed (and counted), False if the key is over the limit."""
        now = self.clock()
        q = self._hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(self._hits) > 10000:  # memory safety
            self._hits = defaultdict(deque, {k: v for k, v in self._hits.items() if v})
            q = self._hits[key]
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True

    def blocked(self, key):
        """True if the key is already over the limit. Does not count a new hit."""
        now = self.clock()
        q = self._hits.get(key)
        if not q:
            return False
        while q and now - q[0] > self.window:
            q.popleft()
        return len(q) >= self.limit

    def reset(self, key):
        self._hits.pop(key, None)