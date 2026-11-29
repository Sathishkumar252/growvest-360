"""Goal tracker maths (deterministic, exact Decimal). Interest / returns are NOT assumed here."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_UP

D = Decimal
CENT = D('0.01')
ZERO = D('0')


def money(x):
    return D(x).quantize(CENT, rounding=ROUND_HALF_UP)


def money_up(x):
    """Round UP to the next paisa, so the monthly amount never falls short."""
    return D(x).quantize(CENT, rounding=ROUND_UP)


def compute_saved(starting, transactions):
    saved = D(starting or 0)
    for t in transactions:
        if t.type == 'deposit':
            saved += D(t.amount)
        elif t.type == 'withdraw':
            saved -= D(t.amount)
    return money(saved)


def months_between(today, deadline):
    """Whole months from today to the deadline (never negative)."""
    months = (deadline.year - today.year) * 12 + (deadline.month - today.month)
    if deadline.day < today.day:
        months -= 1
    return max(0, months)


STATUS = {
    'completed': ('Completed', 'success'),
    'on_track': ('On track', 'info'),
    'behind': ('Behind', 'warning'),
    'overdue': ('Overdue', 'danger'),
}


def goal_snapshot(target, starting, transactions, created_on, deadline, today):
    target = money(target)
    saved = compute_saved(starting, transactions)
    remaining = money(max(ZERO, target - saved))
    progress_pct = D('100') if saved >= target else (saved / target * 100).quantize(D('0.1'), rounding=ROUND_HALF_UP)
    if progress_pct < 0:
        progress_pct = D('0.0')
    days_left = (deadline - today).days
    months_left = months_between(today, deadline)
    monthly_needed = ZERO

    if saved >= target:
        status = 'completed'
    elif deadline < today:
        status = 'overdue'
    else:
        monthly_needed = money_up(remaining / max(1, months_left))
        total_days = (deadline - created_on).days
        elapsed = (today - created_on).days
        expected = D(1) if total_days <= 0 else min(D(1), D(max(0, elapsed)) / D(total_days))
        status = 'on_track' if saved / target >= expected else 'behind'

    label, badge = STATUS[status]
    return {
        'target': target, 'saved': saved, 'remaining': remaining,
        'progress_pct': progress_pct, 'days_left': days_left, 'months_left': months_left,
        'monthly_needed': monthly_needed, 'status': status, 'label': label, 'badge': badge,
    }