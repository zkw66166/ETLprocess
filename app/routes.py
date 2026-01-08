from flask import Blueprint, render_template, url_for, flash, send_file, send_from_directory, redirect, request, jsonify, session, g, current_app
from flask_login import LoginManager, login_user, current_user, logout_user, login_required
from app import db, bcrypt
from app.forms import RegistrationForm, LoginForm, ResetPasswordRequestForm, BalanceForm, AdminBalanceForm, CardForm
from app.models import User, VerificationCode, CheckResult, db, create_card_model, write_result, get_driver, get_current_ip, check_balance
from app.email import send_verification_email, send_balance_email
import random
from datetime import datetime, timedelta
from flask_babel import gettext as _
from flask_login import login_required
from flask_sqlalchemy import SQLAlchemy
import sqlite3
import os
from io import BytesIO
import logging
from sqlalchemy import func
import pandas as pd
import traceback
import re

from config import Config
# from forms import CardForm
# from models import db, create_card_model, write_result, get_driver, get_current_ip, check_balance


# 配置日志
logging.basicConfig(level=logging.DEBUG)

bp = Blueprint('routes', __name__)
# app = Flask(__name__)
# app.config.from_object(Config)
# db.init_app(app)
login_manager = LoginManager()
# login_manager.init_app(app)

# 设置日志记录
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

current_progress = "0/0"




# @bp.route("/")
# def index():
#     if current_user.is_authenticated:
#         return redirect(url_for('routes.index'))
#     return redirect(url_for('routes.login'))

@bp.route("/login", methods=['GET', 'POST'])
def login():
    # if current_user.is_authenticated:
    #     return redirect(url_for('routes.home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter((User.email == form.username_or_email.data) | (User.username == form.username_or_email.data)).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user)
            session['username'] = user.username  # 将用户名存储在会话中
            if user.username == 'admin':
                return redirect(url_for('routes.admin_balance'))
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('routes.index'))
        else:
            if not user:
                form.username_or_email.errors.append(_('该用户名或邮箱未注册。'))
            else:
                form.password.errors.append(_('登录失败。请检查用户名/邮箱和密码。'))
    return render_template('login.html', title=_('登录'), form=form)


@bp.route("/register", methods=['GET', 'POST'])
def register():
    # if current_user.is_authenticated:
    #     return redirect(url_for('routes.home'))
    form = RegistrationForm()
    if form.validate_on_submit():
        verification = VerificationCode.query.filter_by(email=form.email.data, code=form.verification_code.data).first()
        if verification and (datetime.utcnow() - verification.created_at) < timedelta(minutes=2):
            hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
            phone = form.country_code.data + form.phone.data
            user = User(
                username=form.username.data,
                email=form.email.data,
                password=hashed_password,
                phone=phone,
                balance=80,  # 设置balance默认值
                status=1    # 设置status默认值
            )
            db.session.add(user)
            db.session.delete(verification)
            db.session.commit()
            flash(_('您的账户已创建！现在您可以登录了。'), 'success')
            return redirect(url_for('routes.login'))
        else:
            form.verification_code.errors.append(_('验证码无效或已过期。'))
    return render_template('register.html', title=_('注册'), form=form)

@bp.route('/balance', methods=['GET', 'POST'])
@login_required
def balance():
    form = BalanceForm()
    if form.validate_on_submit():
        # 处理表单提交逻辑
        pass
    return render_template('balance.html', title='我的余额', form=form)

@bp.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('routes.login'))



