import re

def is_valid_username(username):
    # 用户名长度不小于4位，由字母或字母加数字组成，不得为纯数字
    if len(username) < 4:
        return False
    if username.isdigit():
        return False
    return re.match(r'^[a-zA-Z][a-zA-Z0-9]*$', username) is not None

def is_valid_password(password):
    # 密码长度不小于6位，允许任意字符
    return len(password) >= 6

def is_valid_email(email):
    # 简单的邮箱格式验证
    return re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', email) is not None

def is_valid_phone(phone):
    # 简单的手机号格式验证（这里只检查是否为数字，实际应用中可能需要更复杂的验证）
    return phone.isdigit() and len(phone) >= 6
