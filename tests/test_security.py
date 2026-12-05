from flask import Flask
from app.models.user import User
from app.services.security import make_reset_token, read_reset_token, RateLimiter

KEY = 'test-secret-key'


def test_valid_token_round_trip():
    token = make_reset_token(KEY, 7, 'abc123')
    assert read_reset_token(KEY, token) == (7, 'abc123')


def test_expired_token_is_rejected():
    token = make_reset_token(KEY, 7, 'abc123')
    assert read_reset_token(KEY, token, max_age=-1) is None


def test_tampered_or_wrong_key_token_is_rejected():
    token = make_reset_token(KEY, 7, 'abc123')
    assert read_reset_token(KEY, token[:-2] + 'xx') is None
    assert read_reset_token('another-key', token) is None
    assert read_reset_token(KEY, 'not-a-token') is None
    assert read_reset_token(KEY, '') is None


def test_token_from_other_purpose_is_rejected():
    from itsdangerous import URLSafeTimedSerializer
    other = URLSafeTimedSerializer(KEY, salt='something-else').dumps({'uid': 7, 'fp': 'abc123'})
    assert read_reset_token(KEY, other) is None


def test_fingerprint_changes_when_password_changes():
    app = Flask('t')
    app.config['SECRET_KEY'] = KEY
    with app.app_context():
        u = User(username='a', email='a@x.com')
        u.set_password('first-password')
        before = u.password_fingerprint()
        assert before == u.password_fingerprint()
        assert u.get_id().endswith(before)
        u.set_password('second-password')
        assert u.password_fingerprint() != before


def test_rate_limiter_blocks_then_recovers():
    now = [0.0]
    rl = RateLimiter(limit=3, window=60, clock=lambda: now[0])
    assert [rl.hit('ip') for _ in range(4)] == [True, True, True, False]
    assert rl.hit('other-ip') is True                      # keys are independent
    now[0] = 61
    assert rl.hit('ip') is True                            # window passed
    rl.reset('ip')
    assert rl.hit('ip') is True


def test_blocked_checks_without_counting():
    now = [0.0]
    rl = RateLimiter(limit=2, window=60, clock=lambda: now[0])
    assert rl.blocked('k') is False
    for _ in range(5):                                      # checking again and again never counts
        assert rl.blocked('k') is False
    rl.hit('k')
    assert rl.blocked('k') is False
    rl.hit('k')
    assert rl.blocked('k') is True                          # limit reached
    now[0] = 61
    assert rl.blocked('k') is False                         # window passed
    rl.hit('k'); rl.hit('k')
    rl.reset('k')
    assert rl.blocked('k') is False