# @bp.route("/reset_password", methods=['GET', 'POST'])
# def reset_password():
#     # if current_user.is_authenticated:
#     #     return redirect(url_for('routes.home'))
#     form = ResetPasswordRequestForm()
#     if form.validate_on_submit():
#         user = User.query.filter_by(email=form.email.data).first()
#         if user:
#             verification = VerificationCode.query.filter_by(email=form.email.data, code=form.verification_code.data).first()
#             if verification and (datetime.utcnow() - verification.created_at) < timedelta(minutes=2):
#                 hashed_password = bcrypt.generate_password_hash(form.new_password.data).decode('utf-8')
#                 user.password = hashed_password
#                 db.session.commit()
#                 flash(_('您的密码已重置！现在您可以登录了。'), 'success')
#                 return redirect(url_for('routes.login'))
#             else:
#                 form.verification_code.errors.append(_('验证码无效或已过期。'))
#         else:
#             form.email.errors.append(_('该邮箱未注册。'))
#     return render_template('reset_password.html', title=_('重置密码'), form=form)
#
# @bp.route("/reset_password_plain", methods=['GET', 'POST'])
# def reset_password_plain():
#     # if current_user.is_authenticated:
#     #     return redirect(url_for('routes.home'))
#     form = ResetPasswordRequestForm()
#     if form.validate_on_submit():
#         user = User.query.filter_by(email=form.email.data).first()
#         if user:
#             verification = VerificationCode.query.filter_by(email=form.email.data, code=form.verification_code.data).first()
#             if verification and (datetime.utcnow() - verification.created_at) < timedelta(minutes=2):
#                 hashed_password = bcrypt.generate_password_hash(form.new_password.data).decode('utf-8')
#                 user.password = hashed_password
#                 db.session.commit()
#                 flash(_('您的密码已重置！'), 'success')
#                 # return redirect(url_for('routes.login'))
#             else:
#                 form.verification_code.errors.append(_('验证码无效或已过期。'))
#         else:
#             form.email.errors.append(_('该邮箱未注册。'))
#     return render_template('reset_password_plain.html', title=_('重置密码'), form=form)
def handle_password_reset(form, template_name, should_redirect=True):
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            verification = VerificationCode.query.filter_by(email=form.email.data, code=form.verification_code.data).first()
            if verification and (datetime.utcnow() - verification.created_at) < timedelta(minutes=2):
                hashed_password = bcrypt.generate_password_hash(form.new_password.data).decode('utf-8')
                user.password = hashed_password
                db.session.commit()
                flash(_('您的密码已重置！'), 'success')
                if should_redirect:
                    return redirect(url_for('routes.login'))
            else:
                form.verification_code.errors.append(_('验证码无效或已过期。'))
        else:
            form.email.errors.append(_('该邮箱未注册。'))
    return render_template(template_name, title=_('重置密码'), form=form)

@bp.route("/reset_password", methods=['GET', 'POST'])
def reset_password():
    # if current_user.is_authenticated:
    #     return redirect(url_for('routes.home'))
    form = ResetPasswordRequestForm()
    return handle_password_reset(form, 'reset_password.html')

@bp.route("/reset_password_plain", methods=['GET', 'POST'])
def reset_password_plain():
    # if current_user.is_authenticated:
    #     return redirect(url_for('routes.home'))
    form = ResetPasswordRequestForm()
    return handle_password_reset(form, 'reset_password_plain.html', should_redirect=False)


######


@bp.route("/send_verification_code", methods=['POST'])
def send_verification_code():
    data = request.get_json()
    email = data.get('email')
    if not email:
        return jsonify({'error': 'Invalid email address'}), 400

    # 检查是否在短时间内已经发送过验证码
    time_limit = datetime.utcnow() - timedelta(minutes=2)
    recent_verification = VerificationCode.query.filter_by(email=email).filter(VerificationCode.created_at > time_limit).first()
    if recent_verification:
        return jsonify({'error': _('验证码已发送，请稍后再试。')}), 400

    code = random.randint(1000, 9999)
    verification_code = VerificationCode(email=email, code=code)
    db.session.add(verification_code)
    db.session.commit()

    if send_verification_email(email, code):
        return jsonify({'message': _('验证码已发送。')}), 200
    else:
        return jsonify({'error': _('发送验证码失败，请稍后再试。')}), 500

@bp.route("/check_email_registered", methods=['POST'])
def check_email_registered():
    data = request.get_json()
    email = data.get('email')
    if not email:
        return jsonify({'error': 'Invalid email address'}), 400

    user = User.query.filter_by(email=email).first()
    if user:
        return jsonify({'registered': True}), 200
    else:
        return jsonify({'registered': False}), 200

# 语言切换路由
@bp.route("/change_language", methods=['POST'])
def change_language():
    language = request.form.get('language')
    if language:
        session['language'] = language
        return jsonify({'message': _('语言已切换'), 'reload': True})  # 添加 reload 标志
    return jsonify({'message': _('语言切换失败')}), 400

@bp.before_app_request
def before_request():
    g.locale = str(current_app.get_locale())

