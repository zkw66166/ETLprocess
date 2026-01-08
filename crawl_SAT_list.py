# -*- coding: utf-8 -*-
import os
import time
from datetime import datetime
import pandas as pd

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException

URL = "https://fgk.chinatax.gov.cn/zcfgk/c102416/listflfg.html"
CHROMEDRIVER_PATH = r"C:\Tools\chromedriver\chromedriver.exe"  # 你的本地驱动

# 登录等待最长时间（秒）
LOGIN_WAIT_SECONDS = 180
# 翻页后等待加载超时（秒）
PAGELOAD_TIMEOUT = 25

def ensure_outdir():
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    dirname = f"SAT{ts}"
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), dirname)
    os.makedirs(outdir, exist_ok=True)
    return outdir

def create_driver(headless=False):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")  # 如需无头运行可设为 True
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    service = Service(CHROMEDRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(60)
    return driver

def wait_list_loaded(driver):
    wait = WebDriverWait(driver, PAGELOAD_TIMEOUT)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".list ul li")) > 0)

def read_page_rows(driver):
    items = driver.find_elements(By.CSS_SELECTOR, ".list ul li")
    rows = []
    for li in items:
        def text_or_blank(sel):
            try:
                return li.find_element(By.CSS_SELECTOR, sel).text.strip()
            except NoSuchElementException:
                return ""
        xh = text_or_blank(".xh")
        try:
            title_el = li.find_element(By.CSS_SELECTOR, ".bt")
            title = title_el.text.strip()
        except NoSuchElementException:
            title = ""
        fwzh = text_or_blank(".fwzh")
        cwrq = text_or_blank(".cwrq")
        rows.append([xh, title, fwzh, cwrq])
    return rows

def save_csv(rows, outdir, page_no):
    df = pd.DataFrame(rows, columns=["序号", "标题", "发文字号", "成文日期"])
    path = os.path.join(outdir, f"{page_no}.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"保存第{page_no}页 -> {path}")

def find_next_button(driver):
    container = driver.find_element(By.ID, "pages")

    # 若下一页处于禁用态，返回 None
    disabled_next = container.find_elements(By.CSS_SELECTOR, ".layui-laypage-next.layui-disabled")
    if disabled_next:
        return None

    # layui 默认的下一页
    cand = container.find_elements(By.CSS_SELECTOR, ".layui-laypage-next")
    if cand:
        return cand[0]

    # 退化到文本定位
    cands = container.find_elements(By.XPATH, ".//a[normalize-space(text())='下一页' or contains(@class,'next')]")
    if cands:
        return cands[0]

    return None

def is_last_page(driver):
    try:
        container = driver.find_element(By.ID, "pages")
    except NoSuchElementException:
        return True
    if container.find_elements(By.CSS_SELECTOR, ".layui-laypage-next.layui-disabled"):
        return True
    # 找不到“下一页”也视作最后页
    if not container.find_elements(By.CSS_SELECTOR, ".layui-laypage-next") and \
       not container.find_elements(By.XPATH, ".//a[normalize-space(text())='下一页']"):
        return True
    return False

def scroll_into_view(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)

def main():
    outdir = ensure_outdir()
    driver = create_driver(headless=False)
    try:
        driver.get(URL)

        print("如果需要登录，请在打开的浏览器窗口中完成登录，保持在列表页。")
        print(f"最多等待 {LOGIN_WAIT_SECONDS} 秒检测列表加载...")
        WebDriverWait(driver, LOGIN_WAIT_SECONDS).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, ".list ul li")) > 0
        )
        # 稳定等待
        wait_list_loaded(driver)

        page_no = 1
        rows = read_page_rows(driver)
        save_csv(rows, outdir, page_no)

        while True:
            if is_last_page(driver):
                print("已到最后一页。")
                break

            next_btn = find_next_button(driver)
            if not next_btn:
                print("未找到下一页按钮，结束。")
                break

            try:
                scroll_into_view(driver, next_btn)
                time.sleep(0.2)
                next_btn.click()
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", next_btn)

            # 等待页内容变更：等待上一页首个 li 变为 stale
            try:
                old_first_li = driver.find_elements(By.CSS_SELECTOR, ".list ul li")[0]
                WebDriverWait(driver, PAGELOAD_TIMEOUT).until(EC.staleness_of(old_first_li))
            except Exception:
                pass
            # 再等待新列表出现
            try:
                wait_list_loaded(driver)
            except TimeoutException:
                # 兜底重试一次
                time.sleep(2)
                wait_list_loaded(driver)

            page_no += 1
            rows = read_page_rows(driver)
            save_csv(rows, outdir, page_no)
            time.sleep(0.4)

        print(f"完成。文件目录：{outdir}")

    finally:
        # 如需保留窗口便于检查，可注释下一行
        driver.quit()

if __name__ == "__main__":
    main()
