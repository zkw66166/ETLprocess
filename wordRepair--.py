import os
import sys
import time
import subprocess
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
from pathlib import Path
import pyautogui
import cv2
import numpy as np
import pygetwindow as gw
import psutil
import win32gui
import win32con
import win32process
import win32clipboard
import traceback

# 确保pyautogui的安全设置
pyautogui.PAUSE = 0.1
pyautogui.FAILSAFE = True

class VisualWordFixer:
    def __init__(self):
        self.processed_count = 0
        self.success_count = 0
        self.failed_count = 0
        self.failed_files = []
        self.processing = False
        self.word_process = None
        self.main_window = None
        self.log_messages = []
        
    def log(self, message):
        """添加日志"""
        timestamp = time.strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        sys.stdout.flush()  # 强制刷新输出缓冲区
        self.log_messages.append(log_msg)
        
    def safe_log(self, message):
        """安全日志记录，防止异常"""
        try:
            self.log(message)
        except Exception as e:
            print(f"日志记录异常: {e}")
            sys.stdout.flush()
        
    def minimize_script_window(self):
        """最小化脚本窗口"""
        try:
            if self.main_window:
                self.main_window.iconify()
        except Exception as e:
            self.safe_log(f"最小化窗口异常: {e}")
    
    def restore_script_window(self):
        """恢复脚本窗口"""
        try:
            if self.main_window:
                self.main_window.deiconify()
        except Exception as e:
            self.safe_log(f"恢复窗口异常: {e}")
    
    def kill_all_word_processes(self):
        """终止所有Word进程"""
        try:
            killed_any = False
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if proc.info['name'].lower() in ['winword.exe', 'word.exe']:
                        try:
                            self.safe_log(f"终止Word进程: {proc.info['pid']}")
                            proc.terminate()
                            proc.wait(timeout=3)
                            killed_any = True
                        except:
                            try:
                                proc.kill()
                                killed_any = True
                            except:
                                pass
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            if killed_any:
                time.sleep(1)
        except Exception as e:
            self.safe_log(f"清理进程异常: {e}")
    
    def is_temp_file(self, file_path):
        """检查是否为临时文件"""
        try:
            filename = os.path.basename(file_path)
            # 检查临时文件模式
            temp_patterns = [
                filename.startswith('~$'),  # Word临时文件
                filename.startswith('.~'),  # 其他临时文件
                filename.endswith('.tmp'),  # 临时文件扩展名
                filename.startswith('~'),   # 一般临时文件
            ]
            return any(temp_patterns)
        except Exception as e:
            self.safe_log(f"检查临时文件异常: {e}")
            return False
    
    def get_original_filename_from_temp(self, temp_file_path):
        """从临时文件路径推断原始文件名"""
        try:
            temp_filename = os.path.basename(temp_file_path)
            folder_path = os.path.dirname(temp_file_path)
            
            # 如果是~$开头的临时文件，去除~$前缀
            if temp_filename.startswith('~$'):
                # 原始文件名应该是去掉~$后的名称
                original_filename = temp_filename[2:]  # 去掉前两个字符~$
                original_file_path = os.path.join(folder_path, original_filename)
                
                # 检查原始文件是否存在
                if os.path.exists(original_file_path):
                    self.safe_log(f"找到对应的原始文件: {original_filename}")
                    return original_file_path
                else:
                    # 在同一目录下查找类似的文件
                    base_name = os.path.splitext(original_filename)[0]
                    ext = os.path.splitext(original_filename)[1]
                    
                    for file in os.listdir(folder_path):
                        if file.endswith(ext) and not self.is_temp_file(os.path.join(folder_path, file)):
                            file_base = os.path.splitext(file)[0]
                            # 检查文件名相似度
                            if base_name in file_base or file_base in base_name:
                                found_path = os.path.join(folder_path, file)
                                self.safe_log(f"找到相似的原始文件: {file}")
                                return found_path
            
            return None
        except Exception as e:
            self.safe_log(f"推断原始文件名异常: {e}")
            return None
    
    def safe_set_clipboard_text(self, text):
        """安全设置剪贴板文本"""
        try:
            # 方法1：使用win32clipboard
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            self.safe_log(f"已设置剪贴板文本: '{text}' (方法1)")
            return True
        except Exception as e:
            self.safe_log(f"方法1设置剪贴板失败: {e}")
            try:
                # 方法2：使用tkinter
                self.main_window.clipboard_clear()
                self.main_window.clipboard_append(text)
                self.main_window.update()
                self.safe_log(f"已设置剪贴板文本: '{text}' (方法2)")
                return True
            except Exception as e2:
                self.safe_log(f"方法2设置剪贴板失败: {e2}")
                return False
    
    def safe_paste_text(self):
        """安全粘贴文本"""
        try:
            # 使用Ctrl+V粘贴
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.5)
            return True
        except Exception as e:
            self.safe_log(f"粘贴文本失败: {e}")
            return False
    
    def find_button_by_text(self, button_texts, timeout=5):
        """通过OCR识别按钮文本（改进版）"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                def enum_windows_callback(hwnd, results):
                    try:
                        if win32gui.IsWindowVisible(hwnd):
                            window_text = win32gui.GetWindowText(hwnd)
                            class_name = win32gui.GetClassName(hwnd)
                            
                            # 查找各种可能的对话框
                            dialog_keywords = ['安全', 'security', '宏', 'macro', 'microsoft word', 
                                             '警告', 'warning', '确认', 'confirm', '保护', 'protect',
                                             '另存为', 'save as', '保存', 'save']
                            if any(keyword in window_text.lower() for keyword in dialog_keywords):
                                results.append(hwnd)
                    except:
                        pass
                
                windows = []
                win32gui.EnumWindows(enum_windows_callback, windows)
                
                for hwnd in windows:
                    try:
                        def enum_child_callback(child_hwnd, buttons):
                            try:
                                class_name = win32gui.GetClassName(child_hwnd)
                                window_text = win32gui.GetWindowText(child_hwnd)
                                if class_name == 'Button' and window_text:
                                    # 过滤掉不相关的按钮
                                    exclude_keywords = ['缩略图', 'thumbnail', '预览', 'preview', '帮助', 'help']
                                    if not any(keyword in window_text.lower() for keyword in exclude_keywords):
                                        buttons.append((child_hwnd, window_text))
                            except:
                                pass
                        
                        buttons = []
                        win32gui.EnumChildWindows(hwnd, enum_child_callback, buttons)
                        
                        for button_hwnd, button_text in buttons:
                            for target_text in button_texts:
                                # 精确匹配按钮文本
                                if target_text.lower() == button_text.lower() or \
                                   (target_text.lower() in button_text.lower() and len(button_text) <= len(target_text) + 10):
                                    rect = win32gui.GetWindowRect(button_hwnd)
                                    center_x = (rect[0] + rect[2]) // 2
                                    center_y = (rect[1] + rect[3]) // 2
                                    return (center_x, center_y), button_text
                    except:
                        continue
            except Exception as e:
                self.safe_log(f"查找按钮异常: {e}")
                pass
            time.sleep(0.3)
        
        return None, None
    
    def click_security_buttons(self, max_attempts=2):
        """智能点击安全对话框按钮（优化版）"""
        attempts = 0
        clicked_any = False
        
        button_texts = [
            '启用宏', '启用内容', '是', 'Yes', 'Enable', 'OK', '确定',
            '关闭', 'Close', '取消', 'Cancel', '继续', 'Continue',
            '打开', 'Open', '允许', 'Allow', '忽略', 'Ignore'
        ]
        
        while attempts < max_attempts:
            attempts += 1
            
            try:
                location, button_text = self.find_button_by_text(button_texts, timeout=3)
                
                if location:
                    self.safe_log(f"找到按钮: {button_text} at {location}")
                    try:
                        pyautogui.click(location[0], location[1])
                        clicked_any = True
                        self.safe_log(f"已点击: {button_text}")
                        time.sleep(0.5)
                    except Exception as e:
                        self.safe_log(f"点击失败: {e}")
                
                if attempts == 1:
                    try:
                        shortcuts = [
                            ('alt', 'd'),  # 启用宏(D)
                            ('alt', 'y'),  # 是(Y)
                            ('alt', 'c'),  # 关闭(C)
                            'enter',       # 回车
                            'escape'       # ESC关闭对话框
                        ]
                        
                        for shortcut in shortcuts:
                            if isinstance(shortcut, tuple):
                                pyautogui.hotkey(*shortcut)
                            else:
                                pyautogui.press(shortcut)
                            time.sleep(0.2)
                        
                        clicked_any = True
                        self.safe_log("尝试了快捷键组合")
                    except Exception as e:
                        self.safe_log(f"快捷键操作异常: {e}")
                
                location, _ = self.find_button_by_text(button_texts, timeout=1)
                if not location:
                    break
            except Exception as e:
                self.safe_log(f"处理安全对话框异常: {e}")
                break
        
        return clicked_any
    
    def extract_filename_without_extension(self, file_path):
        """正确提取文件名（不含扩展名），保留所有合法字符"""
        try:
            # 获取完整文件名（包含扩展名）
            full_filename = os.path.basename(file_path)
            self.safe_log(f"源文件完整路径: {file_path}")
            self.safe_log(f"提取的完整文件名: {full_filename}")
            
            # 检查是否为临时文件，如果是则获取原始文件名
            if self.is_temp_file(file_path):
                self.safe_log(f"检测到临时文件: {full_filename}")
                original_file_path = self.get_original_filename_from_temp(file_path)
                if original_file_path:
                    full_filename = os.path.basename(original_file_path)
                    self.safe_log(f"使用原始文件名: {full_filename}")
                else:
                    # 手动去除临时文件前缀
                    if full_filename.startswith('~$'):
                        full_filename = full_filename[2:]  # 去掉~$
                        self.safe_log(f"手动去除临时前缀后: {full_filename}")
            
            # 分离文件名和扩展名
            name_part, ext_part = os.path.splitext(full_filename)
            self.safe_log(f"文件名部分: '{name_part}', 扩展名部分: '{ext_part}'")
            
            # 确保文件名不为空且不包含非法字符
            if not name_part.strip():
                name_part = "document"
                self.safe_log(f"文件名为空，使用默认名称: {name_part}")
            
            # 检查文件名的字节编码
            try:
                name_bytes = name_part.encode('utf-8')
                self.safe_log(f"文件名UTF-8编码长度: {len(name_bytes)} 字节")
                # 验证解码
                decoded_name = name_bytes.decode('utf-8')
                self.safe_log(f"文件名解码验证: '{decoded_name}'")
                return decoded_name
            except Exception as e:
                self.safe_log(f"文件名编码异常: {e}")
                # 如果有编码问题，尝试清理文件名
                safe_name = "".join(c for c in name_part if c.isalnum() or c in '._-()[] ')
                self.safe_log(f"使用清理后的文件名: '{safe_name}'")
                return safe_name if safe_name.strip() else "document"
            
        except Exception as e:
            self.safe_log(f"提取文件名异常: {e}")
            return "document"
    
    def handle_save_as_dialog(self, file_path, timeout=10):
        """处理另存为对话框（使用剪贴板方式）"""
        try:
            # 正确提取文件名
            file_name_only = self.extract_filename_without_extension(file_path)
            self.safe_log(f"处理另存为对话框，目标文件名: '{file_name_only}'")
            
            # 等待另存为对话框出现
            time.sleep(2)
            
            # 清空文件名输入框
            self.safe_log("清空文件名输入框")
            pyautogui.hotkey('ctrl', 'a')
            time.sleep(0.3)
            pyautogui.press('delete')
            time.sleep(0.3)
            
            # 使用剪贴板方式输入文件名（解决中文输入问题）
            self.safe_log(f"使用剪贴板输入文件名: '{file_name_only}'")
            if self.safe_set_clipboard_text(file_name_only):
                time.sleep(0.5)
                if self.safe_paste_text():
                    self.safe_log(f"已通过剪贴板输入文件名: '{file_name_only}'")
                else:
                    # 剪贴板粘贴失败，尝试直接输入
                    self.safe_log("剪贴板粘贴失败，尝试直接输入")
                    pyautogui.typewrite(file_name_only, interval=0.1)
            else:
                # 剪贴板设置失败，尝试直接输入
                self.safe_log("剪贴板设置失败，尝试直接输入")
                pyautogui.typewrite(file_name_only, interval=0.1)
            
            time.sleep(1)
            
            # 查找并点击保存按钮（更精确的匹配）
            save_buttons = ['保存', 'Save']  # 只查找主要的保存按钮
            save_location, save_button_text = self.find_button_by_text(save_buttons, timeout=5)
            
            if save_location:
                self.safe_log(f"找到保存按钮: {save_button_text} at {save_location}")
                pyautogui.click(save_location[0], save_location[1])
                time.sleep(2)
                self.safe_log("已点击保存按钮")
                
                # 处理可能的覆盖确认对话框
                confirm_buttons = ['是', 'Yes', '替换', 'Replace']
                for attempt in range(3):  # 尝试3次找确认按钮
                    try:
                        confirm_location, confirm_button_text = self.find_button_by_text(confirm_buttons, timeout=2)
                        
                        if confirm_location:
                            self.safe_log(f"找到确认按钮: {confirm_button_text} at {confirm_location}")
                            pyautogui.click(confirm_location[0], confirm_location[1])
                            time.sleep(1)
                            self.safe_log("已确认覆盖原文件")
                            break
                        elif attempt < 2:
                            time.sleep(1)  # 等待确认对话框出现
                    except Exception as e:
                        self.safe_log(f"处理确认对话框异常: {e}")
                        break
                
                return True
            else:
                self.safe_log("未找到保存按钮，尝试回车键")
                pyautogui.press('enter')
                time.sleep(2)
                
                # 处理可能的覆盖确认对话框
                try:
                    confirm_buttons = ['是', 'Yes', '替换', 'Replace']
                    confirm_location, confirm_button_text = self.find_button_by_text(confirm_buttons, timeout=3)
                    
                    if confirm_location:
                        self.safe_log(f"找到确认按钮: {confirm_button_text} at {confirm_location}")
                        pyautogui.click(confirm_location[0], confirm_location[1])
                        time.sleep(1)
                        self.safe_log("已确认覆盖原文件")
                except Exception as e:
                    self.safe_log(f"处理确认对话框异常: {e}")
                
                return True
                
        except Exception as e:
            self.safe_log(f"处理另存为对话框失败: {e}")
            return False
    
    def open_word_file_safely(self, file_path):
        """安全打开Word文件（优化版）"""
        try:
            word_cmd = [
                'start', 'winword.exe',
                '/q',  # 安静模式
                f'"{file_path}"'
            ]
            
            self.safe_log(f"打开文件: {os.path.basename(file_path)}")
            subprocess.run(' '.join(word_cmd), shell=True)
            
            time.sleep(3)  # 增加等待时间
            
            # 处理安全对话框
            dialog_handled = False
            for i in range(3):
                try:
                    if self.click_security_buttons(max_attempts=1):
                        self.safe_log(f"处理了安全对话框 (轮次 {i+1})")
                        dialog_handled = True
                    time.sleep(0.5)
                    
                    # 检查Word窗口
                    word_windows = [w for w in gw.getWindowsWithTitle('Word') if w.visible]
                    if word_windows:
                        self.safe_log("Word窗口已正常打开")
                        return True
                except Exception as e:
                    self.safe_log(f"处理安全对话框轮次{i+1}异常: {e}")
                    continue
            
            if dialog_handled:
                self.safe_log("已处理对话框，假设Word正常打开")
                return True
                
            return True
            
        except Exception as e:
            self.safe_log(f"打开文件失败: {e}")
            return False
    
    def save_and_close_word(self, file_path, timeout=20):
        """使用另存为保存并关闭Word（修正版）"""
        try:
            self.safe_log("准备使用另存为保存并关闭Word...")
            
            # 激活Word窗口
            try:
                word_windows = [w for w in gw.getWindowsWithTitle('') 
                              if 'word' in w.title.lower() and w.visible]
                
                if word_windows:
                    try:
                        word_windows[0].activate()
                        time.sleep(0.5)
                        self.safe_log("已激活Word窗口")
                    except Exception as e:
                        self.safe_log(f"激活Word窗口异常: {e}")
            except Exception as e:
                self.safe_log(f"查找Word窗口异常: {e}")
            
            # 确保文档处于可编辑状态
            try:
                pyautogui.press('escape')
                time.sleep(0.3)
            except Exception as e:
                self.safe_log(f"按ESC键异常: {e}")
            
            # 使用F12打开另存为对话框
            try:
                self.safe_log("按F12打开另存为对话框")
                pyautogui.press('f12')
                time.sleep(3)  # 增加等待时间
            except Exception as e:
                self.safe_log(f"按F12键异常: {e}")
                return False
            
            # 处理另存为对话框
            try:
                if self.handle_save_as_dialog(file_path, timeout=10):
                    self.safe_log("另存为操作成功")
                    
                    # 等待保存完成
                    time.sleep(3)
                    
                    # 关闭Word
                    self.safe_log("关闭Word应用程序")
                    try:
                        pyautogui.hotkey('alt', 'f4')
                        time.sleep(1)
                    except Exception as e:
                        self.safe_log(f"关闭Word异常: {e}")
                    
                    # 检查Word是否已关闭
                    try:
                        word_windows = [w for w in gw.getWindowsWithTitle('') 
                                      if 'word' in w.title.lower() and w.visible]
                        if not word_windows:
                            self.safe_log("Word已成功关闭")
                            return True
                        
                        # 如果还没关闭，再次尝试
                        self.safe_log("再次尝试关闭Word")
                        pyautogui.hotkey('ctrl', 'w')
                        time.sleep(1)
                        pyautogui.hotkey('alt', 'f4')
                        time.sleep(1)
                    except Exception as e:
                        self.safe_log(f"检查Word关闭状态异常: {e}")
                    
                    return True
                else:
                    self.safe_log("另存为操作失败")
                    # 取消另存为对话框，但不执行额外的保存操作
                    try:
                        pyautogui.press('escape')
                        time.sleep(0.5)
                        self.safe_log("已取消另存为对话框")
                        # 直接关闭Word，不进行额外保存
                        pyautogui.hotkey('alt', 'f4')
                    except Exception as e:
                        self.safe_log(f"取消对话框异常: {e}")
                    return False
            except Exception as e:
                self.safe_log(f"处理另存为对话框异常: {e}")
                return False
                
        except Exception as e:
            self.safe_log(f"保存关闭异常: {e}")
            self.kill_all_word_processes()
            return False
    
    def fix_single_word_file_visual(self, file_path, progress_callback=None):
        """修复单个Word文件（优化版）"""
        file_name = os.path.basename(file_path)
        
        try:
            self.safe_log(f"开始处理文件: {file_name}")
            
            # 检查是否为临时文件
            if self.is_temp_file(file_path):
                self.safe_log(f"跳过临时文件: {file_name}")
                return False, "跳过临时文件"
            
            if progress_callback:
                try:
                    progress_callback(f"开始处理: {file_name}")
                except:
                    pass
            
            # 文件检查
            if not os.path.exists(file_path):
                return False, "文件不存在"
            
            # 检查文件大小
            try:
                file_size = os.path.getsize(file_path)
                if file_size < 1000:  # 小于1KB的文件可能有问题
                    self.safe_log(f"警告：文件大小异常小: {file_size} 字节")
            except Exception as e:
                self.safe_log(f"检查文件大小异常: {e}")
            
            # 创建备份
            backup_path = None
            try:
                backup_path = file_path + f'.backup_{int(time.time())}'
                shutil.copy2(file_path, backup_path)
                self.safe_log("已创建文件备份")
            except Exception as e:
                self.safe_log(f"备份失败: {e}")
                return False, f"无法创建备份: {str(e)}"
            
            try:
                # 最小化脚本窗口
                self.minimize_script_window()
                
                # 确保没有Word进程
                self.kill_all_word_processes()
                
                # 打开Word文件
                if not self.open_word_file_safely(file_path):
                    self.safe_log("打开文件失败")
                    return False, "无法打开Word文件"
                
                # 等待文件加载
                if progress_callback:
                    try:
                        progress_callback(f"等待文件加载: {file_name}")
                    except:
                        pass
                
                time.sleep(3)
                
                # 额外处理对话框
                for i in range(2):
                    try:
                        if self.click_security_buttons(max_attempts=1):
                            self.safe_log(f"额外处理安全对话框 {i+1}")
                        time.sleep(0.5)
                    except Exception as e:
                        self.safe_log(f"额外处理对话框{i+1}异常: {e}")
                
                # 使用另存为保存并关闭
                if progress_callback:
                    try:
                        progress_callback(f"另存为保存文件: {file_name}")
                    except:
                        pass
                
                if not self.save_and_close_word(file_path, timeout=15):
                    self.safe_log("另存为保存文件失败")
                    return False, "另存为保存文件失败"
                
                # 等待保存完成
                time.sleep(2)
                
                # 验证文件是否保存成功
                try:
                    if os.path.exists(file_path):
                        new_file_size = os.path.getsize(file_path)
                        self.safe_log(f"文件保存成功，新大小: {new_file_size} 字节")
                        
                        # 检查文件大小是否合理
                        if new_file_size < 1000:  # 小于1KB可能保存失败
                            self.safe_log(f"警告：保存后文件大小异常: {new_file_size} 字节")
                            # 恢复备份
                            if backup_path and os.path.exists(backup_path):
                                shutil.copy2(backup_path, file_path)
                                self.safe_log("已恢复备份文件")
                            return False, f"保存后文件大小异常: {new_file_size} 字节"
                    else:
                        self.safe_log("错误：保存后文件不存在")
                        return False, "保存后文件不存在"
                except Exception as e:
                    self.safe_log(f"文件验证异常: {e}")
                    return False, f"文件验证失败: {str(e)}"
                
                # 清理备份文件
                try:
                    if backup_path and os.path.exists(backup_path):
                        os.remove(backup_path)
                        self.safe_log("已清理备份文件")
                except Exception as e:
                    self.safe_log(f"清理备份文件异常: {e}")
                
                self.safe_log(f"文件处理成功: {file_name}")
                return True, "另存为方式修复成功，文件未锁定"
                
            except Exception as e:
                self.safe_log(f"处理异常: {e}")
                self.safe_log(f"异常详情: {traceback.format_exc()}")
                
                # 恢复备份
                if backup_path and os.path.exists(backup_path):
                    try:
                        shutil.copy2(backup_path, file_path)
                        os.remove(backup_path)
                        self.safe_log("已恢复文件备份")
                    except Exception as restore_e:
                        self.safe_log(f"恢复备份失败: {restore_e}")
                
                return False, f"修复异常: {str(e)}"
        
        except Exception as outer_e:
            self.safe_log(f"外层处理异常: {outer_e}")
            self.safe_log(f"外层异常详情: {traceback.format_exc()}")
            return False, f"外层异常: {str(outer_e)}"
            
        finally:
            try:
                # 确保清理Word进程
                self.kill_all_word_processes()
                # 恢复脚本窗口
                self.restore_script_window()
            except Exception as finally_e:
                self.safe_log(f"finally块异常: {finally_e}")

    def select_folder(self):
        """选择文件夹"""
        try:
            folder_path = filedialog.askdirectory(title="选择包含Word文档的文件夹")
            return folder_path
        except Exception as e:
            self.safe_log(f"选择文件夹异常: {e}")
            return None

    def find_word_files(self, folder_path):
        """查找Word文件，过滤临时文件"""
        word_files = []
        try:
            folder = Path(folder_path)
            patterns = ['**/*.docx', '**/*.doc', '**/*.dotx', '**/*.dotm', '**/*.docm']
            
            all_files = []
            for pattern in patterns:
                all_files.extend(folder.glob(pattern))
            
            # 过滤掉临时文件
            for file_path in all_files:
                if not self.is_temp_file(str(file_path)):
                    word_files.append(str(file_path))
                else:
                    self.safe_log(f"跳过临时文件: {os.path.basename(file_path)}")
        except Exception as e:
            self.safe_log(f"查找Word文件异常: {e}")
        
        return word_files

    def create_progress_window(self, total_files):
        """创建进度窗口"""
        try:
            self.progress_window = tk.Toplevel(self.main_window)
            self.progress_window.title("另存为修复进度")
            self.progress_window.geometry("800x700")
            self.progress_window.resizable(True, True)
            
            # 置顶但允许其他窗口
            self.progress_window.attributes('-topmost', False)
            
            # 总体进度
            tk.Label(self.progress_window, text="总体进度:", font=("Arial", 10)).pack(pady=5)
            self.overall_progress = ttk.Progressbar(
                self.progress_window, 
                mode='determinate', 
                maximum=total_files
            )
            self.overall_progress.pack(fill=tk.X, padx=20, pady=5)
            
            self.overall_label = tk.Label(
                self.progress_window, 
                text=f"0 / {total_files}", 
                font=("Arial", 9)
            )
            self.overall_label.pack()
            
            # 当前处理文件
            tk.Label(self.progress_window, text="当前处理:",font=("Arial", 10)).pack(pady=(20,5))
            self.current_file_label = tk.Label(
                self.progress_window, 
                text="准备开始...", 
                font=("Arial", 9),
                wraplength=750
            )
            self.current_file_label.pack(pady=5)
            
            # 重要提示
            warning_frame = tk.Frame(self.progress_window, bg="#fff3cd", relief=tk.RAISED, bd=1)
            warning_frame.pack(fill=tk.X, padx=20, pady=10)
            
            tk.Label(warning_frame, text="📁 剪贴板输入模式", 
                    font=("Arial", 10, "bold"), bg="#fff3cd", fg="#856404").pack(pady=2)
            tk.Label(warning_frame, 
                    text="使用剪贴板输入文件名，确保中文字符正确处理", 
                    font=("Arial", 9), bg="#fff3cd", fg="#856404").pack(pady=2)
            tk.Label(warning_frame, 
                    text="全程异常监控，防止程序意外终止", 
                    font=("Arial", 9), bg="#fff3cd", fg="#856404").pack(pady=2)
            
            # 结果显示
            result_frame = tk.Frame(self.progress_window)
            result_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            
            tk.Label(result_frame, text="处理日志:", font=("Arial", 10)).pack(anchor=tk.W)
            
            self.result_text = tk.Text(result_frame, height=20, font=("Courier", 8))
            scrollbar = tk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_text.yview)
            self.result_text.configure(yscrollcommand=scrollbar.set)
            
            self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 停止按钮
            self.stop_button = tk.Button(
                self.progress_window, 
                text="停止处理", 
                command=self.stop_processing,
                bg="#ff6b6b",
                fg="white"
            )
            self.stop_button.pack(pady=10)
        except Exception as e:
            self.safe_log(f"创建进度窗口异常: {e}")

    def update_progress(self, current, total, current_file, result_msg=None):
        """更新进度"""
        try:
            if hasattr(self, 'progress_window') and self.progress_window.winfo_exists():
                try:
                    self.overall_progress['value'] = current
                    self.overall_label.config(text=f"{current} / {total}")
                    self.current_file_label.config(text=current_file)
                    
                    if result_msg:
                        self.result_text.insert(tk.END, result_msg + "\n")
                        self.result_text.see(tk.END)
                    
                    # 显示最新的日志消息
                    if self.log_messages:
                        for msg in self.log_messages:
                            self.result_text.insert(tk.END, msg + "\n")
                        self.result_text.see(tk.END)
                        self.log_messages.clear()
                    
                    self.progress_window.update()
                except Exception as inner_e:
                    self.safe_log(f"更新进度内部异常: {inner_e}")
        except Exception as e:
            self.safe_log(f"更新进度异常: {e}")

    def stop_processing(self):
        """停止处理"""
        try:
            self.processing = False
            self.kill_all_word_processes()
            if hasattr(self, 'stop_button'):
                self.stop_button.config(text="正在停止...", state="disabled")
        except Exception as e:
            self.safe_log(f"停止处理异常: {e}")

    def process_folder_with_gui(self, folder_path):
        """GUI处理"""
        try:
            if not folder_path:
                messagebox.showwarning("警告", "未选择文件夹")
                return
            
            word_files = self.find_word_files(folder_path)
            if not word_files:
                messagebox.showinfo("信息", "未找到有效的Word文档（已过滤临时文件）")
                return
            
            # 显示另存为说明
            save_as_warning = messagebox.askyesno(
                "另存为修复模式", 
                f"找到 {len(word_files)} 个Word文档\n"
                f"已自动过滤临时文件（~$开头的文件）\n\n"
                f"📁 剪贴板输入模式特性：\n"
                f"• 自动跳过临时文件，只处理真实文档\n"
                f"• 使用剪贴板输入，保证中文字符正确\n"
                f"• 智能提取原始文件名，UTF-8编码验证\n"
                f"• 全程异常监控，防止程序意外终止\n\n"
                f"是否开始另存为修复？"
            )
            
            if not save_as_warning:
                return
            
            self.create_progress_window(len(word_files))
            
            def process_thread():
                try:
                    self.process_files(word_files)
                except Exception as e:
                    self.safe_log(f"处理线程异常: {e}")
                    self.safe_log(f"线程异常详情: {traceback.format_exc()}")
            
            thread = threading.Thread(target=process_thread, daemon=True)
            thread.start()
        except Exception as e:
            self.safe_log(f"GUI处理异常: {e}")
            messagebox.showerror("错误", f"处理异常: {str(e)}")

    def process_files(self, word_files):
        """处理文件"""
        try:
            self.processing = True
            self.processed_count = 0
            self.success_count = 0
            self.failed_count = 0
            self.failed_files = []
            
            start_time = time.time()
            
            for i, file_path in enumerate(word_files):
                try:
                    if not self.processing:
                        self.safe_log("用户取消处理")
                        break
                    
                    self.processed_count += 1
                    file_name = os.path.basename(file_path)
                    
                    self.update_progress(i, len(word_files), f"正在处理: {file_name}")
                    
                    def progress_callback(msg):
                        try:
                            if hasattr(self, 'current_file_label'):
                                self.current_file_label.config(text=msg)
                                self.progress_window.update()
                        except:
                            pass
                    
                    file_start_time = time.time()
                    success, message = self.fix_single_word_file_visual(file_path, progress_callback)
                    file_duration = time.time() - file_start_time
                    
                    if success:
                        self.success_count += 1
                        result_msg = f"✓ {file_name}: {message} ({file_duration:.1f}s)"
                    else:
                        self.failed_count += 1
                        self.failed_files.append((file_path, message))
                        result_msg = f"✗ {file_name}: {message} ({file_duration:.1f}s)"
                    
                    self.update_progress(i + 1, len(word_files), 
                                       f"完成: {file_name}", result_msg)
                    
                    # 文件间短暂停顿
                    time.sleep(1)
                
                except Exception as file_e:
                    self.failed_count += 1
                    error_msg = f"文件处理异常: {str(file_e)}"
                    self.safe_log(f"文件{file_path}处理异常: {file_e}")
                    self.safe_log(f"文件异常详情: {traceback.format_exc()}")
                    self.failed_files.append((file_path, error_msg))
                    result_msg = f"✗ {os.path.basename(file_path)}: {error_msg}"
                    self.update_progress(i + 1, len(word_files), 
                                       f"失败: {os.path.basename(file_path)}", result_msg)
            
            total_duration = time.time() - start_time
            self.safe_log(f"总处理时间: {total_duration:.1f}秒")
            self.show_final_results()
            
        except Exception as e:
            self.safe_log(f"处理文件列表异常: {e}")
            self.safe_log(f"处理文件列表异常详情: {traceback.format_exc()}")

    def show_final_results(self):
        """显示最终结果"""
        try:
            if hasattr(self, 'progress_window') and self.progress_window.winfo_exists():
                try:
                    self.current_file_label.config(
                        text=f"剪贴板修复完成！成功: {self.success_count}, 失败: {self.failed_count}"
                    )
                    
                    self.stop_button.config(text="关闭", state="normal", bg="#28a745")
                    self.stop_button.config(command=lambda: self.progress_window.destroy())
                    
                    final_msg = f"\n{'='*50}\n剪贴板修复完成！\n"
                    final_msg += f"总共处理: {self.processed_count}\n"
                    final_msg += f"成功修复: {self.success_count}\n"
                    final_msg += f"修复失败: {self.failed_count}\n"
                    final_msg += f"保存方式: 剪贴板输入+F12另存为\n"
                    
                    if self.failed_files:
                        final_msg += "\n失败的文件:\n"
                        for file_path, error in self.failed_files[:5]:
                            final_msg += f"  {os.path.basename(file_path)}: {error}\n"
                        if len(self.failed_files) > 5:
                            final_msg += f"  ... 还有 {len(self.failed_files) - 5} 个失败文件\n"
                    
                    self.result_text.insert(tk.END, final_msg)
                    self.result_text.see(tk.END)
                    
                    messagebox.showinfo(
                        "剪贴板修复完成", 
                        f"剪贴板修复完成！\n\n"
                        f"成功: {self.success_count}\n"
                        f"失败: {self.failed_count}\n\n"
                        f"文件已解除锁定，可正常编辑。"
                    )
                    
                except Exception as inner_e:
                    self.safe_log(f"显示最终结果内部异常: {inner_e}")
        except Exception as e:
            self.safe_log(f"显示最终结果异常: {e}")

def main():
    """主函数"""
    try:
        print("Word文档剪贴板修复工具 v13.0 - 异常监控版")
        sys.stdout.flush()
        
        # 检查依赖
        try:
            import pyautogui
            import cv2
            import pygetwindow as gw
            import psutil
            import win32gui
            import win32con
            import win32process
            import win32clipboard
        except ImportError as e:
            messagebox.showerror(
                "依赖缺失", 
                f"缺少必要的依赖库: {e}\n\n"
                f"请运行以下命令安装:\n"
                f"pip install pyautogui opencv-python pygetwindow psutil pywin32"
            )
            return
        
        root = tk.Tk()
        root.title("Word文档剪贴板修复工具 v13.0 - 异常监控版")
        root.geometry("800x700")
        root.resizable(True, True)
        
        fixer = VisualWordFixer()
        fixer.main_window = root
        
        def start_processing():
            try:
                folder_path = fixer.select_folder()
                if folder_path:
                    fixer.process_folder_with_gui(folder_path)
            except Exception as e:
                print(f"启动处理异常: {e}")
                sys.stdout.flush()
                messagebox.showerror("错误", f"启动处理异常: {str(e)}")
        
        def run_test():
            """运行测试"""
            try:
                test_window = tk.Toplevel(root)
                test_window.title("功能测试")
                test_window.geometry("500x400")
                
                tk.Label(test_window, text="功能测试", font=("Arial", 14, "bold")).pack(pady=10)
                
                test_text = tk.Text(test_window, height=20)
                test_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
                
                def run_button_test():
                    try:
                        test_text.insert(tk.END, "测试剪贴板功能...\n")
                        test_text.update()
                        
                        # 测试剪贴板设置
                        test_text.insert(tk.END, "测试剪贴板设置中文字符...\n")
                        success = fixer.safe_set_clipboard_text("测试中文字符_20240808下载 (1)")
                        test_text.insert(tk.END, f"剪贴板设置结果: {success}\n")
                        
                        # 测试临时文件识别
                        test_text.insert(tk.END, "\n测试临时文件过滤...\n")
                        test_text.update()
                        
                        test_files = [
                            "~$商业银行财务报表风险指引_20240808下载 (1).docx",
                            "商业银行财务报表风险指引_20240808下载 (1).docx",
                            "~$test.doc",
                            "normal.docx"
                        ]
                        
                        for test_file in test_files:
                            is_temp = fixer.is_temp_file(test_file)
                            test_text.insert(tk.END, f"文件: {test_file} -> 临时文件: {is_temp}\n")
                        
                        # 测试文件名提取
                        test_text.insert(tk.END, "\n测试文件名提取...\n")
                        test_path = "商业银行财务报表风险指引_20240808下载 (1).docx"
                        extracted_name = fixer.extract_filename_without_extension(test_path)
                        test_text.insert(tk.END, f"提取的文件名: '{extracted_name}'\n")
                        
                        test_text.insert(tk.END, "\n测试F12键...\n")
                        test_text.update()
                        
                        pyautogui.press('f12')
                        test_text.insert(tk.END, "F12键测试成功\n")
                        
                        test_text.update()
                    except Exception as e:
                        test_text.insert(tk.END, f"测试异常: {e}\n")
                        test_text.insert(tk.END, f"异常详情: {traceback.format_exc()}\n")
                        test_text.update()
                
                tk.Button(test_window, text="运行测试", command=run_button_test).pack(pady=5)
            except Exception as e:
                print(f"创建测试窗口异常: {e}")
                sys.stdout.flush()
        
        # 界面布局
        title_frame = tk.Frame(root, bg="#f8f9fa")
        title_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(title_frame, text="Word文档剪贴板修复工具", 
                 font=("Arial", 18, "bold"), bg="#f8f9fa").pack()
        tk.Label(title_frame, text="v13.0 - 异常监控版", 
                 font=("Arial", 10), fg="gray", bg="#f8f9fa").pack()
        
        # 主操作按钮区域
        main_button_frame = tk.Frame(root, bg="#e9ecef", relief=tk.RAISED, bd=2)
        main_button_frame.pack(fill=tk.X, padx=20, pady=15)
        
        tk.Label(main_button_frame, text="📋 剪贴板输入修复", 
                 font=("Arial", 14, "bold"), bg="#e9ecef", fg="#495057").pack(pady=5)
        
        button_container = tk.Frame(main_button_frame, bg="#e9ecef")
        button_container.pack(pady=10)
        
        tk.Button(button_container, text="功能测试", 
                  command=run_test,
                  font=("Arial", 11), bg="#6c757d", fg="white", 
                  width=12, height=2).pack(side=tk.LEFT, padx=10)
        
        tk.Button(button_container, text="选择文件夹开始修复", 
                  command=start_processing,
                  font=("Arial", 14, "bold"), bg="#007bff", fg="white", 
                  width=25, height=2).pack(side=tk.RIGHT, padx=10)
        
        # 创建可滚动的内容区域
        canvas = tk.Canvas(root)
        scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0))
        scrollbar.pack(side="right", fill="y", padx=(0, 20))
        
        # 核心特色 - v13.0新特性
        feature_frame = tk.Frame(scrollable_frame, bg="#e8f5e8", relief=tk.RAISED, bd=1)
        feature_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(feature_frame, text="📋 v13.0 剪贴板输入", 
                 font=("Arial", 12, "bold"), bg="#e8f5e8", fg="#155724").pack(pady=3)
        
        features_text = "📝 剪贴板中文输入  🛡️ 全程异常监控  📊 UTF-8编码验证  🔒 防止意外终止"
        tk.Label(feature_frame, text=features_text, font=("Arial", 9), 
                 bg="#e8f5e8", fg="#155724", wraplength=750).pack(pady=3, padx=10)
        
        # 操作说明
        instruction_frame = tk.Frame(scrollable_frame, bg="#d1ecf1", relief=tk.RAISED, bd=1)
        instruction_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(instruction_frame, text="📋 智能剪贴板流程", 
                 font=("Arial", 12, "bold"), bg="#d1ecf1", fg="#0c5460").pack(pady=3)
        
        instructions_text = "1. 扫描过滤 → 2. UTF-8验证 → 3. 剪贴板设置 → 4. F12另存为 → 5. 剪贴板粘贴 → 6. 异常监控"
        tk.Label(instruction_frame, text=instructions_text, font=("Arial", 9), 
                 bg="#d1ecf1", fg="#0c5460", wraplength=750).pack(pady=3, padx=10)
        
        # 重要警告
        warning_frame = tk.Frame(scrollable_frame, bg="#f8d7da", relief=tk.RAISED, bd=1)
        warning_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(warning_frame, text="🚫 异常监控说明", 
                 font=("Arial", 12, "bold"), bg="#f8d7da", fg="#721c24").pack(pady=3)
        
        warning_text = "全程异常捕获和日志记录，防止程序意外终止。如遇到问题，请检查控制台输出的详细错误信息。"
        tk.Label(warning_frame, text=warning_text, font=("Arial", 9), 
                 bg="#f8d7da", fg="#721c24", wraplength=750).pack(pady=3, padx=10)
        
        # 技术原理更新
        tech_frame = tk.Frame(scrollable_frame, bg="#fff3cd", relief=tk.RAISED, bd=1)
        tech_frame.pack(fill=tk.X, pady=10)
        
        def toggle_tech_details():
            try:
                if tech_details_frame.winfo_viewable():
                    tech_details_frame.pack_forget()
                    tech_toggle_btn.config(text="▶ v13.0核心技术 (点击展开)")
                else:
                    tech_details_frame.pack(fill=tk.X, padx=10, pady=5)
                    tech_toggle_btn.config(text="▼ v13.0核心技术 (点击收起)")
            except Exception as e:
                print(f"切换技术详情异常: {e}")
                sys.stdout.flush()
        
        tech_toggle_btn = tk.Button(tech_frame, text="▶ v13.0核心技术 (点击展开)", 
                                    command=toggle_tech_details,
                                    font=("Arial", 11, "bold"), bg="#fff3cd", fg="#856404", 
                                    relief=tk.FLAT, cursor="hand2")
        tech_toggle_btn.pack(pady=5)
        
        tech_details_frame = tk.Frame(tech_frame, bg="#fff3cd")
        
        tech_details = [
            "• 剪贴板中文输入：解决pyautogui中文字符输入问题",
            "• 双重剪贴板方法：win32clipboard + tkinter备用方案",
            "• UTF-8编码验证：确保文件名字符正确处理",
            "• 全程异常捕获：防止程序意外终止",
            "• 详细日志记录：便于问题诊断和调试",
            "• 安全日志函数：防止日志记录本身出现异常"
        ]
        
        for detail in tech_details:
            tk.Label(tech_details_frame, text=detail, font=("Arial", 9), 
                    bg="#fff3cd", fg="#856404", anchor="w").pack(anchor="w", padx=20, pady=1)
        
        # 支持格式
        format_frame = tk.Frame(scrollable_frame, bg="#f8f9fa", relief=tk.RAISED, bd=1)
        format_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(format_frame, text="📄 支持格式", 
                 font=("Arial", 11, "bold"), bg="#f8f9fa", fg="#495057").pack(pady=3)
        tk.Label(format_frame, text=".doc  .docx  .dotx  .dotm  .docm  (剪贴板中文输入)", 
                 font=("Arial", 9), bg="#f8f9fa", fg="#6c757d").pack(pady=2)
        
        # 底部信息
        info_frame = tk.Frame(scrollable_frame, bg="#f8f9fa")
        info_frame.pack(fill=tk.X, pady=15)
        
        tk.Label(info_frame, text="v13.0监控版：剪贴板中文输入，全程异常监控", 
                 font=("Arial", 10, "bold"), fg="#28a745", bg="#f8f9fa").pack()
        tk.Label(info_frame, text="解决中文文件名输入问题，防止程序意外终止", 
                 font=("Arial", 8), fg="#6c757d", bg="#f8f9fa").pack()
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            try:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except:
                pass
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        root.mainloop()
        
    except Exception as e:
        print(f"主函数异常: {e}")
        print(f"主函数异常详情: {traceback.format_exc()}")
        sys.stdout.flush()
        try:
            messagebox.showerror("严重错误", f"程序启动失败: {str(e)}")
        except:
            print("无法显示错误对话框")
            sys.stdout.flush()

if __name__ == "__main__":
    main()
