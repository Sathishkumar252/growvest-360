import csv
import io
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import pytest
from google.genai import errors
from app.extensions import db
from app.models import (User, Income, Expense, FinancialGoal, Transaction, SavedPlan,
                        CalculationHistory, AssistantMessage, UserSettings)
from conftest import PASSWORD, count

THIS_MONTH = date.today().replace(day=1)
MONTH = THIS_MONTH.strftime('%Y-%m')


# ---------- profile ----------

def test_profile_saves_validates_and_is_private(login_as, run_db, make_user):
    alice_id = make_user('alice', with_profile=False)
    c = login_as('alice')
    assert 'is-invalid' in c.post('/profile/', data={'age': '15', 'family_members': '1', 'risk_tolerance': 'low',
                                                    'horizon_years': '5', 'emergency_target_months': '6'}).get_data(as_text=True)
    r = c.post('/profile/', data={'full_name': 'Alice Tester', 'age': '30', 'family_members': '3',
                                  'risk_tolerance': 'high', 'horizon_years': '10', 'emergency_target_months': '9'})
    assert r.status_code == 302
    assert 'Alice Tester' in c.get('/profile/').get_data(as_text=True)
    assert 'Welcome, Alice Tester' in c.get('/dashboard/').get_data(as_text=True)
    bob = login_as('bob')
    assert 'Alice Tester' not in bob.get('/profile/').get_data(as_text=True)
    settings = run_db(lambda: db.session.scalar(db.select(UserSettings).filter_by(user_id=alice_id)))
    assert settings is not None


# ---------- reports and CSV ----------

def seed_two_months(run_db, user_id):
    def _seed():
        db.session.add(Income(user_id=user_id, source='=cmd|calc', amount=Decimal('30000'), frequency='monthly'))
        db.session.add(Income(user_id=user_id, source='Bonus', amount=Decimal('60000'), frequency='annual'))
        year = date.today().year
        for month, rent, food, note in ((10, 8000, 12000, '=HYPERLINK("http://evil.example")'), (11, 8000, 6000, 'lunch, tea')):
            db.session.add(Expense(user_id=user_id, category='rent', amount=Decimal(rent), month=date(year, month, 1)))
            db.session.add(Expense(user_id=user_id, category='food', amount=Decimal(food), month=date(year, month, 1), note=note))
        db.session.commit()
    run_db(_seed)


def test_annual_report_numbers(login_as, run_db, make_user):
    seed_two_months(run_db, make_user('alice'))
    page = login_as('alice').get('/reports/?year=%d' % date.today().year).get_data(as_text=True)
    assert '₹34,000.00' in page and '₹17,000.00' in page and '₹36,000.00' in page and '51.43%' in page
    assert 'No data' in page and 'Most left over' in page


def test_report_handles_odd_years_and_is_private(login_as, run_db, make_user):
    seed_two_months(run_db, make_user('alice'))
    c = login_as('alice')
    for bad in ('abc', '1', '99999', ''):
        assert 'Report %d' % date.today().year in c.get('/reports/?year=' + bad).get_data(as_text=True)
    assert 'No expenses recorded for 2024' in c.get('/reports/?year=2024').get_data(as_text=True)
    assert '₹34,000.00' not in login_as('bob').get('/reports/?year=%d' % date.today().year).get_data(as_text=True)


def read_csv(response):
    assert response.mimetype == 'text/csv' and 'attachment' in response.headers['Content-Disposition']
    text = response.get_data(as_text=True)
    assert text.startswith('\ufeff')
    return list(csv.reader(io.StringIO(text.lstrip('\ufeff'))))


def test_csv_exports_block_formula_injection_and_stay_private(login_as, run_db, make_user):
    seed_two_months(run_db, make_user('alice'))
    c = login_as('alice')
    expenses = read_csv(c.get('/reports/export/expenses.csv'))
    assert expenses[0] == ['Month', 'Category', 'Amount (INR)', 'Note']
    notes = [row[3] for row in expenses[1:]]
    assert "'=HYPERLINK(\"http://evil.example\")" in notes and 'lunch, tea' in notes
    income = read_csv(c.get('/reports/export/income.csv'))
    assert income[1][0] == "'=cmd|calc"
    assert len(read_csv(login_as('bob').get('/reports/export/expenses.csv'))) == 1        # only the header


# ---------- hub ----------

def test_investment_hub_pages(login_as):
    c = login_as('alice')
    assert 'Investment Hub' in c.get('/hub/').get_data(as_text=True)
    for slug in ('mutual-funds', 'gold', 'fixed-deposit', 'recurring-deposit', 'government-schemes', 'savings-account'):
        page = c.get('/hub/' + slug)
        text = page.get_data(as_text=True)
        assert page.status_code == 200 and 'Tax considerations' in text and 'as of' in text, slug
    assert 'not guaranteed' in c.get('/hub/mutual-funds').get_data(as_text=True).lower()
    assert c.get('/hub/not-a-real-option').status_code == 404


