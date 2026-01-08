import os
import re
import sys
import datetime
from typing import List, Tuple, Optional, Iterator
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from openpyxl import Workbook
import subprocess

# =========================
# 规则配置与正则
# =========================
# 1) 整行“依据”用于第一步判定
ANCHOR_YIJU = re.compile(r'^\s*依据\s*$', re.U)

# 2) 第二步的排除性提示语（整行匹配，允许中英文冒号/问号）
RECOMMEND_HINT_LINE_PAT = re.compile(r'^\s*我为您推荐的咨询问题如下[:：]\s*$', re.U)
ASK_HINT_LINE_PAT = re.compile(r'^\s*请问您是否想咨询以下问题[？?]\s*$', re.U)

# Excel 拼接时是否去掉空行（保持原样，False）
STRIP_EMPTY_LINES_WHEN_JOIN = False

# =========================
# 文件遍历与读取
# =========================
def iter_txt_files(root: str) -> Iterator[str]:
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.lower().endswith('.txt'):
                yield os.path.join(dirpath, fn)

def read_lines_stream(path: str) -> Iterator[str]:
    """
    逐行读取文本。优先 utf-8-sig，失败则回退 gbk。忽略非法字符，避免因编码报错中断。
    """
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore') as f:
            for line in f:
                yield line.rstrip('\r\n')
    except UnicodeDecodeError:
        with open(path, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                yield line.rstrip('\r\n')

# =========================
# 知识库文件判定（两步规则）
# =========================
def file_matches_kb_features(path: str) -> bool:
    """
    两步判定是否为知识库文件：
    第一步：若文件中出现“整行的 依据”，立即判定为知识库文件。
    第二步：若未出现“依据”，则检查是否存在以下任一整行提示语：
          - “我为您推荐的咨询问题如下:”（冒号中/英文）
          - “请问您是否想咨询以下问题？”（问号中/英文）
        若两者都不存在，则也判定为知识库文件；否则不是。
    """
    has_recommend_hint = False
    has_ask_hint = False

    for line in read_lines_stream(path):
        s = line.strip()
        # 第一步：出现整行“依据”，直接为知识库文件
        if ANCHOR_YIJU.match(s):
            return True
        # 第二步记录：若无“依据”，最后用
        if not has_recommend_hint and RECOMMEND_HINT_LINE_PAT.match(s):
            has_recommend_hint = True
        if not has_ask_hint and ASK_HINT_LINE_PAT.match(s):
            has_ask_hint = True

    # 未出现“依据”时，两个提示语都不存在 => 也是知识库文件
    if not has_recommend_hint and not has_ask_hint:
        return True
    return False

# =========================
# 内容抽取逻辑
# =========================
SEND_LAST_LINE = re.compile(r'^\s*发送\s*$', re.U)

def extract_fields_from_file(path: str) -> Optional[Tuple[str, str, str, str]]:
    """
    提取 (问题, 答复, 依据, 推荐问题)
    规则：
    - 末行如是“发送”，剔除。
    - 问题：在“您好”问候后的下一行；若下一行与之重复，跳过重复。
    - 答复：从问题之后，直到首个“依据”整行的前一行；如没有“依据”，则到“推荐问题”或文件末尾。
    - 依据：首个“依据”之后直到“推荐问题”前。
    - 推荐问题：首个“推荐问题”之后直到文件末尾（若末尾“发送”已剔除）。
    """
    lines = list(read_lines_stream(path))
    if not lines:
        return None

    # 去除末尾“发送”
    if SEND_LAST_LINE.match(lines[-1]):
        lines = lines[:-1]

    GREETING_PREFIX = "您好"
    greet_idx = None
    for i in range(min(3, len(lines))):
        if lines[i].strip().startswith(GREETING_PREFIX):
            greet_idx = i
            break

    if greet_idx is None:
        question_line = ""
        answer_lines = []
        yiju_lines = []
        tuijian_lines = []
    else:
        q_idx = greet_idx + 1
        if q_idx >= len(lines):
            return None
        question_line = lines[q_idx].strip()
        # 跳过重复问题
        if q_idx + 1 < len(lines) and lines[q_idx + 1].strip() == question_line:
            answer_start = q_idx + 2
        else:
            answer_start = q_idx + 1

        # 定位“依据”“推荐问题”
        ANCHOR_TUIJIAN = re.compile(r'^\s*推荐问题\s*$', re.U)
        yiju_idx = None
        tuijian_idx = None
        for i in range(answer_start, len(lines)):
            s = lines[i].strip()
            if yiju_idx is None and ANCHOR_YIJU.match(s):
                yiju_idx = i
            if tuijian_idx is None and ANCHOR_TUIJIAN.match(s):
                tuijian_idx = i
            if yiju_idx is not None and tuijian_idx is not None:
                break

        # 答复范围
        if yiju_idx is not None:
            answer_end = yiju_idx - 1
        else:
            answer_end = (tuijian_idx - 1) if tuijian_idx is not None else (len(lines) - 1)
        answer_lines = lines[answer_start:answer_end + 1] if answer_end >= answer_start else []

        # 依据范围
        yiju_lines: List[str] = []
        if yiju_idx is not None:
            yiju_start = yiju_idx + 1
            yiju_end = (tuijian_idx - 1) if tuijian_idx is not None else (len(lines) - 1)
            yiju_lines = lines[yiju_start:yiju_end + 1] if yiju_end >= yiju_start else []

        # 推荐问题范围
        tuijian_lines: List[str] = []
        if tuijian_idx is not None:
            tuijian_start = tuijian_idx + 1
            tuijian_end = len(lines) - 1
            tuijian_lines = lines[tuijian_start:tuijian_end + 1] if tuijian_end >= tuijian_start else []

    def join_lines(ls: List[str]) -> str:
        if not ls:
            return ""
        if STRIP_EMPTY_LINES_WHEN_JOIN:
            ls = [s for s in ls if s.strip() != ""]
        return "\n".join(ls).strip()

    return (
        question_line.strip() if 'question_line' in locals() and question_line else "",
        join_lines(answer_lines),
        join_lines(yiju_lines),
        join_lines(tuijian_lines)
    )

# =========================
# 写出 Excel（增加“源文件名”“文件所在目录”）
# =========================
def write_to_excel(rows: List[Tuple[str, str, str, str, str, str]], out_path: str) -> None:
    """
    rows: [(问题, 答复, 依据, 推荐问题, 源文件名, 文件所在目录), ...]
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "问答列表"
    ws.append(["编号", "问题", "答复", "依据", "推荐问题", "源文件名", "文件所在目录"])
    for idx, (q, a, y, t, fname, fdir) in enumerate(rows, start=1):
        ws.append([idx, q, a, y, t, fname, fdir])

    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 50
    ws.column_dimensions['C'].width = 70
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 50
    ws.column_dimensions['F'].width = 36
    ws.column_dimensions['G'].width = 60
    wb.save(out_path)

# =========================
# GUI 应用（带进度条，单线程分批处理）
# =========================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("12366 知识库抽取工具")
        self.geometry("640x280")
        self.resizable(False, False)

        # 顶部：目录选择
        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", padx=12, pady=8)
        ttk.Label(frm_top, text="根目录:").pack(side="left")
        self.dir_var = tk.StringVar()
        self.dir_entry = ttk.Entry(frm_top, textvariable=self.dir_var, width=62)
        self.dir_entry.pack(side="left", padx=6)
        ttk.Button(frm_top, text="选择...", command=self.choose_dir).pack(side="left")

        # 阶段与进度
        self.stage_var = tk.StringVar(value="准备就绪")
        ttk.Label(self, textvariable=self.stage_var).pack(anchor="w", padx=12, pady=(6,2))

        frm_prog = ttk.Frame(self)
        frm_prog.pack(fill="x", padx=12)
        self.pb = ttk.Progressbar(frm_prog, orient="horizontal", mode="determinate", length=560)
        self.pb.pack(side="left", fill="x", expand=True)
        self.percent_var = tk.StringVar(value="0%")
        ttk.Label(frm_prog, textvariable=self.percent_var, width=6, anchor="e").pack(side="left", padx=(6,0))

        self.stat_var = tk.StringVar(value="未开始")
        ttk.Label(self, textvariable=self.stat_var).pack(anchor="w", padx=12, pady=(4,8))

        # 操作按钮
        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", padx=12, pady=8)
        self.btn_start = ttk.Button(frm_btn, text="开始处理", command=self.start_process)
        self.btn_start.pack(side="left")
        self.btn_cancel = ttk.Button(frm_btn, text="取消", command=self.cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=8)
        self.btn_open = ttk.Button(frm_btn, text="打开输出文件夹", command=self.open_output_dir, state="disabled")
        self.btn_open.pack(side="right")

        # 状态
        self.cancelled = False
        self.all_txt_files: List[str] = []
        self.kb_files: List[str] = []
        # rows 现在包含 6 个字段：(问题, 答复, 依据, 推荐问题, 源文件名, 文件所在目录)
        self.rows: List[Tuple[str, str, str, str, str, str]] = []
        self.output_path: Optional[str] = None

        # 分批大小，避免 UI 卡顿（可按需调整）
        self.batch_size = 50

    def choose_dir(self):
        directory = filedialog.askdirectory(title="请选择包含 txt 知识库文件的根目录")
        if directory:
            self.dir_var.set(directory)

    def set_progress(self, current: int, total: int):
        total = max(total, 1)
        self.pb["maximum"] = total
        self.pb["value"] = current
        percent = int(current * 100 / total)
        self.percent_var.set(f"{percent}%")

    def cancel(self):
        self.cancelled = True
        self.stage_var.set("取消中…")

    def open_output_dir(self):
        if self.output_path:
            folder = os.path.dirname(self.output_path)
            try:
                if sys.platform.startswith("win"):
                    os.startfile(folder)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件夹：{e}")

    def start_process(self):
        directory = self.dir_var.get().strip()
        if not directory:
            messagebox.showwarning("提示", "请先选择根目录。")
            return
        if not os.path.isdir(directory):
            messagebox.showerror("错误", "选择的路径不存在或不可用。")
            return

        # 初始化
        self.cancelled = False
        self.btn_start.config(state="disabled")
        self.btn_cancel.config(state="normal")
        self.btn_open.config(state="disabled")
        self.rows.clear()
        self.kb_files.clear()
        self.output_path = None
        self.set_progress(0, 1)
        self.stat_var.set("未开始")
        self.stage_var.set("扫描 .txt 文件…")

        # 扫描所有 txt
        self.all_txt_files = list(iter_txt_files(directory))
        total = len(self.all_txt_files)
        self.set_progress(0, total)
        self.stat_var.set(f"发现 {total} 个 .txt 文件")
        self.after(50, self.phase_filter_step, 0)

    # 阶段一：筛选知识库文件（按两步规则）
    def phase_filter_step(self, idx_start: int):
        if self.cancelled:
            self.finish(cancelled=True)
            return
        total = len(self.all_txt_files)
        if idx_start == 0:
            self.stage_var.set("筛选知识库文件…")
        idx_end = min(idx_start + self.batch_size, total)
        for i in range(idx_start, idx_end):
            path = self.all_txt_files[i]
            try:
                if file_matches_kb_features(path):
                    self.kb_files.append(path)
            except Exception:
                pass
        self.set_progress(idx_end, total)
        self.stat_var.set(f"筛选进度：{idx_end}/{total}，已匹配 {len(self.kb_files)} 个")
        if idx_end >= total:
            # 进入提取阶段
            self.set_progress(0, max(1, len(self.kb_files)))
            self.stage_var.set("提取内容…")
            self.after(50, self.phase_extract_step, 0)
        else:
            self.after(1, self.phase_filter_step, idx_end)

    # 阶段二：提取字段（并附加源文件名与目录）
    def phase_extract_step(self, idx_start: int):
        if self.cancelled:
            self.finish(cancelled=True)
            return
        total = len(self.kb_files)
        if total == 0:
            self.finish(cancelled=False)
            return
        idx_end = min(idx_start + self.batch_size, total)
        for i in range(idx_start, idx_end):
            path = self.kb_files[i]
            try:
                res = extract_fields_from_file(path)
                if res is not None:
                    question, answer, yiju, tuijian = res
                    fname = os.path.basename(path)
                    fdir = os.path.dirname(path)
                    self.rows.append((question, answer, yiju, tuijian, fname, fdir))
            except Exception:
                pass
        self.set_progress(idx_end, total)
        self.stat_var.set(f"提取进度：{idx_end}/{total}，已获得 {len(self.rows)} 条")
        if idx_end >= total:
            self.after(50, self.write_output)
        else:
            self.after(1, self.phase_extract_step, idx_end)

    def write_output(self):
        if not self.rows:
            self.stage_var.set("完成")
            self.stat_var.set("未提取到有效数据。")
            self.finish(cancelled=False)
            return
        directory = self.dir_var.get().strip()
        ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        out_path = os.path.join(directory, f"12366问答列表{ts}.xlsx")
        try:
            write_to_excel(self.rows, out_path)
            self.output_path = out_path
            self.stage_var.set("完成")
            self.stat_var.set(f"输出：{out_path}，共 {len(self.rows)} 条。")
        except Exception as e:
            messagebox.showerror("错误", f"写入 Excel 失败：{e}")
        finally:
            self.finish(cancelled=False)

    def finish(self, cancelled: bool):
        if cancelled:
            self.stage_var.set("已取消")
            self.stat_var.set("任务已取消。")
        self.btn_start.config(state="normal")
        self.btn_cancel.config(state="disabled")
        self.btn_open.config(state="normal" if self.output_path else "disabled")
        # 设置为 100%
        self.set_progress(self.pb["maximum"], self.pb["maximum"])

# =========================
# 入口
# =========================
def main():
    app = App()
    app.mainloop()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[致命错误] {e}", file=sys.stderr)
        sys.exit(1)
