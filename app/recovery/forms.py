from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo


class ForgotForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    submit = SubmitField('Send reset link')


class ResetForm(FlaskForm):
    password = PasswordField('New password', validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField('Confirm new password', validators=[
        DataRequired(), EqualTo('password', message='Passwords must match.')])
    submit = SubmitField('Update password')