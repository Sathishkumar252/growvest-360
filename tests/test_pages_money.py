from datetime import date, timedelta
from decimal import Decimal
from app.extensions import db
from app.models import Income, Expense, FinancialGoal, SavedPlan, CalculationHistory
from conftest import count

THIS_MONTH = date.today().replace(day=1)
MONTH = THIS_MONTH.strftime('%Y-%m')


def seed_budget(run_db, user_id, rent=8000, food=6000, salary=35000, month=THIS_MONTH):
    def _seed():
        db.session.add(Income(user_id=user_id, source='Salary', amount=Decimal(salary), frequency='monthly'))
        db.session.add(Expense(user_id=user_id, category='rent', amount=Decimal(rent), month=month))
        db.session.add(Expense(user_id=user_id, category='food', amount=Decimal(food), month=month))
        db.session.commit()
    run_db(_seed)


# ---------- salary analyzer + dashboard ----------

def test_salary_entries_flow_into_dashboard_numbers(login_as):
    c = login_as('alice')
    c.post('/salary/income/add', data={'source': 'Salary', 'income_amount': '30000', 'frequency': 'monthly', 'month': MONTH})
    c.post('/salary/income/add', data={'source': 'Bonus', 'income_amount': '60000', 'frequency': 'annual', 'month': MONTH})
    c.post('/salary/expense/add', data={'category': 'rent', 'expense_amount': '8000', 'month': MONTH})
    c.post('/salary/expense/add', data={'category': 'food', 'expense_amount': '6000', 'month': MONTH})

    salary = c.get('/salary/?month=' + MONTH).get_data(as_text=True)
    assert '₹35,000.00' in salary and '₹4,20,000.00' in salary and '₹21,000.00' in salary and '60.00%' in salary
    dash = c.get('/dashboard/?month=' + MONTH).get_data(as_text=True)
    assert '₹14,000.00' in dash and '₹21,000.00' in dash and 'Financial health: Strong' in dash
    assert '₹84,000.00' in dash                                   # emergency target: 6 x 14,000


def test_salary_validation_rejects_bad_amounts(login_as, run_db):
    c = login_as('alice')
    for amount in ('-5', '0', 'abc', '999999999999'):
        r = c.post('/salary/expense/add', data={'category': 'rent', 'expense_amount': amount, 'month': MONTH})
        assert r.status_code == 200 and 'is-invalid' in r.get_data(as_text=True), amount
    assert run_db(lambda: count(Expense)) == 0


def test_salary_data_is_private_and_cannot_be_deleted_by_others(login_as, run_db, make_user):
    alice_id = make_user('alice')
    seed_budget(run_db, alice_id)
    bob = login_as('bob')
    page = bob.get('/salary/?month=' + MONTH).get_data(as_text=True)
    assert 'No income added yet' in page and '₹14,000' not in page
    expense_id = run_db(lambda: db.session.scalar(db.select(Expense.id).where(Expense.user_id == alice_id)))
    assert bob.post('/salary/expense/%d/delete' % expense_id).status_code == 404
    assert run_db(lambda: count(Expense, alice_id)) == 2


def test_dashboard_empty_state_for_a_new_user(login_as):
    page = login_as('newbie').get('/dashboard/').get_data(as_text=True)
    assert 'No income added yet' in page and 'No goals yet' in page and 'No saved plan yet' in page


def test_changing_month_shows_that_months_expenses(login_as, run_db, make_user):
    uid = make_user('alice')
    seed_budget(run_db, uid)
    c = login_as('alice')
    other = (THIS_MONTH - timedelta(days=40)).strftime('%Y-%m')
    assert 'No expenses added for this month' in c.get('/salary/?month=' + other).get_data(as_text=True)


# ---------- calculators ----------

def test_sip_calculator_known_result_and_indian_format(login_as, run_db):
    c = login_as('alice')
    r = c.post('/calculators/sip', data={'monthly_amount': '5000', 'annual_return': '12', 'years': '10'})
    page = r.get_data(as_text=True)
    assert '₹11,61,695.38' in page and '₹6,00,000.00' in page
    assert run_db(lambda: count(CalculationHistory)) == 0          # plain calculate saves nothing


def test_calculator_validation(login_as):
    c = login_as('alice')
    for data in ({'monthly_amount': '-1', 'annual_return': '12', 'years': '10'},
                 {'monthly_amount': '5000', 'annual_return': '99', 'years': '10'},
                 {'monthly_amount': '5000', 'annual_return': '12', 'years': '0'}):
        r = c.post('/calculators/sip', data=data)
        assert 'is-invalid' in r.get_data(as_text=True), data


