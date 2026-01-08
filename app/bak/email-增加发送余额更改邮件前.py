from flask_mail import Message
from app import mail
from flask import current_app
from flask_babel import gettext as _  # 导入gettext模块中的_函数

def send_verification_email(to, code):
    subject = _("您的验证码")
    body = _("您的验证码是：{code}。此验证码在2分钟内有效。").format(code=code)

    msg = Message(subject,
                  sender=current_app.config['MAIL_USERNAME'],
                  recipients=[to])
    msg.body = body

    try:
        mail.send(msg)
        current_app.logger.info(_("成功发送邮件到 {to}").format(to=to))
        return True
    except Exception as e:
        current_app.logger.error(_("发送邮件时出错: {error}").format(error=str(e)))  # 使用 Flask 的日志系统记录详细错误信息
        return False
