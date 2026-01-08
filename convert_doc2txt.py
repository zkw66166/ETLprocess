import sys
import threading
from pathlib import Path
from docx import Document
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

def extract_text_from_docx(docx_file: Path) -> str:
    doc = Document(docx_file)
    lines = []
    # 段落
    for p in doc.paragraphs:
        lines.append(p.text)
    # 表格（可选）
    for table in doc.tables:
        for row in table.rows:
            row_text = "\t".join(cell.text.replace("\n", " ").strip() for cell in row.cells)
            lines.append(row_text)
    text = "\n".join(lines).strip()
    return text

def convert_one(docx_file: Path) -> Path:
    out_path = docx_file.with_suffix(".txt")
    text = extract_text_from_docx(docx_file)
    out_path.write_text(text + ("\n" if text else ""), encoding="utf-8")
    return out_path

def find_docx_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.docx") if p.is_file()]

class ConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DOCX 转 TXT 批量转换")
        self.geometry("560x240")
        self.minsize(520, 220)
        try:
            self.iconbitmap(default="")  # 忽略图标设置
        except Exception:
            pass

        # 路径选择区域
        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", padx=12, pady=10)

        ttk.Label(frm_top, text="选择要转换的文件夹：").pack(anchor="w")
        path_row = ttk.Frame(frm_top)
        path_row.pack(fill="x", pady=6)
        self.dir_var = tk.StringVar()
        self.ent_dir = ttk.Entry(path_row, textvariable=self.dir_var)
        self.ent_dir.pack(side="left", fill="x", expand=True)
        ttk.Button(path_row, text="浏览...", command=self.choose_dir).pack(side="left", padx=6)

        # 进度区域
        frm_prog = ttk.Frame(self)
        frm_prog.pack(fill="x", padx=12, pady=10)

        self.progress = ttk.Progressbar(frm_prog, mode="determinate")
        self.progress.pack(fill="x")

        self.status_var = tk.StringVar(value="准备就绪")
        self.lbl_status = ttk.Label(frm_prog, textvariable=self.status_var)
        self.lbl_status.pack(anchor="w", pady=6)

        # 控制按钮
        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", padx=12, pady=10)
        self.btn_start = ttk.Button(frm_btn, text="开始转换", command=self.start_convert)
        self.btn_start.pack(side="left")
        self.btn_cancel = ttk.Button(frm_btn, text="取消", command=self.cancel_convert, state="disabled")
        self.btn_cancel.pack(side="left", padx=8)

        # 日志区（可滚动）
        frm_log = ttk.Frame(self)
        frm_log.pack(fill="both", expand=True, padx=12, pady=(0,12))
        self.txt_log = tk.Text(frm_log, height=5, wrap="word")
        self.txt_log.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(frm_log, command=self.txt_log.yview)
        sb.pack(side="right", fill="y")
        self.txt_log.configure(yscrollcommand=sb.set)

        # 任务控制
        self._worker = None
        self._cancel = False

    def choose_dir(self):
        path = filedialog.askdirectory(title="选择包含 DOCX 的文件夹")
        if path:
            self.dir_var.set(path)

    def start_convert(self):
        root_dir = self.dir_var.get().strip()
        if not root_dir:
            messagebox.showwarning("提示", "请先选择文件夹。")
            return
        root_path = Path(root_dir)
        if not root_path.exists() or not root_path.is_dir():
            messagebox.showerror("错误", "所选路径无效或不是文件夹。")
            return

        files = find_docx_files(root_path)
        if not files:
            messagebox.showinfo("信息", "未找到任何 .docx 文件。")
            return

        # UI 状态
        self.btn_start.config(state="disabled")
        self.btn_cancel.config(state="normal")
        self.progress.config(value=0, maximum=len(files))
        self.status_var.set(f"发现 {len(files)} 个 .docx，开始转换...")
        self.txt_log.delete("1.0", "end")
        self._cancel = False

        # 启动后台线程
        self._worker = threading.Thread(target=self._run_convert, args=(files,), daemon=True)
        self._worker.start()

    def cancel_convert(self):
        self._cancel = True
        self.status_var.set("正在取消，请稍候...")

    def _run_convert(self, files: list[Path]):
        ok, fail = 0, 0
        for idx, f in enumerate(files, start=1):
            if self._cancel:
                self._append_log("已取消\n")
                break
            try:
                self._update_status(f"转换中：{f}", idx, len(files))
                out_path = convert_one(f)
                ok += 1
                self._append_log(f"[OK] {f} -> {out_path}\n")
            except Exception as e:
                fail += 1
                self._append_log(f"[FAIL] {f}\n  原因: {e}\n")
        # 完成或取消
        if not self._cancel:
            self._update_status(f"完成：成功 {ok} 个，失败 {fail} 个。", self.progress["maximum"], self.progress["maximum"])
        else:
            self._update_status(f"已取消：成功 {ok} 个，失败 {fail} 个。", self.progress["value"], self.progress["maximum"])
        self._reset_buttons()

    def _update_status(self, msg: str, value: int, maximum: int):
        # 跨线程更新需用 after
        self.after(0, lambda: (self.status_var.set(msg), self.progress.config(value=value, maximum=maximum)))

    def _append_log(self, text: str):
        def do():
            self.txt_log.insert("end", text)
            self.txt_log.see("end")
        self.after(0, do)

    def _reset_buttons(self):
        def do():
            self.btn_start.config(state="normal")
            self.btn_cancel.config(state="disabled")
        self.after(0, do)

def main():
    # 在某些 Linux 服务器可能没有显示环境，做个友好提示
    try:
        app = ConverterApp()
        app.mainloop()
    except tk.TclError as e:
        sys.stderr.write("GUI 无法启动（可能缺少图形环境）。可改用命令行批处理版本。\n")
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
