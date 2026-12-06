import os
from decimal import Decimal
from flask import Flask, render_template_string
from app.services.formatting import indian

TEMPLATES = os.path.join(os.path.dirname(__file__), '..', 'app', 'templates')


def test_indian_grouping():
    assert indian(Decimal('420000')) == '4,20,000.00'
    assert indian(Decimal('1161695.38')) == '11,61,695.38'
    assert indian(Decimal('999')) == '999.00'
    assert indian(Decimal('1000')) == '1,000.00'
    assert indian(Decimal('100000')) == '1,00,000.00'
    assert indian(Decimal('10000000')) == '1,00,00,000.00'
    assert indian(Decimal('123456789.5')) == '12,34,56,789.50'


def test_indian_handles_negatives_rounding_and_other_types():
    assert indian(Decimal('-1234.5')) == '-1,234.50'
    assert indian(Decimal('-0.004')) == '0.00'                # negative zero kaattaadhu
    assert indian(Decimal('0.005')) == '0.01'                 # half up
    assert indian(1500) == '1,500.00'
    assert indian(2500.1) == '2,500.10'
    assert indian('75000') == '75,000.00'
    assert indian(Decimal('1234567'), decimals=0) == '12,34,567'
    assert indian(None) == '-' and indian('') == '-'
    assert indian('not a number') == 'not a number'


def test_inr_macro_uses_indian_format():
    app = Flask(__name__, template_folder=TEMPLATES)
    app.add_template_filter(indian, 'indian')
    with app.test_request_context():
        out = render_template_string("{% from '_macros.html' import inr %}{{ inr(x) }}", x=Decimal('420000'))
    assert out.strip() == '₹4,20,000.00'