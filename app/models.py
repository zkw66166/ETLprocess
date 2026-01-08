from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import chromedriver_autoinstaller
from selenium.webdriver.chrome.service import Service
from PIL import Image
import pytesseract
import io
import random
import time
import os
import requests
import traceback
import logging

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

# Integrating models-a.py content
def create_card_model(table_name):
    class Card(db.Model):
        __tablename__ = table_name
        __table_args__ = {'extend_existing': True}
        id = db.Column(db.Integer, primary_key=True)
        username = db.Column(db.String(100))
        page_title = db.Column(db.String(200))
        ip_address = db.Column(db.String(50))
        card_number = db.Column(db.String(50))
        pin = db.Column(db.String(50))
        input_time = db.Column(db.DateTime)
        balance_time = db.Column(db.DateTime)
        balance = db.Column(db.String(100))

    return Card

def write_result(Card, username, page_title, ip_address, card_number, pin, input_time, balance_time, balance):
    if isinstance(input_time, str):
        input_time = datetime.strptime(input_time, '%Y-%m-%d %H:%M:%S')
    if isinstance(balance_time, str):
        balance_time = datetime.strptime(balance_time, '%Y-%m-%d %H:%M:%S')

    try:
        new_card = Card(
            username=username,
            page_title=page_title,
            ip_address=ip_address,
            card_number=card_number,
            pin=pin,
            input_time=input_time,
            balance_time=balance_time,
            balance=balance
        )
        db.session.add(new_card)
        db.session.commit()
    except Exception as e:
        print(f"写入结果时发生错误: {str(e)}")
        db.session.rollback()
    logger = logging.getLogger(__name__)
    logger.debug(f"写入结果: {card_number}, {balance}")

def get_driver():
    logger = logging.getLogger(__name__)
    logger.info("初始化 WebDriver")
    try:
        chromedriver_autoinstaller.install()
        driver = webdriver.Chrome()
    except Exception as e:
        print(f"自动安装 ChromeDriver 失败: {e}")
        print("尝试使用手动下载的 ChromeDriver...")
        # chromedriver_path = os.path.join(os.getcwd(), "C:/Users/dttku/.wdm/drivers/chromedriver/win64/127.0.6533.72/chromedriver-win32/chromedriver.exe")
        chromedriver_path = os.path.join(os.getcwd(), "c:\Downloads\chromedriver-win64\chromedriver.exe")

        if not os.path.exists(chromedriver_path):
            print(f"错误: 在 {chromedriver_path} 未找到 ChromeDriver")
            print("请从 https://chromedriver.chromium.org/downloads 下载与您的 Chrome 版本匹配的 ChromeDriver")
            print("并将 chromedriver.exe 放在当前目录下")
            return None

        service = Service(chromedriver_path)
        options = webdriver.ChromeOptions()
        # options.add_argument('--ignore-certificate-errors')
        # options.add_argument('--ignore-ssl-errors')
        driver = webdriver.Chrome(service=service, options=options)
        # driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    return driver

pytesseract.pytesseract.tesseract_cmd = r'd:\Program Files\Tesseract-OCR\tesseract.exe'

def get_current_ip():
    logger = logging.getLogger(__name__)
    logger.info("获取当前 IP 地址")
    try:
        response = requests.get('https://api.ipify.org')
        return response.text
    except:
        return "无法获取IP地址"

def read_card_info(file_path):
    logger = logging.getLogger(__name__)
    logger.info(f"读取卡片信息: {file_path}")
    cards = []
    with open(file_path, 'r') as file:
        for line in file:
            parts = line.strip().split(',')
            if len(parts) == 2:
                cards.append(parts)
            else:
                print(f"警告: 忽略格式不正确的行: {line.strip()}")
    return cards

def is_captcha_button(image):
    logger = logging.getLogger(__name__)
    logger.debug("检查是否为验证码按钮")
    try:
        text = pytesseract.image_to_string(image, lang='eng')
        if 'PRESS & HOLD' in text:
            return True
    except Exception as e:
        print(f"Error in OCR processing: {e}")
    return False

def is_captcha_verified(image):
    logger = logging.getLogger(__name__)
    logger.debug("检查验证码是否已验证")
    try:
        text = pytesseract.image_to_string(image, lang='eng')
        if '√' in text:
            return True
    except Exception as e:
        print(f"Error in OCR processing: {e}")
    return False

def crop_captcha_button(driver):
    logger = logging.getLogger(__name__)
    logger.debug("裁剪验证码按钮")
    screenshot = driver.get_screenshot_as_png()
    screenshot = Image.open(io.BytesIO(screenshot))
    width, height = screenshot.size
    left = width / 2 - 100
    top = height / 2 - 50
    right = width / 2 + 100
    bottom = height / 2 + 50
    captcha_image = screenshot.crop((left, top, right, bottom))
    return captcha_image

def simulate_human_interaction(driver, element):
    logger = logging.getLogger(__name__)
    logger.debug("模拟人类交互")
    action = ActionChains(driver)
    action.move_to_element(element).perform()
    for _ in range(10):
        x_offset = random.randint(-10, 10)
        y_offset = random.randint(-10, 10)
        action.move_by_offset(x_offset, y_offset).perform()
        time.sleep(0.1)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(2)

def check_balance(driver, card_number, pin, Card, username, ip_address, page_title):
    logger = logging.getLogger(__name__)
    logger.info(f"查询余额: {card_number}")
    print(f"查询卡: {card_number}, PIN: {pin}")
    driver.get("http://8.217.104.235:9201")
    input_time = datetime.now()

    try:
        print("等待页面完全加载...")
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'cardNumber'))
        )
        print("页面加载完成。")
        page_title = driver.title

        while True:
            try:
                card_number_input = driver.find_element(By.ID, 'cardNumber')
                pin_input = driver.find_element(By.ID, 'pin')
                break
            except:
                pass

        input_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for char in card_number:
            card_number_input.send_keys(char)
        for char in pin:
            pin_input.send_keys(char)

        print("等待查询按钮加载...")
        check_balance_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//button[text()="Check Balance"]'))
        )
        print("查询按钮已加载。")

        try:
            check_balance_button.click()
        except Exception:
            print("使用 JavaScript 点击按钮...")
            driver.execute_script("arguments[0].click();", check_balance_button)

        print("等待查询结果...")
        try:
            balance = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.ID, 'amount'))
            ).text
            balance_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"卡号: {card_number}, 余额: {balance}")

            write_result(Card, username, page_title, ip_address, card_number, pin, input_time, balance_time, balance)
        except Exception as e:
            print(f"查询过程中发生错误: {str(e)}")
            write_result(Card, username, page_title, ip_address, card_number, pin, input_time, datetime.now(), f"错误: {str(e)}")

            try:
                error_message = driver.find_element(By.XPATH, '//*[@id="amount"] | //*[@class="error-message"]')
                if error_message:
                    error_text = error_message.text
                    print(f"错误信息: {error_text}")
                    balance_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    write_result(output_file, username, page_title, ip_address, card_number, pin, input_time, balance_time, f"错误: {error_text}")
            except Exception as inner_e:
                print(f"未找到余额或错误信息: {inner_e}")
                balance_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                write_result(output_file, username, page_title, ip_address, card_number, pin, input_time, balance_time, "未找到余额或错误信息")

    except Exception as e:
        print(f"查询过程中发生错误: {e}")
        print(traceback.format_exc())
        balance_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        write_result(output_file, username, page_title, ip_address, card_number, pin, input_time, balance_time, f"错误: {str(e)}")