@bp.route('/deduct_balance')
@login_required
def deduct_balance():
    if current_user.balance >= 5:
        current_user.balance -= 5
        db.session.commit()
        flash(_('余额扣减5。当前余额：{}').format(current_user.balance), 'success')
    else:
        flash(_('余额不足，无法扣减。当前余额：{}').format(current_user.balance), 'danger')
    return redirect(url_for('routes.home'))

@bp.route('/admin_balance', methods=['GET', 'POST'])
@login_required
def admin_balance():
    if current_user.username != 'admin':
        flash(_('You do not have permission to access this page.'), 'danger')
        return redirect(url_for('routes.home'))

    users = User.query.all()
    form = AdminBalanceForm()

    if form.validate_on_submit():
        for user in users:
            if user.username == form.username.data:
                user.balance = form.balance.data
                user.status = form.status.data
                db.session.commit()
                flash(_('User balance and status updated successfully.'), 'success')
                return redirect(url_for('routes.admin_balance'))

    return render_template('admin_balance.html', title=_('Manage Balance'), users=users, form=form)



@bp.route('/update_balance', methods=['POST'])
@login_required
def update_balance():
    user_id = request.form.get('id')
    balance = request.form.get('balance')
    status = request.form.get('status')
    send_email_flag = request.form.get('send_email')

    user = User.query.get(user_id)
    if user:
        user.balance = balance
        user.status = status
        db.session.commit()
        flash('User information updated successfully', 'success')

        if send_email_flag == 'yes':
            subject = "Balance Update Notification"
            body = """Your account information has been updated.
Your new balance is: {}
Status: {}""".format(balance, status)
            send_balance_email(user.email, subject, body)
            flash(f'Email sent to user： {user.username}', 'info')
    else:
        flash('User not found', 'danger')

    return redirect(url_for('routes.admin_balance'))

@bp.route("/home")
@login_required
def home():
    return render_template('home.html', title=_('Acchart'))

@bp.route("/home_one")
@login_required
def home_one():
    return render_template('home_one.html', title=_('Welcome'))

@bp.route('/check_amazon')
def check_amazon():
    # Your code here
    # return  redirect(url_for('routes.check_amazon'))
    return render_template('check_amazon.html', title=_('Amazon'))

@bp.route('/check_bestbuy')
def check_bestbuy():
    # Your code here
    return render_template('check_bestbuy.html', title=_('Bestbuy'))

@bp.route('/check_lululemon')
def check_lululemon():
    # Your code here
    return render_template('check_lululemon.html', title=_('Lululemon'))

@bp.route('/check_homedepot')
def check_homedepot():
    # Your code here
    return render_template('check_homedepot.html', title=_('Homedepot'))

@bp.route('/check_walmart')
def check_walmart():
    # Your code here
    return render_template('check_walmart.html', title=_('Walmart'))

@bp.route('/check_sephora')
def check_sephora():
    # Your code here
    return render_template('check_sephora.html', title=_('Sephora'))

@bp.route('/card_query')
def card_query():
    return render_template('card_query.html')

