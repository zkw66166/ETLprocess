import os
import sys
import time
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox

# 键鼠与窗口
# pip install pyautogui pygetwindow pillow pywinauto
import pyautogui as pag
pag.FAILSAFE = True
pag.PAUSE = 0.06

try:
    import pygetwindow as gw
except Exception:
    gw = None

# pywinauto 用于更稳健地处理“Word 激活”弹窗
try:
    from pywinauto import Desktop
except Exception:
    Desktop = None

# ----------------- 配置项 -----------------
CHECK_DOCX_MAGIC = True  # 是否进行 ZIP 魔数快速校验（建议开启）
OPEN_TIMEOUT_SEC = 30    # 等待 Word 窗口出现的超时
AFTER_SAVE_PAUSE = 1.2   # 另存为后等待保存完成的时间
# ------------------------------------------

def pick_folder():
    root = tk.Tk()
    root.withdraw()
    folder = filedialog.askdirectory(title="选择包含 .docx 文件的文件夹")
    root.destroy()
    return folder

def ask_include_subdirs():
    root = tk.Tk()
    root.withdraw()
    res = messagebox.askyesno("是否包含子文件夹", "是否递归处理子文件夹中的 .docx 文件？")
    root.destroy()
    return res

def is_real_docx(path):
    """
    快速判断是否为真实 .docx：
    - 扩展名 .docx
    - 非临时文件(~$ 开头)
    - 非快捷方式 .lnk
    - 可选：魔数 PK\x03\x04
    """
    name = os.path.basename(path)
    if not name.lower().endswith(".docx"):
        return False
    if name.startswith("~$"):
        return False
    if name.lower().endswith(".lnk"):
        return False
    if not os.path.isfile(path):
        return False
    if CHECK_DOCX_MAGIC:
        try:
            with open(path, "rb") as f:
                head = f.read(4)
                if head != b"PK\x03\x04":
                    return False
        except Exception:
            return False
    return True

def list_targets(folder, recursive):
    total_files = 0
    non_docx = 0
    docx = []
    if recursive:
        for r, _, files in os.walk(folder):
            for f in files:
                p = os.path.join(r, f)
                if not os.path.isfile(p):
                    continue
                total_files += 1
                if is_real_docx(p):
                    docx.append(p)
                else:
                    non_docx += 1
    else:
        for f in os.listdir(folder):
            p = os.path.join(folder, f)
            if not os.path.isfile(p):
                continue
            total_files += 1
            if is_real_docx(p):
                docx.append(p)
            else:
                non_docx += 1
    return docx, total_files, non_docx

def wait_for_word_window(expected_title_part=None, timeout=OPEN_TIMEOUT_SEC):
    """
    等待 Word 文档窗口出现并激活；找不到返回 None。
    expected_title_part: 期望标题包含的片段（通常文件名不含扩展名）。
    """
    if not gw:
        time.sleep(2.0)  # 退化等待
        return None

    start = time.time()
    while time.time() - start < timeout:
        try:
            titles = gw.getAllTitles()
            candidates = []
            for t in titles:
                if not t or not t.strip():
                    continue
                tl = t.lower()
                # Word 窗口特征
                if "word" in tl or tl.endswith(".docx") or tl.endswith(".doc"):
                    if expected_title_part:
                        if expected_title_part.lower() in tl:
                            candidates.append(t)
                    else:
                        candidates.append(t)
            if candidates:
                win = gw.getWindowsWithTitle(candidates[0])[0]
                try:
                    win.activate()
                except Exception:
                    pass
                time.sleep(0.5)
                return win
        except Exception:
            pass
        time.sleep(0.5)
    return None

def close_word_activation_dialogs(max_passes=2):
    """
    尝试关闭 Word 的激活/许可/登录类弹窗。
    仅用于清障，不做复杂重试；失败也不影响主流程。
    """
    titles = [
        "Microsoft Office 激活向导",
        "激活 Office",
        "Microsoft Office Activation Wizard",
        "Office Activation",
        "登录以设置 Office",
        "需要激活",
        "产品未激活",
        "我们注意到您正在使用未获得许可的 Office",
        "Word",
    ]
    close_texts = ["关闭", "关闭(C)", "关闭(&C)", "Close", "以后再说", "稍后", "稍后再说", "Not now", "Later"]

    for _ in range(max_passes):
        handled = False
        try:
            if Desktop:
                desk = Desktop(backend="uia")
                for w in desk.windows():
                    try:
                        wt = (w.window_text() or "").strip()
                    except Exception:
                        wt = ""
                    matched = any(key and key.lower() in wt.lower() for key in titles)
                    if not matched:
                        continue
                    # 尝试点击常见“关闭/稍后”按钮
                    for label in close_texts:
                        try:
                            btn = w.child_window(best_match=label)
                            if btn.exists():
                                btn.click_input()
                                time.sleep(0.4)
                                handled = True
                                break
                        except Exception:
                            pass
                    if not handled:
                        try:
                            w.set_focus()
                            pag.press("esc")
                            time.sleep(0.2)
                            pag.hotkey("alt", "f4")
                            time.sleep(0.2)
                            handled = True
                        except Exception:
                            pass
        except Exception:
            pass
        # 额外兜底，对前台发 ESC/Alt+F4
        if not handled:
            try:
                pag.press("esc")
                time.sleep(0.2)
                pag.hotkey("alt", "f4")
                time.sleep(0.2)
            except Exception:
                pass
        time.sleep(0.3)

