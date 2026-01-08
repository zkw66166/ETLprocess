import os
import sys
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox
from datetime import datetime

# 可选：进度条显示（简单文本进度）
# 需安装 python-docx: pip install python-docx
try:
    from docx import Document
except ImportError:
    Document = None

# -------- 配置与工具函数 --------

START_MARK = "字体：【大】【中】【小】"
END_MARK = "扫一扫在手机打开当前页"

TAIL_LINES = ["【打印】", "【下载】", "纠错或建议"]

# 规范化函数：用于比较匹配用，不改变最终输出文本
def normalize(s: str) -> str:
    if s is None:
        return ""
    # 替换常见不可见空白为普通空格
    s = s.replace("\u00A0", " ")  # 不间断空格
    s = s.replace("\u3000", " ")  # 全角空格
    s = s.replace("\u200b", "")   # 零宽空白
    # 去两端空白并压缩中间多空格
    s = s.strip()
    s = re.sub(r"\s+", " ", s)
    return s

def line_equals(line: str, target: str) -> bool:
    return normalize(line) == normalize(target)

def contains_start(line: str) -> bool:
    return normalize(line).find(normalize(START_MARK)) != -1

def contains_end(line: str) -> bool:
    return normalize(line).find(normalize(END_MARK)) != -1

def ensure_docx_available():
    if Document is None:
        messagebox.showerror(
            "缺少依赖",
            "未检测到 python-docx 库。\n请先运行：\n\npip install python-docx"
        )
        sys.exit(1)

# -------- 处理 TXT --------

