from flask_wtf import FlaskForm
from wtforms import TextAreaField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length
from ..services.assistant import MAX_QUESTION_CHARS, MIN_QUESTION_CHARS


class AskForm(FlaskForm):
    question = TextAreaField(
        'Your question',
        validators=[DataRequired(), Length(min=MIN_QUESTION_CHARS, max=MAX_QUESTION_CHARS)],
        render_kw={'rows': 3, 'maxlength': MAX_QUESTION_CHARS,
                   'placeholder': 'e.g. How should I think about SIP vs RD for a 5-year goal?'})
    use_numbers = BooleanField('Include my budget numbers in this question (income, expenses, surplus, goals)')
    submit = SubmitField('Ask')