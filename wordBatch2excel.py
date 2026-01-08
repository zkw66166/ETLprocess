import os
import re
import sys
import shutil
import tempfile
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Optional, List, Tuple

from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from docx import Document  # python-docx

# ----------------------------
# 可选依赖：Word COM 自动修复
# ----------------------------
WORD_AVAILABLE = False
word_com_errmsg = None
try:
    import win32com.client as win32  # pywin32
    WORD_AVAILABLE = True
except Exception as e:
    WORD_AVAILABLE = False
    word_com_errmsg = str(e)

# ----------------------------
# 配置
# ----------------------------
INCLUDE_DOT_DOC = False          # 是否包含 .doc（旧格式）
START_CELL = "A1"                # 写入起始单元格
AUTO_FIT_FIRST_COLUMN = True     # 自动列宽
SHEET_LIMIT: Optional[int] = None  # 每个工作簿最大工作表数

# ----------------------------
# 工具函数
# ----------------------------
def safe_sheet_title(filename: str) -> str:
    name = os.path.splitext(os.path.basename(filename))[0]
    name = re.sub(r'[\[\]\:\*\?\/\\]', "_", name).strip()
    if not name:
        name = "Sheet"
    if len(name) > 31:
        name = name[:31]
    return name

def read_docx_as_text(filepath: str) -> str:
    doc = Document(filepath)
    parts: List[str] = []
    # 段落
    for para in doc.paragraphs:
        parts.append(para.text)
    # 表格转成制表分隔的文本行
    for table in doc.tables:
        for row in table.rows:
            row_text = "\t".join((cell.text or "").replace("\n", " ").strip() for cell in row.cells)
            parts.append(row_text)
    return "\n".join(parts)

def try_repair_with_word(src_path: str) -> Optional[str]:
    """
    使用 Word 自动修复并另存到临时目录，成功返回修复后的 docx 路径；失败返回 None。
    需要 Windows + 已安装 Word + pywin32。
    """
    if not WORD_AVAILABLE:
        return None

    tmp_dir = tempfile.mkdtemp(prefix="docx_repair_")
    dst_path = os.path.join(tmp_dir, os.path.basename(src_path))
    word = None
    try:
        word = win32.Dispatch("Word.Application")
        word.Visible = False
        # Repair=True 触发自动修复
        doc = word.Documents.Open(src_path, ConfirmConversions=False, ReadOnly=True, Repair=True)
        # 16 = wdFormatXMLDocument (.docx)
        doc.SaveAs2(dst_path, FileFormat=16)
        doc.Close(False)
        word.Quit()
        return dst_path
    except Exception:
        # 收尾
        try:
            if word:
                word.Quit()
        except Exception:
            pass
        try:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass
        return None

def write_text_to_sheet(ws: Worksheet, text: str, start_cell: str = "A1"):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n") if text else [""]

    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
    col_letters, row_idx = coordinate_from_string(start_cell)
    col_idx = column_index_from_string(col_letters)

    max_len = 0
    for i, line in enumerate(lines, start=row_idx):
        ws.cell(row=i, column=col_idx, value=line)
        if len(line) > max_len:
            max_len = len(line)

    target_column_letter = get_column_letter(col_idx)
    for row in ws.iter_rows(min_row=row_idx, max_row=row_idx + len(lines) - 1,
                            min_col=col_idx, max_col=col_idx):
        for cell in row:
            # 使用新的 Alignment 对象以兼容不同 openpyxl 版本
            from openpyxl.styles import Alignment
            cell.alignment = Alignment(wrap_text=True)

    if AUTO_FIT_FIRST_COLUMN:
        approx_width = min(120, max(15, int(max_len * 1.4)))
        ws.column_dimensions[target_column_letter].width = approx_width

def collect_word_files_in_dir(directory: str) -> List[str]:
    exts = [".docx"]
    if INCLUDE_DOT_DOC:
        exts.append(".doc")
    files: List[str] = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            _, ext = os.path.splitext(name)
            if ext.lower() in exts:
                files.append(path)
    files.sort(key=lambda p: os.path.basename(p).lower())
    return files