def test_fd_rd_compound_results(login_as):
    c = login_as('alice')
    fd = c.post('/calculators/fd', data={'principal': '100000', 'annual_rate': '7', 'months': '12', 'compounding': '4'})
    rd = c.post('/calculators/rd', data={'monthly_amount': '5000', 'annual_rate': '6.5', 'months': '12', 'compounding': '4'})
    ci = c.post('/calculators/compound', data={'principal': '100000', 'annual_rate': '10', 'years': '5', 'compounding': '1'})
    assert '₹1,07,185.90' in fd.get_data(as_text=True)
    assert '₹62,143.23' in rd.get_data(as_text=True)
    assert '₹1,61,051.00' in ci.get_data(as_text=True)


def test_compare_and_gold_pages(login_as):
    c = login_as('alice')
    compare = c.post('/calculators/compare', data={'monthly_amount': '5000', 'years': '10', 'sip_rate': '12',
                                                   'rd_rate': '6.5', 'gold_rate': '8', 'savings_rate': '3'}).get_data(as_text=True)
    for value in ('₹11,61,695.38', '₹8,44,939.76', '₹9,20,828.38', '₹7,00,177.82'):
        assert value in compare
    assert 'not guaranteed' in compare.lower()
    gold = c.post('/calculators/gold', data={'amount': '100000', 'annual_growth': '8', 'years': '10'}).get_data(as_text=True)
    assert '₹1,62,889.46' in gold and '₹2,15,892.50' in gold and '₹2,83,942.10' in gold
    fall = c.post('/calculators/gold', data={'amount': '100000', 'annual_growth': '-1', 'years': '10'}).get_data(as_text=True)
    assert '₹66,483.26' in fall and 'text-danger' in fall


def test_calculate_and_save_creates_history_and_is_private(login_as, run_db):
    c = login_as('alice')
    c.post('/calculators/sip', data={'monthly_amount': '5000', 'annual_return': '12', 'years': '10', 'save': '1'})
    c.post('/calculators/sip', data={'monthly_amount': '-1', 'annual_return': '12', 'years': '10', 'save': '1'})   # invalid, not saved
    assert run_db(lambda: count(CalculationHistory)) == 1
    history = c.get('/history/').get_data(as_text=True)
    assert 'SIP Calculator' in history and 'Estimated value: Rs 1,161,695.38' in history
    bob_history = login_as('bob').get('/history/').get_data(as_text=True)
    assert 'No saved calculations yet' in bob_history and 'SIP Calculator' not in bob_history


# ---------- plan ----------

def test_plan_follows_the_emergency_fund_rules(login_as, run_db, make_user):
    uid = make_user('alice')
    seed_budget(run_db, uid)                                    # income 35,000, expenses 14,000, surplus 21,000
    c = login_as('alice')
    tier_a = c.get('/plan/?month=%s&saved=0' % MONTH).get_data(as_text=True)
    assert '₹16,800.00' in tier_a and '₹4,200.00' in tier_a and 'How the investing part' not in tier_a
    tier_b = c.get('/plan/?month=%s&saved=50000' % MONTH).get_data(as_text=True)
    assert '₹8,400.00' in tier_b and '₹10,500.00' in tier_b and 'How the investing part' in tier_b
    tier_c = c.get('/plan/?month=%s&saved=84000' % MONTH).get_data(as_text=True)
    assert '₹17,850.00' in tier_c


def test_plan_handles_deficit_missing_data_and_bad_input(login_as, run_db, make_user):
    uid = make_user('alice')
    seed_budget(run_db, uid, rent=30000, food=10000)            # spends more than the income
    c = login_as('alice')
    assert 'nothing left to invest' in c.get('/plan/?month=%s&saved=0' % MONTH).get_data(as_text=True)
    assert 'Show my plan' in c.get('/plan/').get_data(as_text=True)
    assert 'Suggested split' not in c.get('/plan/?month=%s&saved=-5' % MONTH).get_data(as_text=True)
    assert 'No income found' in login_as('bob').get('/plan/?month=%s&saved=0' % MONTH).get_data(as_text=True)


