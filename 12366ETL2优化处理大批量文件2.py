import os
import sys
import re
import datetime
from typing import List, Tuple, Optional, Iterator
import tkinter as tk
from tkinter import filedialog
from openpyxl import Workbook
from rich.progress import track
from rich.console import Console

console = Console()

GREETING_PREFIX = "您好"
RECOMMEND_HINT_LINE_PAT = re.compile(r'^我为您推荐的咨询问题如下[:：]\s*$', re.U)
ANCHOR_YIJU = re.compile(r'^\s*依据\s*$', re.U)
ANCHOR_TUIJIAN = re.compile(r'^\s*推荐问题\s*$', re.U)
SEND_LAST_LINE = re.compile(r'^\s*发送\s*$', re.U)
STRIP_EMPTY_LINES_WHEN_JOIN = False

def iter_txt_files(root: str) -> Iterator[str]:
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.lower().endswith('.txt'):
                yield os.path.join(dirpath, fn)

def read_lines_stream(path: str) -> Iterator[str]:
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore') as f:
            for line in f:
                yield line.rstrip('\r\n')
    except UnicodeDecodeError:
        with open(path, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                yield line.rstrip('\r\n')

def file_matches_kb_features(path: str) -> bool:
    greet_on_1_2_3 = False
    for idx, line in enumerate(read_lines_stream(path), start=1):
        s = line.strip()
        if idx <= 3 and s.startswith(GREETING_PREFIX):
            greet_on_1_2_3 = True
        if RECOMMEND_HINT_LINE_PAT.match(s):
            return False
    return greet_on_1_2_3

def extract_fields_from_file(path: str) -> Optional[Tuple[str, str, str, str]]:
    lines = list(read_lines_stream(path))
    if not lines:
        return None
    if len(lines) >= 1 and SEND_LAST_LINE.match(lines[-1]):
        lines = lines[:-1]
    greet_idx = None
    for i in range(min(3, len(lines))):
        if lines[i].strip().startswith(GREETING_PREFIX):
            greet_idx = i
            break
    if greet_idx is None:
        return None
    q_idx = greet_idx + 1
    if q_idx >= len(lines):
        return None
    question_line = lines[q_idx].strip()
    if q_idx + 1 < len(lines) and lines[q_idx + 1].strip() == question_line:
        answer_start = q_idx + 2
    else:
        answer_start = q_idx + 1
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
    if yiju_idx is not None:
        answer_end = yiju_idx - 1
    else:
        answer_end = (tuijian_idx - 1) if tuijian_idx is not None else (len(lines) - 1)
    answer_lines = lines[answer_start:answer_end + 1] if answer_end >= answer_start else []
    yiju_lines: List[str] = []
    if yiju_idx is not None:
        yiju_start = yiju_idx + 1
        yiju_end = (tuijian_idx - 1) if tuijian_idx is not None else (len(lines) - 1)
        yiju_lines = lines[yiju_start:yiju_end + 1] if yiju_end >= yiju_start else []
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
    return (question_line, join_lines(answer_lines), join_lines(yiju_lines), join_lines(tuijian_lines))

def write_to_excel(rows: List[Tuple[str, str, str, str]], out_path: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "问答列表"
    ws.append(["编号", "问题", "答复", "依据", "推荐问题"])
    for idx, (q, a, y, t) in enumerate(rows, start=1):
        ws.append([idx, q, a, y, t])
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 50
    ws.column_dimensions['C'].width = 70
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 50
    wb.save(out_path)

def choose_directory() -> str:
    root = tk.Tk()
    root.attributes("-topmost", True)
    root.update()
    directory = filedialog.askdirectory(title="请选择包含 txt 知识库文件的根目录")
    root.destroy()
    return directory

def main():
    directory = choose_directory()
    if not directory:
        console.print("[yellow]未选择目录，已退出。[/yellow]")
        return

    all_txt_files = list(iter_txt_files(directory))
    console.print(f"共发现 {len(all_txt_files)} 个 .txt 文件，开始筛选…")

    kb_files = []
    for path in track(all_txt_files, description="筛选知识库文件"):
        try:
            if file_matches_kb_features(path):
                kb_files.append(path)
        except Exception as e:
            console.print(f"[red][筛选跳过][/red] {path}: {e}")

    console.print(f"符合知识库特征的文件：{len(kb_files)} 个，开始提取…")

    rows: List[Tuple[str, str, str, str]] = []
    for path in track(kb_files, description="提取内容"):
        try:
            res = extract_fields_from_file(path)
            if res is None:
                continue
            rows.append(res)
        except Exception as e:
            console.print(f"[red][提取跳过][/red] {path}: {e}")

    if not rows:
        console.print("[yellow]未提取到有效数据。[/yellow]")
        return

    ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    out_path = os.path.join(directory, f"12366问答列表{ts}.xlsx")
    write_to_excel(rows, out_path)
    console.print(f"[green]完成！输出：{out_path}，共 {len(rows)} 条。[/green]")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        console.print(f"[bold red][致命错误][/bold red] {e}")
        sys.exit(1)
