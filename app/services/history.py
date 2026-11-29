"""Helpers for saving plans and calculations. Results are always recomputed on the server."""
from datetime import date, datetime
from decimal import Decimal
from ..extensions import db
from ..models.history import SavedPlan, CalculationHistory

MAX_CALCULATIONS = 200
MAX_PLANS = 100


def rs(x):
    return 'Rs {:,.2f}'.format(Decimal(x))


def jsonable(value):
    """Decimal / date values-ah JSON-ku safe-ah maathum."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def describe_inputs(form):
    """Form-la irundhu [[label, value], ...] (CSRF / buttons illaama)."""
    rows = []
    for field in form:
        if field.type in ('CSRFTokenField', 'SubmitField'):
            continue
        value = field.data
        if field.type == 'SelectField':
            value = dict(field.choices).get(value, value)
        rows.append([field.label.text, str(value)])
    return rows


def lines_for_result(result):
    return [
        'Invested: ' + rs(result['invested']),
        'Estimated returns: ' + rs(result['returns']),
        'Estimated value: ' + rs(result['future_value']),
    ]


def lines_for_gold(scenarios):
    return ['{} ({}% a year): {}'.format(s['scenario'], s['rate'], rs(s['future_value'])) for s in scenarios]


def lines_for_compare(items):
    return ['{} ({}%): {} (invested {})'.format(i['name'], i['rate'], rs(i['future_value']), rs(i['invested']))
            for i in items]


def _prune(model, user_id, keep):
    ids = db.session.scalars(
        db.select(model.id).where(model.user_id == user_id).order_by(model.id.desc())).all()
    for old_id in ids[keep:]:
        db.session.delete(db.session.get(model, old_id))


def record_calculation(user_id, calc_type, title, inputs, lines):
    row = CalculationHistory(user_id=user_id, calc_type=calc_type, title=title,
                             inputs=jsonable(inputs), result={'lines': lines})
    db.session.add(row)
    db.session.flush()
    _prune(CalculationHistory, user_id, MAX_CALCULATIONS)
    db.session.commit()
    return row


def plan_details(plan):
    return jsonable({
        'allocations': plan['allocations'],
        'invest_split': [{k: p[k] for k in ('label', 'weight', 'amount', 'why')} for p in plan['invest_split']],
        'warnings': plan['warnings'],
    })


def record_plan(user_id, month, plan):
    allocations = {a['key']: a['amount'] for a in plan['allocations']}
    row = SavedPlan(
        user_id=user_id, month=month, saved_emergency=plan['saved'], income=plan['income'],
        expenses=plan['expenses'], surplus=plan['surplus'],
        emergency_amount=allocations['emergency'], invest_amount=allocations['invest'],
        buffer_amount=allocations['buffer'], risk=plan['risk'], horizon_years=plan['horizon_years'],
        target_months=plan['target_months'], tier=plan['emergency']['tier'], details=plan_details(plan),
    )
    db.session.add(row)
    db.session.flush()
    _prune(SavedPlan, user_id, MAX_PLANS)
    db.session.commit()
    return row