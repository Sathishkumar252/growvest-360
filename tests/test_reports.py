from datetime import date
from decimal import Decimal
from types import SimpleNamespace as T
from app.services.reports import monthly_report, safe_cell, to_csv


def inc(amount, freq='monthly'):
    return T(amount=Decimal(str(amount)), frequency=freq)


def exp(month, cat, amount):
    return T(month=month, category=cat, amount=Decimal(str(amount)))


INCOMES = [inc(30000), inc(60000, 'annual')]          # 35,000 a month
EXPENSES = [
    exp(date(2026, 10, 1), 'rent', 8000), exp(date(2026, 10, 1), 'food', 12000),     # 20,000
    exp(date(2026, 11, 1), 'rent', 8000), exp(date(2026, 11, 1), 'food', 6000),      # 14,000
    exp(date(2025, 12, 1), 'rent', 99999),                                            # other year
]


def test_monthly_rows_and_totals():
    r = monthly_report(INCOMES, EXPENSES, 2026)
    assert r['monthly_income'] == Decimal('35000.00')
    assert r['months_with_data'] == 2 and len(r['rows']) == 12
    assert r['total_expenses'] == Decimal('34000.00')          # other-year expense ignored
    assert r['total_income'] == Decimal('70000.00')
    assert r['total_saved'] == Decimal('36000.00')
    assert r['avg_expenses'] == Decimal('17000.00')
    assert r['avg_savings_rate'] == Decimal('51.43')            # 36000 / 70000
    octo = r['rows'][9]
    assert octo['expenses'] == Decimal('20000.00') and octo['remaining'] == Decimal('15000.00')
    assert octo['savings_rate'] == Decimal('42.86')
    assert r['rows'][0]['has_data'] is False and r['rows'][0]['savings_rate'] is None


def test_categories_sorted_and_shares_sum_close_to_100():
    r = monthly_report(INCOMES, EXPENSES, 2026)
    cats = r['categories']
    assert [c['key'] for c in cats] == ['food', 'rent']          # 18,000 then 16,000
    assert cats[0]['amount'] == Decimal('18000.00')
    assert abs(sum(c['share'] for c in cats) - Decimal('100')) <= Decimal('0.01')


def test_best_and_worst_month():
    r = monthly_report(INCOMES, EXPENSES, 2026)
    assert r['best_month']['month'] == date(2026, 11, 1)
    assert r['worst_month']['month'] == date(2026, 10, 1)


def test_empty_year_and_zero_income():
    r = monthly_report(INCOMES, EXPENSES, 2024)
    assert r['months_with_data'] == 0 and r['avg_expenses'] is None and r['best_month'] is None
    z = monthly_report([], EXPENSES, 2026)
    assert z['monthly_income'] == Decimal('0.00')
    assert z['avg_savings_rate'] is None and z['rows'][10]['savings_rate'] is None


def test_safe_cell_blocks_spreadsheet_formulas():
    assert safe_cell('=HYPERLINK("http://evil")') == "'=HYPERLINK(\"http://evil\")"
    assert safe_cell('+91 phone') == "'+91 phone"
    assert safe_cell('-cmd') == "'-cmd" and safe_cell('@SUM(A1)') == "'@SUM(A1)"
    assert safe_cell('Rent') == 'Rent' and safe_cell(None) == ''


def test_to_csv_has_bom_header_and_quotes_commas():
    text = to_csv(['Month', 'Note'], [['2026-11', 'rent, water']])
    assert text.startswith('\ufeffMonth,Note\r\n')
    assert '"rent, water"' in text