@bp.route('/save_query_result', methods=['POST'])
def save_query_result():
    data = request.get_json()
    card_number = data.get('cardNumber')
    pin = data.get('pin')
    result = data.get('result')

    if card_number and pin and result:
        conn = sqlite3.connect('sql_data')
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS card_query_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_number TEXT NOT NULL,
                pin TEXT NOT NULL,
                result TEXT NOT NULL,
                query_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            INSERT INTO card_query_results (card_number, pin, result)
            VALUES (?, ?, ?)
        """, (card_number, pin, result))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Result saved successfully'}), 200
    else:
        return jsonify({'error': 'Invalid data'}), 400


def query_db(query, args=(), one=False):
    con = sqlite3.connect('sql_data')
    cur = con.cursor()
    cur.execute(query, args)
    rv = cur.fetchall()
    cur.close()
    con.close()
    # return (rv[0] if rv else None) if one else rv
    return [
        {
            'ID': 1,
            'user': 'user1',
            'card': '1234',
            'Pin': '5678',
            'country': 'CN',
            'result': 'Success',
            'balance': '100',
            'query_time': '2024-07-23 12:00:00',
            'completion_time': '2024-07-23 12:01:00'
        }
    ]

@bp.route('/fetch_data', methods=['GET'])
def fetch_data():
    try:
        print('Fetching data from database...')
        rows = CheckResult.query.all()
        data = []
        for row in rows:
            data.append({
                'ID': row.id,
                'user': row.user,
                'card': row.card_number,
                'Pin': row.pin,
                'country': row.country,
                'result': row.result,
                'balance': row.balance,
                'query_time': row.query_time,
                'completion_time': row.completion_time,
            })
        # print('Data fetched successfully:', data)
        return jsonify(data)
    except Exception as e:
        print(f"Error fetching data: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/filter', methods=['GET'])
def filter_table():
    filter_value = request.args.get('filter', 'all')

    try:
        if filter_value == 'all':
            cards = CheckResult.query.all()
        else:
            cards = CheckResult.query.filter_by(result=filter_value).all()

        result = [card.to_dict() for card in cards]
        return jsonify(result)
    except Exception as e:
        logging.error(f"查询错误: {e}")
        return jsonify({"error": "查询失败"}), 500

# 在模型类中添加 to_dict 方法以便将结果转换为字典
def to_dict(self):
    return {column.name: getattr(self, column.name) for column in self.__table__.columns}

CheckResult.to_dict = to_dict


@bp.route('/stats', methods=['GET'])
def get_stats():
    try:
        total_balance = db.session.query(func.sum(CheckResult.balance)).scalar() or 0
        total_cards = CheckResult.query.count()
        normal_count = CheckResult.query.filter_by(result="正常").count()
        redeemed_count = CheckResult.query.filter_by(result="已被兑换").count()
        invalid_count = CheckResult.query.filter_by(result="无效").count()
        suspicious_count = CheckResult.query.filter_by(result="未知").count()

        stats = {
            'total_balance': total_balance,
            'total_cards': total_cards,
            'normal_count': normal_count,
            'redeemed_count': redeemed_count,
            'invalid_count': invalid_count,
            'suspicious_count': suspicious_count
        }
        return jsonify(stats)
    except Exception as e:
        logging.error(f"统计错误: {e}")
        return jsonify({"error": "统计失败"}), 500

######


#同时导出到服务器excel file目录以及本地目录(受浏览器限制，以后最好改为https而不是http)
# @bp.route('/export', methods=['POST'])
# @login_required
# def export():
#     try:
#         data = request.json['data']
#         username = current_user.username
#         activeTabText = request.json['activeTabText']
#         now = pd.Timestamp.now().strftime('%Y-%m-%d %H-%M-%S')
#         filename = f"{username} {activeTabText} {now}.xlsx"
#         directory = os.path.join(os.getcwd(), 'excel file')
#
#         if not os.path.exists(directory):
#             os.makedirs(directory)
#
#         file_path = os.path.join(directory, filename)
#
#         df = pd.DataFrame(data)
#
#         with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
#             df.to_excel(writer, index=False, sheet_name='Sheet1')
#
#         return jsonify({'filename': filename})
#     except Exception as e:
#         error_message = f"Error exporting data: {str(e)}\n{traceback.format_exc()}"
#         print(error_message)
#         return jsonify({'error': error_message}), 500

@bp.route('/download/<filename>', methods=['GET'])
@login_required
def download(filename):
    directory = os.path.join(os.getcwd(), 'excel file')
    return send_from_directory(directory, filename)


###从check_card app.py迁移过来
# @bp.route("/")
# def index():
#     if current_user.is_authenticated:
#         return redirect(url_for('routes.index'))
#     return redirect(url_for('routes.login'))

@bp.route('/index', methods=['GET', 'POST'])
def index():
    global current_progress
    # 检查用户是否已登录
    if 'username' not in session:
        return redirect(url_for('routes.login'))

    logger.info("进入 index 页面")
    form = CardForm()
    progress = None
    if form.validate_on_submit():
        logger.info("表单提交成功")
        card_data = form.cards.data.strip().split('\n')
        cards = [re.split(r'\s+', line.strip()) for line in card_data if re.split(r'\s+', line.strip())]
        total_cards = len(cards)
        current_progress = f"0/{total_cards}"

        username = session.get('username', 'Andy647')

        # 初始化 WebDriver 并获取页面标题
        driver = get_driver()
        if driver is None:
            logger.error("无法初始化 WebDriver，程序退出")
            return "无法初始化 WebDriver，程序退出"

        driver.get("http://8.217.104.235:9201")
        page_title = driver.title
        driver.quit()

        table_name = f"{username}_{page_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        form.table_name.data = table_name
        Card = create_card_model(table_name)
        db.create_all()
        logger.info(f"创建新表: {table_name}")

        driver = get_driver()
        if driver is None:
            logger.error("无法初始化 WebDriver，程序退出")
            return "无法初始化 WebDriver，程序退出"

        ip_address = get_current_ip()
        logger.info(f"读取到的卡片信息: {cards}")

        for index, card_info in enumerate(cards):
            if len(card_info) == 2:
                card_number, pin = card_info
                check_balance(driver, card_number, pin, Card, username, ip_address, page_title)
                current_progress = f"{index + 1}/{total_cards}"
                logger.info(f"当前进度: {current_progress}")
            else:
                logger.warning(f"警告: 跳过格式不正确的卡信息: {card_info}")

        driver.quit()
        logger.info("处理完成，关闭 WebDriver")

        return redirect(url_for('routes.results', table_name=table_name))

    logger.info("渲染 index 页面")
    return render_template('index.html', form=form, progress=current_progress)


@bp.route('/results/<table_name>', methods=['GET'])
def results(table_name):
    logger.info(f"显示结果页面: {table_name}")
    page = request.args.get('page', 1, type=int)
    Card = create_card_model(table_name)
    cards_query = Card.query.paginate(page, 50, False)
    next_url = url_for('routes.results', table_name=table_name, page=cards_query.next_num) if cards_query.has_next else None
    prev_url = url_for('routes.results', table_name=table_name, page=cards_query.prev_num) if cards_query.has_prev else None

    return render_template('results.html', cards=cards_query.items, next_url=next_url, prev_url=prev_url, table_name=table_name)

@bp.route('/export/<table_name>', methods=['GET'])
def export(table_name):
    logger.info(f"导出数据到 Excel 文件: {table_name}")
    Card = create_card_model(table_name)
    cards = Card.query.all()

    data = [{
        'ID': card.id,
        'Card Number': card.card_number,
        'PIN': card.pin,
        'Balance': card.balance,
        'Username': card.username,
        'Page Title': card.page_title,
        'IP Address': card.ip_address,
        'Input Time': card.input_time,
        'Balance Time': card.balance_time
    } for card in cards]

    df = pd.DataFrame(data)
    username = cards[0].username if cards else "export"
    page_title = cards[0].page_title if cards else "results"
    filename = f"{username}_{page_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    # 使用绝对路径
    filepath = os.path.join(current_app.root_path, 'exports', filename)

    df.to_excel(filepath, index=False)

    return send_file(filepath, as_attachment=True)

@bp.route('/progress')
def get_progress():
    return jsonify(progress=current_progress)

def get_current_username():
    return session.get('username', 'andy')

@bp.route('/list_user_tables')
def list_user_tables():
    if 'username' not in session:
        return redirect(url_for('routes.login'))

    username = get_current_username()
    query = f"SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%{username}_%'"
    result = db.session.execute(query)
    table_names = [row[0] for row in result]
    return render_template('list_user_tables.html', table_names=table_names)

@bp.route('/download_table/<table_name>')
def download_table(table_name):
    query = f"SELECT * FROM {table_name}"
    df = pd.read_sql(query, db.session.bind)

    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name=table_name)
        writer.save()

    output.seek(0)
    return send_file(output, as_attachment=True, download_name=f"{table_name}.xlsx", mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.route('/delete_table', methods=['POST'])
def delete_table():
    table_name = request.form['table_name']
    logger.info(f"删除表: {table_name}")
    try:
        db.session.execute(f"DROP TABLE IF EXISTS {table_name}")
        db.session.commit()
        flash(f"表 {table_name} 删除成功！", "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"删除表 {table_name} 时出错: {e}")
        flash(f"删除表 {table_name} 时出错！", "danger")
    return redirect(url_for('routes.list_user_tables'))

# 模拟用户登录（用于测试）
# @bp.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         session['username'] = request.form['username']
#         return redirect(url_for('index'))
#     return '''
#         <form method="post">
#             <label for="username">用户名:</label>
#             <input type="text" id="username" name="username">
#             <input type="submit" value="登录">
#         </form>
#     '''

# @bp.route("/logout")
# def logout():
#     logout_user()
#     return redirect(url_for('routes.login'))

@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)