# ---------- assistant ----------

class FakeModels:
    def __init__(self):
        self.calls, self.reply, self.exc = [], 'A SIP invests a fixed amount every month.', None

    def generate_content(self, model, contents, config):
        self.calls.append(contents)
        if self.exc:
            raise self.exc
        return SimpleNamespace(text=self.reply)


def question_box(html):
    """Text that is pre-filled inside the question textarea."""
    import re
    return re.search(r'<textarea[^>]*id="question"[^>]*>(.*?)</textarea>', html, re.S).group(1).strip()


@pytest.fixture()
def fake_gemini(monkeypatch):
    fake = FakeModels()
    monkeypatch.setattr('app.assistant.routes.get_client', lambda: SimpleNamespace(models=fake))
    return fake


def test_assistant_answers_are_saved_and_follow_ups_get_context(login_as, fake_gemini):
    c = login_as('alice')
    r = c.post('/assistant/', data={'question': 'What is a SIP?'})
    assert r.status_code == 302
    page = c.get('/assistant/').get_data(as_text=True)
    assert 'What is a SIP?' in page and 'A SIP invests a fixed amount every month.' in page
    fake_gemini.reply = 'Because it spreads your purchases over time.'
    c.post('/assistant/', data={'question': 'Why is that good?'})
    assert '<previous_chat>' in fake_gemini.calls[-1] and 'A SIP invests a fixed amount' in fake_gemini.calls[-1]


def test_assistant_privacy_numbers_only_when_ticked_and_no_identity(login_as, run_db, make_user, fake_gemini):
    alice_id = make_user('alice')
    seed_budget = lambda: (db.session.add(Income(user_id=alice_id, source='Salary of Alice', amount=Decimal('35000'), frequency='monthly')),
                           db.session.add(Expense(user_id=alice_id, category='rent', amount=Decimal('14000'), month=THIS_MONTH)),
                           db.session.add(FinancialGoal(user_id=alice_id, title='Priya wedding fund', category='other',
                                                        target_amount=Decimal('100000'), starting_amount=Decimal('0'),
                                                        deadline=date(2030, 1, 1))),
                           db.session.commit())
    run_db(seed_budget)
    c = login_as('alice')
    c.post('/assistant/', data={'question': 'What is an emergency fund?'})
    assert 'did not share their numbers' in fake_gemini.calls[-1] and 'Rs 35,000' not in fake_gemini.calls[-1]
    c.post('/assistant/', data={'question': 'Is my budget healthy?', 'use_numbers': 'y'})
    prompt = fake_gemini.calls[-1]
    assert 'Monthly surplus: Rs 21,000.00' in prompt
    for private in ('alice@example.com', 'alice', 'Priya', 'Salary of Alice'):
        assert private not in prompt, private
    stored = ' '.join(m.question + m.answer for m in run_db(lambda: db.session.scalars(db.select(AssistantMessage)).all()))
    assert 'Rs 21,000' not in stored                                           # numbers are never stored


def test_assistant_errors_validation_limits_and_escaping(login_as, run_db, fake_gemini):
    c = login_as('alice')
    fake_gemini.exc = errors.ClientError(429, {'error': {'code': 429, 'message': 'quota', 'status': 'RESOURCE_EXHAUSTED'}})
    page = c.post('/assistant/', data={'question': 'This one fails'}).get_data(as_text=True)
    assert 'free usage limit reached' in page and 'This one fails' in page          # question stays in the box
    assert run_db(lambda: count(AssistantMessage)) == 0                              # failed answers are not saved
    fake_gemini.exc = None
    before = len(fake_gemini.calls)
    for bad in ('', 'ab', 'x' * 501):
        c.post('/assistant/', data={'question': bad})
    assert len(fake_gemini.calls) == before                                          # invalid input never reaches the AI
    fake_gemini.reply = '<script>alert(1)</script> hello'
    c.post('/assistant/', data={'question': 'Please answer with a script'})
    page = c.get('/assistant/').get_data(as_text=True)
    assert '<script>alert(1)</script>' not in page and '&lt;script&gt;alert(1)&lt;/script&gt;' in page


def test_assistant_rate_limit_topics_and_clearing(login_as, run_db, make_user, fake_gemini):
    alice_id = make_user('alice')
    c = login_as('alice')
    blocked = 0
    for i in range(10):
        page = c.post('/assistant/', data={'question': 'Question number %d' % i}).get_data(as_text=True)
        blocked += 'asked a lot of questions' in page
    assert blocked == 2 and len(fake_gemini.calls) == 8
    topic = c.get('/assistant/?topic=goals').get_data(as_text=True)
    assert 'Look at my goals' in question_box(topic) and len(fake_gemini.calls) == 8   # prefill only, nothing is sent
    assert question_box(c.get('/assistant/?topic=<script>').get_data(as_text=True)) == ''
    bob = login_as('bob')
    assert 'No questions yet' in bob.get('/assistant/').get_data(as_text=True)
    bob.post('/assistant/history/clear')
    assert run_db(lambda: count(AssistantMessage, alice_id)) == 8                    # bob cannot clear alice's chat
    c.post('/assistant/history/clear')
    assert run_db(lambda: count(AssistantMessage, alice_id)) == 0


