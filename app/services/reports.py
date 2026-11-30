"""Monthly / annual report maths and safe CSV helpers (deterministic, exact Decimal).

Income is stored as recurring entries (not per month), so every month in the report uses
your current monthly income. Months without recorded expenses are shown as 'no data'.
"""
import csv
import io
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .finance_engine import to_annual

D = Decimal
CENT = D('0.01')
ZERO = D('0')


def money(x):
    return D(x).quantize(CENT, rounding=ROUND_HALF_UP)


def monthly_report(incomes, expenses, year):
    monthly_income = money(sum((to_annual(i.amount, i.frequency) for i in incomes), ZERO) / 12)

    by_month = {m: [] for m in range(1, 13)}
    for e in expenses:
        if e.month.year == year:
            by_month[e.month.month].append(e)

    rows = []
    for m in range(1, 13):
        items = by_month[m]
        has_data = len(items) > 0
        total = money(sum((D(e.amount) for e in items), ZERO))
        cats = {}
        for e in items:
            cats[e.category] = cats.get(e.category, ZERO) + D(e.amount)
        remaining = money(monthly_income - total) if has_data else None
        rate = money(remaining / monthly_income * 100) if has_data and monthly_income > 0 else None
        rows.append({
            'month': date(year, m, 1), 'has_data': has_data, 'income': monthly_income,
            'expenses': total, 'remaining': remaining, 'savings_rate': rate,
            'by_category': {k: money(v) for k, v in cats.items()},
        })

    data_rows = [r for r in rows if r['has_data']]
    n = len(data_rows)
    total_expenses = money(sum((r['expenses'] for r in data_rows), ZERO))
    total_income = money(monthly_income * n)
    total_saved = money(total_income - total_expenses)

    cat_totals = {}
    for r in data_rows:
        for k, v in r['by_category'].items():
            cat_totals[k] = cat_totals.get(k, ZERO) + v
    categories = []
    for k, v in sorted(cat_totals.items(), key=lambda kv: kv[1], reverse=True):
        share = money(v / total_expenses * 100) if total_expenses > 0 else ZERO
        categories.append({'key': k, 'amount': money(v), 'share': share})

    return {
        'year': year,
        'monthly_income': monthly_income,
        'rows': rows,
        'months_with_data': n,
        'total_expenses': total_expenses,
        'total_income': total_income,
        'total_saved': total_saved,
        'avg_expenses': money(total_expenses / n) if n else None,
        'avg_savings_rate': money(total_saved / total_income * 100) if total_income > 0 else None,
        'categories': categories,
        'best_month': max(data_rows, key=lambda r: r['remaining']) if n else None,
        'worst_month': min(data_rows, key=lambda r: r['remaining']) if n else None,
    }


_DANGEROUS_START = ('=', '+', '-', '@', '\t', '\r')


def safe_cell(value):
    """Spreadsheet formula injection-ku protection: =, +, -, @ la start aanaa munnaadi ' serkum."""
    if value is None:
        return ''
    text = str(value)
    return "'" + text if text.startswith(_DANGEROUS_START) else text


def to_csv(header, rows):
    """CSV text (UTF-8 BOM-oda, Excel-la correct-ah open aagum). Text cells safe_cell-la pogum."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\r\n')
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    return '\ufeff' + buf.getvalue()