def build_workbook_for_directory(directory: str) -> Optional[str]:
    """
    为指定目录生成工作簿。若没有可处理内容，返回 None。
    """
    word_files = collect_word_files_in_dir(directory)
    effective_files = [p for p in word_files if p.lower().endswith(".docx")]
    if not effective_files:
        return None

    wb = Workbook()
    default_ws = wb.active
    default_ws.title = "TEMP"

    if SHEET_LIMIT is not None and len(effective_files) > SHEET_LIMIT:
        messagebox.showwarning(
            "工作表过多",
            f"目录：{directory}\n包含 {len(effective_files)} 个 Word 文件，超过上限 {SHEET_LIMIT}。将仅处理前 {SHEET_LIMIT} 个。"
        )
        effective_files = effective_files[:SHEET_LIMIT]

    skipped: List[Tuple[str, str]] = []
    created = 0

    for path in effective_files:
        text: Optional[str] = None
        # 先用 python-docx 直接读
        try:
            text = read_docx_as_text(path)
        except Exception as e1:
            # 尝试用 Word 修复后再读
            repaired = try_repair_with_word(path)
            if repaired:
                try:
                    text = read_docx_as_text(repaired)
                except Exception as e2:
                    skipped.append((os.path.basename(path), f"修复后仍失败：{e2}"))
            else:
                if WORD_AVAILABLE:
                    skipped.append((os.path.basename(path), f"Word 修复失败：{e1}"))
                else:
                    skipped.append((os.path.basename(path), f"解析失败，且系统 Word/COM 不可用：{e1}"))

        if text is None:
            continue

        title = safe_sheet_title(os.path.basename(path))
        original_title = title
        suffix = 1
        while title in wb.sheetnames:
            base = original_title
            tail = f"_{suffix}"
            if len(base) + len(tail) > 31:
                base = base[:31 - len(tail)]
            title = base + tail
            suffix += 1

        ws = wb.create_sheet(title=title)
        write_text_to_sheet(ws, text, START_CELL)
        created += 1

    if created > 0:
        if "TEMP" in wb.sheetnames and len(wb.sheetnames) > 1:
            wb.remove(wb["TEMP"])
    else:
        # 没有任何成功内容，不保存空文件
        return None

    folder_name = os.path.basename(os.path.abspath(directory))
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    xlsx_name = f"{folder_name}_{timestamp}.xlsx"
    save_path = os.path.join(directory, xlsx_name)
    wb.save(save_path)

    if skipped:
        info = "\n".join(f"- {name}: {reason}" for name, reason in skipped)
        messagebox.showwarning("部分文件未处理", f"目录：{directory}\n以下文件未被处理：\n{info}")

    return save_path

def main():
    root = tk.Tk()
    root.withdraw()
    root.update()

    base_dir = filedialog.askdirectory(title="请选择根文件夹（该文件夹本身与其直接子文件夹将各生成一个工作簿）")
    if not base_dir:
        messagebox.showinfo("已取消", "未选择文件夹。")
        return

    targets = [base_dir]
    try:
        for name in os.listdir(base_dir):
            path = os.path.join(base_dir, name)
            if os.path.isdir(path):
                targets.append(path)
    except Exception as e:
        messagebox.showerror("读取目录失败", f"无法遍历目录：{base_dir}\n错误：{e}")
        return

    results: List[str] = []
    for d in targets:
        try:
            saved = build_workbook_for_directory(d)
            if saved:
                results.append(saved)
        except Exception as e:
            messagebox.showerror("处理失败", f"目录：{d}\n错误：{e}")

    if results:
        msg = "已生成以下工作簿：\n" + "\n".join(results)
        messagebox.showinfo("完成", msg)
        print(msg)
    else:
        suffix = ""
        if not WORD_AVAILABLE and word_com_errmsg:
            suffix = f"\n提示：未启用 Word 自动修复功能（pywin32/COM 不可用：{word_com_errmsg}）。"
        messagebox.showinfo("完成", "未发现可处理的 Word 文件（.docx），或所有文件解析失败。" + suffix)

if __name__ == "__main__":
    try:
        main()
    except ImportError as ie:
        sys.stderr.write(
            "缺少依赖，请先安装：\n"
            "  pip install python-docx openpyxl\n"
            "如启用自动修复功能，还需：\n"
            "  pip install pywin32（且系统需安装 Microsoft Word）\n"
        )
        raise
