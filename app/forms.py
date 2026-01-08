from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, DecimalField, TextAreaField, HiddenField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from app.models import User
from flask_babel import lazy_gettext as _l  # 导入lazy_gettext模块中的_l函数

class RegistrationForm(FlaskForm):
    username = StringField(_l('用户名'), validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField(_l('邮箱'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('密码'), validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField(_l('确认密码'), validators=[DataRequired(), EqualTo('password', message=_l('两次输入的密码不一致'))])
    country_code = SelectField(_l('国家代码'), choices=[
        ('+1', _l('+1加拿大')), ('+1', _l('+1美国')), ('+86', _l('+86中国大陆')),
        ('+852', _l('+852香港')), ('+886', _l('+886台湾')), ('+84', _l('+84越南')),
        ('+82', _l('+82韩国')), ('+81', _l('+81日本')), ('+65', _l('+65新加坡')),
        ('+60', _l('+60马来西亚')), ('+91', _l('+91印度')), ('+92', _l('+92巴基斯坦'))
    ])
    phone = StringField(_l('手机号'), validators=[DataRequired()])
    verification_code = StringField(_l('验证码'), validators=[DataRequired(), Length(min=4, max=4)])
    submit = SubmitField(_l('注册'))

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError(_l('该用户名已被使用，请选择其他用户名。'))

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError(_l('该邮箱已被注册，请使用其他邮箱。'))

    def validate_phone(self, phone):
        user = User.query.filter_by(phone=phone.data).first()
        if user:
            raise ValidationError(_l('该手机号已被注册，请使用其他手机号。'))

class LoginForm(FlaskForm):
    username_or_email = StringField(_l('用户名或邮箱'), validators=[DataRequired()])
    password = PasswordField(_l('密码'), validators=[DataRequired()])
    submit = SubmitField(_l('登录'))

class ResetPasswordRequestForm(FlaskForm):
    email = StringField(_l('邮箱'), validators=[DataRequired(), Email()])
    verification_code = StringField(_l('验证码'), validators=[DataRequired(), Length(min=4, max=4)])
    new_password = PasswordField(_l('新密码'), validators=[DataRequired(), Length(min=6)])
    submit = SubmitField(_l('重置密码'))

class BalanceForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    balance = DecimalField('Balance', validators=[DataRequired()])
    submit = SubmitField('Submit')

class AdminBalanceForm(FlaskForm):
    username = StringField(_l('用户名'), validators=[DataRequired()])
    balance = DecimalField(_l('余额'), validators=[DataRequired()])
    status = SelectField(_l('状态'), choices=[(0, _l('禁用')), (1, _l('启用'))], coerce=int, validators=[DataRequired()])
    submit = SubmitField(_l('更新'))

class CardForm(FlaskForm):
    cards = TextAreaField('Cards (one per line, format: card_number,pin)', validators=[DataRequired()])
    table_name = HiddenField('Table Name')
    submit = SubmitField('Check Balance')
