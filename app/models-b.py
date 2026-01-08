from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    registered_on = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    balance = db.Column(db.Float, default=80)  # 确保这个字段存在
    status = db.Column(db.Integer, default=1)  # 确保这个字段存在

    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"

class VerificationCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(4), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"VerificationCode('{self.email}', '{self.code}')"

class CheckResult(db.Model):
    __tablename__ = 'check_result'
    id = db.Column(db.Integer, primary_key=True)
    user = db.Column(db.String, nullable=False)
    card_number = db.Column(db.String, nullable=False)
    pin = db.Column(db.Integer, nullable=False)
    country = db.Column(db.String, nullable=False)
    result = db.Column(db.String, nullable=False)
    balance = db.Column(db.Float, nullable=False)
    query_time = db.Column(db.String, nullable=False)
    completion_time = db.Column(db.String, nullable=False)