def process_txt_file(src_path: str, dst_path: str) -> dict:
    with open(src_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    changed = False

    # 删除块1：从包含 START_MARK 的行开始，到包含 END_MARK 的行止（包含两端）
    out_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if contains_start(line):
            # 进入丢弃模式，直到遇到 END_MARK（包含）
            changed = True
            j = i
            found_end = False
            while j < len(lines):
                if contains_end(lines[j]):
                    found_end = True
                    j += 1  # 丢弃到包含 END_MARK 的这一行
                    break
                j += 1
            # 若未找到 END_MARK，则从 i 到末尾都丢弃
            i = j
            continue
        else:
            out_lines.append(line)
            i += 1

    # 删除块2：末尾三行完全匹配
    # 先去掉末尾可能存在的空行用于判断，但不影响保留文本格式
    # 我们仅在完全匹配时删除这三行（保留其他空行原样）
    def strip_trailing_newlines(arr):
        k = len(arr)
        while k > 0 and normalize(arr[k-1]) == "":
            k -= 1
        return k

    k = strip_trailing_newlines(out_lines)
    # 检查末尾三行（不含末尾空行）
    if k >= 3:
        l1 = out_lines[k-3]
        l2 = out_lines[k-2]
        l3 = out_lines[k-1]
        if line_equals(l1, TAIL_LINES[0]) and line_equals(l2, TAIL_LINES[1]) and line_equals(l3, TAIL_LINES[2]):
            changed = True
            # 删除末尾三行
            del out_lines[k-3:k]

    # 写出文件
    with open(dst_path, "w", encoding="utf-8", errors="ignore") as f:
        f.writelines(out_lines)

    return {"changed": changed, "removed_block1": True, "removed_block2": True}

# -------- 处理 DOCX --------

def docx_to_paragraph_texts(doc):
    # 返回段落文本列表（保留顺序）
    return [p.text for p in doc.paragraphs]

def process_docx_file(src_path: str, dst_path: str) -> dict:
    ensure_docx_available()
    doc = Document(src_path)
    paras = doc.paragraphs

    # 我们通过索引范围删除段落
    # 块1：找到第一个包含 START_MARK 的段落起点，从该段落起，直到第一个包含 END_MARK 的段落为止，全部删除
    start_idx = -1
    end_idx = -1
    for idx, p in enumerate(paras):
        if start_idx == -1 and contains_start(p.text):
            start_idx = idx
        if start_idx != -1 and contains_end(p.text):
            end_idx = idx
            break

    removed_block1 = False
    if start_idx != -1:
        # 如果找到了起点，但没找到终点，则删除从起点到文末
        if end_idx == -1:
            end_idx = len(paras) - 1
        # 从后往前删除，避免索引移动问题
        for i in range(end_idx, start_idx - 1, -1):
            p = paras[i]._element
            p.getparent().remove(p)
        removed_block1 = True

    # 块2：末尾三行严格匹配
    # 重新读取当前段落列表
    paras = doc.paragraphs
    n = len(paras)
    removed_block2 = False
    if n >= 3:
        t1 = paras[-3].text if n >= 3 else ""
        t2 = paras[-2].text if n >= 2 else ""
        t3 = paras[-1].text if n >= 1 else ""
        if line_equals(t1, TAIL_LINES[0]) and line_equals(t2, TAIL_LINES[1]) and line_equals(t3, TAIL_LINES[2]):
            # 删除末尾三段
            for i in range(n - 1, n - 4, -1):
                p = paras[i]._element
                p.getparent().remove(p)
            removed_block2 = True

    changed = removed_block1 or removed_block2
    # 仅在有变更时保存；为统一输出，仍保存至目标路径
    doc.save(dst_path)
    return {"changed": changed, "removed_block1": removed_block1, "removed_block2": removed_block2}

# -------- 主流程 --------

def main():
    root = tk.Tk()
    root.withdraw()

    base_dir = filedialog.askdirectory(title="请选择包含docx/txt文件的文件夹")
    if not base_dir:
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(base_dir, f"删除无用信息{timestamp}")
    os.makedirs(out_dir, exist_ok=True)

    # 收集文件
    target_exts = {".txt", ".docx"}
    file_list = []
    for dirpath, _, filenames in os.walk(base_dir):
        # 跳过输出目录自身，避免递归复制
        if os.path.abspath(dirpath).startswith(os.path.abspath(out_dir)):
            continue
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext in target_exts:
                file_list.append(os.path.join(dirpath, fn))

    total = len(file_list)
    if total == 0:
        messagebox.showinfo("完成", f"未找到需要处理的文件（.txt 或 .docx）")
        return

    # 处理并显示进度
    processed = 0
    changed_count = 0
    block1_count = 0
    block2_count = 0

    print(f"共找到 {total} 个文件。开始处理...")
    for src_path in file_list:
        rel_path = os.path.relpath(src_path, start=base_dir)
        dst_path = os.path.join(out_dir, rel_path)
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)

        ext = os.path.splitext(src_path)[1].lower()

        try:
            if ext == ".txt":
                result = process_txt_file(src_path, dst_path)
            elif ext == ".docx":
                result = process_docx_file(src_path, dst_path)
            else:
                # 不会到这里
                shutil.copy2(src_path, dst_path)
                result = {"changed": False, "removed_block1": False, "removed_block2": False}
        except Exception as e:
            print(f"[失败] {rel_path}: {e}")
            # 出错也复制原文件，避免遗漏
            try:
                shutil.copy2(src_path, dst_path)
            except Exception:
                pass
            processed += 1
            continue

        processed += 1
        if result.get("changed"):
            changed_count += 1
        if result.get("removed_block1"):
            block1_count += 1
        if result.get("removed_block2"):
            block2_count += 1

        print(f"[{processed}/{total}] 已处理: {rel_path}  变更: {result.get('changed')}")

    msg = (
        f"处理完成！\n"
        f"总文件数：{total}\n"
        f"有改动文件：{changed_count}\n"
        f"删除块1次数：{block1_count}\n"
        f"删除块2次数：{block2_count}\n"
        f"输出目录：{out_dir}"
    )
    print(msg)
    messagebox.showinfo("完成", msg)

if __name__ == "__main__":
    main()
