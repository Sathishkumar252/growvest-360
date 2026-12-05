from flask_wtf import FlaskForm
from wtforms import PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current password', validators=[DataRequired()])
    new_password = PasswordField('New password', validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField('Confirm new password', validators=[
        DataRequired(), EqualTo('new_password', message='Passwords must match.')])
    change_submit = SubmitField('Change password')

    def validate_new_password(self, field):
        if field.data == self.current_password.data:
            raise ValidationError('The new password must be different from the current one.')


class DeleteAccountForm(FlaskForm):
    delete_password = PasswordField('Your password', validators=[DataRequired()])
    understand = BooleanField('I understand that my account and all my data will be deleted for good',
                              validators=[DataRequired(message='Please tick this box to continue.')])
    delete_submit = SubmitField('Delete my account')