# ---------- account ----------

def test_change_password_logs_out_other_devices(app, login_as):
    laptop, phone = login_as('alice'), login_as('alice')
    wrong = laptop.post('/account/password', data={'current_password': 'nope-nope-1', 'new_password': 'brand-new-pass-1',
                                                   'confirm_password': 'brand-new-pass-1'})
    assert 'Current password is not correct' in wrong.get_data(as_text=True)
    same = laptop.post('/account/password', data={'current_password': PASSWORD, 'new_password': PASSWORD, 'confirm_password': PASSWORD})
    assert 'must be different' in same.get_data(as_text=True)
    ok = laptop.post('/account/password', data={'current_password': PASSWORD, 'new_password': 'brand-new-pass-1',
                                                'confirm_password': 'brand-new-pass-1'})
    assert ok.status_code == 302
    assert laptop.get('/dashboard/').status_code == 200                              # this device stays logged in
    assert phone.get('/dashboard/').status_code == 302                               # the other device is logged out
    fresh = app.test_client()
    assert 'Invalid' in fresh.post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD}).get_data(as_text=True)
    assert fresh.post('/auth/login', data={'email': 'alice@example.com', 'password': 'brand-new-pass-1'}).status_code == 302


def test_change_password_attempts_are_limited(login_as):
    c = login_as('alice')
    for i in range(5):
        c.post('/account/password', data={'current_password': 'wrong-%d-pass' % i, 'new_password': 'another-new-pw-1',
                                          'confirm_password': 'another-new-pw-1'})
    r = c.post('/account/password', data={'current_password': PASSWORD, 'new_password': 'another-new-pw-1',
                                          'confirm_password': 'another-new-pw-1'})
    assert r.status_code == 429


def test_delete_account_removes_everything_and_nothing_else(app, login_as, run_db, make_user):
    alice_id, bob_id = make_user('alice'), make_user('bob')

    def seed():
        for uid in (alice_id, bob_id):
            goal = FinancialGoal(user_id=uid, title='g', category='bike', target_amount=Decimal('100'),
                                 starting_amount=Decimal('0'), deadline=date(2030, 1, 1))
            db.session.add_all([Income(user_id=uid, source='s', amount=Decimal('10'), frequency='monthly'),
                                Expense(user_id=uid, category='rent', amount=Decimal('5'), month=THIS_MONTH),
                                AssistantMessage(user_id=uid, question='q', answer='a', used_numbers=False),
                                CalculationHistory(user_id=uid, calc_type='sip', title='t', inputs=[], result={}), goal])
            db.session.flush()
            db.session.add(Transaction(user_id=uid, goal_id=goal.id, type='deposit', amount=Decimal('1')))
        db.session.commit()
    run_db(seed)
    c = login_as('alice')
    assert 'Please tick this box' in c.post('/account/delete', data={'delete_password': PASSWORD}).get_data(as_text=True)
    assert 'Password is not correct' in c.post('/account/delete', data={'delete_password': 'nope-nope-1', 'understand': 'y'}).get_data(as_text=True)
    assert run_db(lambda: count(Income, alice_id)) == 1                              # nothing deleted yet
    r = c.post('/account/delete', data={'delete_password': PASSWORD, 'understand': 'y'})
    assert r.status_code == 302
    for model in (Income, Expense, FinancialGoal, Transaction, AssistantMessage, CalculationHistory, UserSettings):
        assert run_db(lambda m=model: count(m, alice_id)) == 0, model.__name__
        if model is not UserSettings:
            assert run_db(lambda m=model: count(m, bob_id)) == 1, model.__name__
    assert run_db(lambda: db.session.get(User, alice_id)) is None
    assert c.get('/dashboard/').status_code == 302
    assert 'Invalid' in app.test_client().post('/auth/login', data={'email': 'alice@example.com', 'password': PASSWORD}).get_data(as_text=True)


# ---------- whole-site smoke test ----------

def test_every_page_in_the_navbar_opens_for_a_member(login_as):
    import re
    c = login_as('alice')
    nav = c.get('/dashboard/').get_data(as_text=True).split('<nav')[1].split('</nav>')[0]
    links = sorted(set(re.findall(r'href="(/[^"#]*)"', nav)))
    assert len(links) >= 10
    for link in links:
        assert c.get(link).status_code == 200, link
    for extra in ('/calculators/sip', '/calculators/fd', '/calculators/rd', '/calculators/compound',
                  '/calculators/gold', '/calculators/compare', '/goals/new'):
        assert c.get(extra).status_code == 200, extra