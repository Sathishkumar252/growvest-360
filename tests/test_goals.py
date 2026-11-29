from datetime import date
from decimal import Decimal
from types import SimpleNamespace as T
from app.services.goals import compute_saved, months_between, goal_snapshot

TODAY = date(2026, 11, 28)


def tx(kind, amount):
    return T(type=kind, amount=Decimal(str(amount)))


def test_compute_saved_with_deposits_and_withdrawals():
    assert compute_saved(1000, [tx('deposit', 500), tx('withdraw', 200.5)]) == Decimal('1299.50')
    assert compute_saved(None, []) == Decimal('0.00')


def test_months_between_counts_whole_months():
    assert months_between(TODAY, date(2027, 11, 28)) == 12
    assert months_between(TODAY, date(2027, 11, 27)) == 11
    assert months_between(TODAY, date(2026, 12, 5)) == 0
    assert months_between(TODAY, date(2026, 1, 1)) == 0       # past dates never go negative


def test_monthly_needed_rounds_up():
    s = goal_snapshot(100000, 0, [], TODAY, date(2027, 11, 28), TODAY)
    assert s['monthly_needed'] == Decimal('8333.34')           # 100000 / 12 rounded up
    assert s['status'] == 'on_track'


def test_completed_when_saved_reaches_target():
    s = goal_snapshot(50000, 20000, [tx('deposit', 30000)], TODAY, date(2027, 1, 1), TODAY)
    assert s['status'] == 'completed' and s['progress_pct'] == Decimal('100')
    assert s['remaining'] == Decimal('0.00') and s['monthly_needed'] == Decimal('0.00')


def test_overdue_when_deadline_passed():
    s = goal_snapshot(50000, 1000, [], date(2026, 1, 1), date(2026, 6, 1), TODAY)
    assert s['status'] == 'overdue' and s['days_left'] < 0


def test_behind_when_slower_than_straight_line_pace():
    # created 6 months ago, deadline in 6 months, only 10% saved
    s = goal_snapshot(100000, 0, [tx('deposit', 10000)], date(2026, 5, 28), date(2027, 5, 28), TODAY)
    assert s['status'] == 'behind'
    ok = goal_snapshot(100000, 0, [tx('deposit', 60000)], date(2026, 5, 28), date(2027, 5, 28), TODAY)
    assert ok['status'] == 'on_track'


def test_deadline_this_month_needs_whole_remaining_amount():
    s = goal_snapshot(10000, 0, [], TODAY, date(2026, 12, 5), TODAY)
    assert s['monthly_needed'] == Decimal('10000.00')


def test_progress_percent_is_one_decimal():
    s = goal_snapshot(30000, 10000, [], TODAY, date(2027, 11, 28), TODAY)
    assert s['progress_pct'] == Decimal('33.3')