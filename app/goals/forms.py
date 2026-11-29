from datetime import date
from decimal import Decimal
from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, SelectField, DateField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Optional, Length, NumberRange, ValidationError
from ..models.goals import GOAL_CATEGORIES

MAX_AMOUNT = Decimal('100000000')


class GoalForm(FlaskForm):
    title = StringField('Goal name', validators=[DataRequired(), Length(max=80)],
                        render_kw={'placeholder': 'e.g. New bike'})
    category = SelectField('Type of goal', choices=GOAL_CATEGORIES, default='other')
    target_amount = DecimalField('Target amount (INR)', places=2,
                                 validators=[InputRequired(), NumberRange(min=Decimal('1'), max=MAX_AMOUNT)])
    starting_amount = DecimalField('Already saved for this goal (INR)', places=2, default=Decimal('0'),
                                   validators=[Optional(), NumberRange(min=Decimal('0'), max=MAX_AMOUNT)])
    deadline = DateField('Deadline', validators=[DataRequired()])
    submit = SubmitField('Create Goal')

    def validate_deadline(self, field):
        if field.data <= date.today():
            raise ValidationError('Deadline must be a future date.')


class DepositForm(FlaskForm):
    deposit_amount = DecimalField('Amount to add (INR)', places=2,
                                  validators=[InputRequired(), NumberRange(min=Decimal('0.01'), max=MAX_AMOUNT)])
    deposit_note = StringField('Note (optional)', validators=[Optional(), Length(max=120)])
    deposit_submit = SubmitField('Add Money')


class WithdrawForm(FlaskForm):
    withdraw_amount = DecimalField('Amount to take out (INR)', places=2,
                                   validators=[InputRequired(), NumberRange(min=Decimal('0.01'), max=MAX_AMOUNT)])
    withdraw_note = StringField('Note (optional)', validators=[Optional(), Length(max=120)])
    withdraw_submit = SubmitField('Take Out')