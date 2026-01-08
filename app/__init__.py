import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, request, session, redirect, url_for, jsonify, g
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_mail import Mail
from config import Config
from flask_babel import Babel
# from app.models import CheckResult

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
mail = Mail()
babel = Babel()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(Config)

    app.config['SECRET_KEY'] = 'your_secret_key'
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['BABEL_DEFAULT_LOCALE'] = 'zh'
    app.config['BABEL_TRANSLATION_DIRECTORIES'] = 'translations'
    # app.config['LANGUAGES'] = ['zh', 'en']
    @app.before_request
    def before_request():
        g.locale = str(request.accept_languages.best_match(['en', 'zh']))
        # refresh()  # 刷新 Babel 以确保翻译生效 对不起，我在之前的代码中误用了 refresh() 函数。实际上，flask_babel 库没有 refresh 这个函数

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    babel.init_app(app)

    # 注册蓝图
    from app.routes import bp as routes_bp
    app.register_blueprint(routes_bp)

    @babel.localeselector
    def get_locale():
        # 先检查 session 中的语言设置
        if 'language' in session:
            return session['language']
        # 否则根据浏览器的 Accept-Language 头信息选择语言
        return request.accept_languages.best_match(app.config['LANGUAGES'])

    # 将 get_locale 函数挂载到 app 上
    app.get_locale = get_locale

    # 设置默认路由到 login 页面
    @app.route('/')
    def default_route():
        return redirect(url_for('routes.login'))

    # 配置日志记录
    if not app.debug:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler('logs/app.log', maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)

        app.logger.setLevel(logging.INFO)
        app.logger.info('App startup')

    # 添加错误处理
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request'}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500

    return app