def test_plan_adjust_box_checks_the_surplus(login_as, run_db, make_user):
    seed_budget(run_db, make_user('alice'))
    c = login_as('alice')
    over = c.get('/plan/?month=%s&saved=0&action=adjust&custom_emergency=10000&custom_invest=10000&custom_buffer=5000' % MONTH)
    assert 'more than your monthly surplus' in over.get_data(as_text=True)
    early = c.get('/plan/?month=%s&saved=0&action=adjust&custom_emergency=5000&custom_invest=5000&custom_buffer=5000' % MONTH)
    assert 'building the emergency fund first' in early.get_data(as_text=True)


def test_saving_a_plan_recomputes_on_the_server_and_is_private(login_as, run_db, make_user):
    alice_id = make_user('alice')
    seed_budget(run_db, alice_id)
    c = login_as('alice')
    r = c.post('/plan/save', data={'month': MONTH, 'saved': '0'})
    assert r.status_code == 302 and '/history/plan/' in r.headers['Location']
    plan_page = c.get(r.headers['Location']).get_data(as_text=True)
    assert '₹16,800.00' in plan_page and 'Investing waits' in plan_page
    assert 'no complete plan' in c.post('/plan/save', data={'month': '2001-01', 'saved': '0'}, follow_redirects=True).get_data(as_text=True)
    assert run_db(lambda: count(SavedPlan, alice_id)) == 1
    bob = login_as('bob')
    assert bob.get(r.headers['Location']).status_code == 404
    assert bob.post(r.headers['Location'] + '/delete').status_code == 404
    assert run_db(lambda: count(SavedPlan, alice_id)) == 1


# ---------- goals ----------

def future(days=365):
    return (date.today() + timedelta(days=days)).isoformat()


def test_goal_lifecycle(login_as, run_db, make_user):
    alice_id = make_user('alice')
    c = login_as('alice')
    r = c.post('/goals/new', data={'title': 'New bike', 'category': 'bike', 'target_amount': '100000',
                                   'starting_amount': '10000', 'deadline': future()})
    detail_url = r.headers['Location']
    page = c.get(detail_url).get_data(as_text=True)
    assert '10.0%' in page and 'On track' in page and '₹10,000.00' in page

    c.post(detail_url + '/add', data={'deposit_amount': '5000.50', 'deposit_note': 'Bonus'})
    page = c.get(detail_url).get_data(as_text=True)
    assert '₹15,000.50' in page and 'Bonus' in page and '+₹5,000.50' in page

    too_much = c.post(detail_url + '/withdraw', data={'withdraw_amount': '999999'})
    assert 'cannot take out more' in too_much.get_data(as_text=True)
    c.post(detail_url + '/withdraw', data={'withdraw_amount': '500.50'})
    assert '₹14,500.00' in c.get(detail_url).get_data(as_text=True)

    c.post(detail_url + '/add', data={'deposit_amount': '90000'})
    done = c.get(detail_url).get_data(as_text=True)
    assert 'Goal reached' in done and 'Completed' in done
    assert '1 goal, 1 completed' in c.get('/dashboard/').get_data(as_text=True)

    c.post(detail_url + '/delete')
    assert run_db(lambda: count(FinancialGoal, alice_id)) == 0


def test_goal_validation_and_privacy(login_as, run_db, make_user):
    alice_id = make_user('alice')
    c = login_as('alice')
    past = c.post('/goals/new', data={'title': 'Late', 'category': 'bike', 'target_amount': '100',
                                      'deadline': date.today().isoformat()})
    assert 'Deadline must be a future date' in past.get_data(as_text=True)
    bad = c.post('/goals/new', data={'title': '', 'category': 'bike', 'target_amount': '-1', 'deadline': 'abc'})
    assert 'is-invalid' in bad.get_data(as_text=True)
    c.post('/goals/new', data={'title': 'Private goal', 'category': 'house', 'target_amount': '500000', 'deadline': future()})
    gid = run_db(lambda: db.session.scalar(db.select(FinancialGoal.id).where(FinancialGoal.user_id == alice_id)))
    bob = login_as('bob')
    assert 'Private goal' not in bob.get('/goals/').get_data(as_text=True)
    assert bob.get('/goals/%d' % gid).status_code == 404
    assert bob.post('/goals/%d/add' % gid, data={'deposit_amount': '1'}).status_code == 404
    assert bob.post('/goals/%d/delete' % gid).status_code == 404
    assert run_db(lambda: count(FinancialGoal, alice_id)) == 1