def press_save_as_dialog():
    # 打开另存为对话框：F12
    pag.press("f12")

def save_as_doc_by_fullpath(dst_fullpath):
    """
    在另存为对话框中，直接在“文件名”框输入完整目标路径（含 .doc），回车。
    """
    time.sleep(0.8)  # 等待对话框出现
    pag.hotkey("ctrl", "a")
    pag.typewrite(dst_fullpath, interval=0.01)
    pag.press("enter")

def confirm_overwrite_if_needed():
    """
    覆盖确认：快速发送 Enter / Alt+Y / Y / Left+Enter。
    不做多轮重试。
    """
    time.sleep(0.5)
    try:
        pag.press("enter"); time.sleep(0.15)
        pag.hotkey("alt", "y"); time.sleep(0.15)
        pag.press("y"); time.sleep(0.15)
        pag.press("left"); time.sleep(0.1)
        pag.press("enter"); time.sleep(0.15)
    except Exception:
        pass

def close_current_document_without_saving():
    # 关闭文档，不做复杂交互，快速尝试几种常见按键
    try:
        pag.hotkey("ctrl", "w")
        time.sleep(0.35)
        # 遇到“是否保存更改”：尝试“不保存”
        for seq in [("n",), ("enter",), ("alt","n"), ("alt","d")]:
            if len(seq) == 1:
                pag.press(seq[0])
            else:
                pag.hotkey(*seq)
            time.sleep(0.15)
    except Exception:
        pass

def open_with_word(filepath):
    # 使用系统关联打开
    os.startfile(filepath)

def convert_one(src_path):
    """
    单文件处理：
    - 开启 Word 打开文件
    - 关闭激活弹窗（轻量）
    - 等待窗口；若超时或失败 -> 直接返回失败，不做其他方法
    - F12 -> 输入完整 .doc 目标 -> 覆盖确认 -> 关闭文档
    返回 (True, None) 或 (False, 错误)
    """
    try:
        open_with_word(src_path)

        base = os.path.basename(src_path)
        name_wo_ext, _ = os.path.splitext(base)

        # 简单清障
        close_word_activation_dialogs(max_passes=1)

        # 等待文档窗口
        win = wait_for_word_window(expected_title_part=name_wo_ext, timeout=OPEN_TIMEOUT_SEC)
        if not win:
            # 无法确认打开成功，直接跳过
            return False, "未检测到文档窗口（可能无法打开）"

        # 打开另存为
        press_save_as_dialog()
        time.sleep(0.8)

        # 目标 .doc 路径（同目录同名）
        dst_path = os.path.splitext(src_path)[0] + ".doc"

        # 在对话框输入完整路径保存
        save_as_doc_by_fullpath(dst_path)

        # 覆盖确认（若存在）
        confirm_overwrite_if_needed()

        # 等待保存完成
        time.sleep(AFTER_SAVE_PAUSE)

        # 关闭当前文档（不保存更改）
        close_current_document_without_saving()
        time.sleep(0.4)

        return True, None
    except Exception as e:
        # 出错时尽量关闭当前文档，避免堆积；不进行其他尝试
        try:
            close_current_document_without_saving()
        except Exception:
            pass
        return False, f"{type(e).__name__}: {e}"

def main():
    if os.name != "nt":
        messagebox.showerror("仅支持 Windows", "本脚本仅支持 Windows。")
        return

    folder = pick_folder()
    if not folder:
        return
    recursive = ask_include_subdirs()

    targets, total_files, non_docx_files = list_targets(folder, recursive)
    docx_count = len(targets)

    if docx_count == 0:
        messagebox.showinfo("无可处理文件", "未找到可用的 .docx 文件。")
        return

    # 将鼠标移到右下角，避免误触
    try:
        sw, sh = pag.size()
        pag.moveTo(sw - 5, sh - 5, duration=0.2)
    except Exception:
        pass

    messagebox.showinfo(
        "准备开始",
        "开始批量处理：仅处理可打开的 .docx。\n"
        "若某文档无法打开，将直接跳过。\n"
        "过程中请勿使用键盘和鼠标。如需紧急停止，将鼠标移到屏幕左上角。"
    )

    success = 0
    fail = 0
    errors = []

    for i, src in enumerate(targets, 1):
        ok, err = convert_one(src)
        if ok:
            success += 1
        else:
            fail += 1
            errors.append(f"[{i}/{docx_count}] 跳过 {src}\n  -> {err}")

    summary = (
        f"处理完成！\n\n"
        f"目录：{folder}\n"
        f"是否包含子文件夹：{'是' if recursive else '否'}\n\n"
        f"统计：\n"
        f"- 总文件数：{total_files}\n"
        f"- 识别的 .docx：{docx_count}\n"
        f"- 成功转换：{success}\n"
        f"- 跳过/失败：{fail}\n"
        f"- 非 .docx 或无效文件：{non_docx_files}\n"
    )

    if errors:
        summary += "\n跳过明细（前十条）：\n" + "\n".join(errors[:10])
        if len(errors) > 10:
            summary += f"\n... 共 {len(errors)} 条被跳过。"

    print(summary)
    messagebox.showinfo("批量转换结果", summary)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(1)
    except Exception:
        err = traceback.format_exc()
        print(err)
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("运行错误", err)
            root.destroy()
        except Exception:
            pass
        sys.exit(1)
