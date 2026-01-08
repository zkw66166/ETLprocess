import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import win32com.client
from pathlib import Path
import threading
import queue
import logging

# 配置日志记录
logging.basicConfig(
    filename='conversion_errors.log',
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def convert_doc_to_docx(folder_path, progress_queue):
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False  # 不显示Word界面

        # 收集所有需要转换的 .doc 文件
        doc_files = []
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith('.doc') and not file.lower().endswith('.docx'):
                    doc_files.append(os.path.join(root, file))

        total_files = len(doc_files)
        converted_count = 0

        for index, doc_path in enumerate(doc_files, start=1):
            try:
                doc_path = os.path.abspath(doc_path)
                doc_path = os.path.normpath(doc_path)  # 规范化路径
                docx_path = os.path.splitext(doc_path)[0] + '.docx'

                if not os.path.exists(doc_path):
                    logging.error(f"文件不存在: {doc_path}")
                    continue

                # 打开文档，允许修改以删除超链接
                doc = word.Documents.Open(doc_path, ReadOnly=False)

                # 删除所有超链接
                if doc.Hyperlinks.Count > 0:
                    # 使用反向遍历删除超链接
                    for i in range(doc.Hyperlinks.Count, 0, -1):
                        try:
                            doc.Hyperlinks(i).Delete()
                        except Exception as e:
                            logging.error(f"删除超链接失败: {doc_path} 中的超链接 {i}\n错误: {e}")

                # 保存为 .docx 格式
                doc.SaveAs(docx_path, FileFormat=16)  # 16 表示 docx 格式
                doc.Close()
                converted_count += 1
            except Exception as e:
                error_message = f"转换失败: {doc_path}\n错误: {e}"
                print(error_message)
                logging.error(error_message)
            finally:
                # 更新进度
                progress_queue.put((index, total_files))

        word.Quit()
        # 发送完成信号
        progress_queue.put(('done', converted_count))
    except Exception as e:
        # 如果启动Word或其他全局错误
        progress_queue.put(('error', str(e)))

class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DOC 转 DOCX 转换器")
        self.geometry("500x200")
        self.resizable(False, False)

        self.folder_path = tk.StringVar()
        self.converted_count = 0

        # 队列用于线程间通信
        self.progress_queue = queue.Queue()

        self.create_widgets()
        self.check_queue()

    def create_widgets(self):
        padding = {'padx': 10, 'pady': 10}

        # 文件夹选择
        folder_frame = ttk.Frame(self)
        folder_frame.pack(fill='x', **padding)

        ttk.Label(folder_frame, text="选择文件夹:").pack(side='left')

        self.folder_entry = ttk.Entry(folder_frame, textvariable=self.folder_path, width=50, state='readonly')
        self.folder_entry.pack(side='left', expand=True, fill='x', padx=5)

        self.select_button = ttk.Button(folder_frame, text="选择", command=self.select_folder)
        self.select_button.pack(side='left')

        # 进度条
        self.progress = ttk.Progressbar(self, orient='horizontal', mode='determinate')
        self.progress.pack(fill='x', **padding)

        # 状态标签
        self.status_label = ttk.Label(self, text="等待转换...")
        self.status_label.pack(**padding)

        # 转换按钮
        self.convert_button = ttk.Button(self, text="开始转换", command=self.start_conversion)
        self.convert_button.pack(**padding)

    def select_folder(self):
        folder_selected = filedialog.askdirectory(title="请选择要转换的文件夹")
        if folder_selected:
            self.folder_path.set(folder_selected)
            self.progress['value'] = 0
            self.status_label.config(text="等待转换...")

    def start_conversion(self):
        if not self.folder_path.get():
            messagebox.showwarning("警告", "请先选择一个文件夹。")
            return

        # 禁用按钮，防止多次点击
        self.select_button.config(state='disabled')
        self.convert_button.config(state='disabled')

        # 创建并启动转换线程
        threading.Thread(target=self.run_conversion, daemon=True).start()

    def run_conversion(self):
        convert_doc_to_docx(self.folder_path.get(), self.progress_queue)

    def check_queue(self):
        try:
            while True:
                msg = self.progress_queue.get_nowait()
                if isinstance(msg, tuple):
                    if msg[0] == 'error':
                        messagebox.showerror("错误", f"转换过程中发生错误: {msg[1]}")
                        # 重新启用按钮
                        self.select_button.config(state='normal')
                        self.convert_button.config(state='normal')
                    elif msg[0] == 'done':
                        converted = msg[1]
                        self.status_label.config(text="转换完成！")
                        messagebox.showinfo("完成", f"成功转换了 {converted} 个 Word 文件。")
                        # 重新启用按钮
                        self.select_button.config(state='normal')
                        self.convert_button.config(state='normal')
                    else:
                        index, total = msg
                        self.progress['maximum'] = total
                        self.progress['value'] = index
                        percentage = (index / total) * 100
                        self.status_label.config(text=f"转换中: {index}/{total} ({percentage:.2f}%)")
        except queue.Empty:
            pass
        finally:
            self.after(100, self.check_queue)

if __name__ == "__main__":
    app = Application()
    app.mainloop()
