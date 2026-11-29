from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace as T
from app.services.history import jsonable, describe_inputs, lines_for_result, lines_for_gold, lines_for_compare


def test_jsonable_converts_nested_decimals_and_dates():
    data = {'a': Decimal('1.50'), 'b': [Decimal('2'), date(2026, 11, 28)], 'c': (datetime(2026, 1, 2, 3, 4), 'x')}
    out = jsonable(data)
    assert out == {'a': '1.50', 'b': ['2', '2026-11-28'], 'c': ['2026-01-02T03:04:00', 'x']}


def test_describe_inputs_skips_buttons_and_csrf_and_maps_choices():
    fields = [
        T(type='CSRFTokenField', label=T(text='csrf'), data='tok'),
        T(type='DecimalField', label=T(text='Monthly (INR)'), data=Decimal('5000')),
        T(type='SelectField', label=T(text='Compounding'), data=4, choices=[(1, 'Yearly'), (4, 'Quarterly')]),
        T(type='SubmitField', label=T(text='Calculate'), data=True),
    ]
    assert describe_inputs(fields) == [['Monthly (INR)', '5000'], ['Compounding', 'Quarterly']]


def test_summary_lines_are_readable():
    r = {'invested': Decimal('600000.00'), 'returns': Decimal('561695.38'), 'future_value': Decimal('1161695.38')}
    assert lines_for_result(r) == ['Invested: Rs 600,000.00', 'Estimated returns: Rs 561,695.38',
                                   'Estimated value: Rs 1,161,695.38']
    g = [{'scenario': 'Base', 'rate': Decimal('8'), 'future_value': Decimal('215892.50')}]
    assert lines_for_gold(g) == ['Base (8% a year): Rs 215,892.50']
    c = [{'name': 'RD', 'rate': Decimal('6.5'), 'future_value': Decimal('844939.76'), 'invested': Decimal('600000')}]
    assert lines_for_compare(c) == ['RD (6.5%): Rs 844,939.76 (invested Rs 600,000.00)']