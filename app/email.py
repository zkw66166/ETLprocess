from flask_mail import Message
from app import mail
from flask import current_app
from flask_babel import gettext as _  # 导入gettext模块中的_函数

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import flash
import logging

logger = logging.getLogger(__name__)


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


logger = logging.getLogger(__name__)

def send_balance_email(to_email, subject, body):
    from_email = "service_acchart@hotmail.com"
    password = "Abc$$123456"
    try:
        # 创建 MIMEMultipart 对象
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = subject  # 直接设置 Subject

        # 添加邮件内容，确保使用 utf-8 编码
        body = MIMEText(body, 'plain', 'utf-8')
        msg.attach(body)

        with smtplib.SMTP('smtp.office365.com', 587) as server:
            server.starttls()  # 启用 TLS 加密
            server.login(from_email, password)
            server.sendmail(from_email, to_email, msg.as_string())

        flash('Email sent successfully!', 'success')
    except Exception as e:
        logger.error(f'Failed to send email: {str(e)}')
        flash(f'Failed to send email: {str(e)}', 'error')
