#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import zipfile
import tempfile
import shutil
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

# 支持的 Office Open XML 文件扩展名
SUPPORTED_EXTS = (".docx", ".xlsx", ".pptx")

NS = {
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}
for p, uri in NS.items():
    ET.register_namespace(p, uri)

def ensure_empty_text(root, qname):
    """
    确保根节点下存在名为 qname 的元素，并将其文本置空。
    支持 "cp:lastModifiedBy" 或 "{ns}local" 两种形式。
    """
    elem = root.find(qname if "}" in qname else qname, NS)
    if elem is None:
        if qname.startswith("{"):
            elem = ET.SubElement(root, qname)
        else:
            pre, name = qname.split(":")
            elem = ET.SubElement(root, f"{{{NS[pre]}}}{name}")
    elem.text = ""
    return elem

def sanitize_core_xml(xml_bytes, clear_creator=True, remove_created=False, remove_modified=True):
    """
    修改 core.xml：
    - 清空 cp:lastModifiedBy（默认）
    - 可选清空 dc:creator（作者）
    - 可选删除 dcterms:created（创建时间）
    - 可选删除 dcterms:modified（修改时间）
    返回 bytes
    """
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        # core.xml 无法解析时返回原字节，避免破坏压缩包
        return xml_bytes

    # 清空上次编辑者
    ensure_empty_text(root, "cp:lastModifiedBy")

    # 清空作者（创建者）
    if clear_creator:
        ensure_empty_text(root, "dc:creator")

    # 删除修改时间
    if remove_modified:
        node = root.find("dcterms:modified", NS)
        if node is not None:
            root.remove(node)

    # 删除创建时间（可选）
    if remove_created:
        node = root.find("dcterms:created", NS)
        if node is not None:
            root.remove(node)

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)

def process_ooxml(pkg_path, clear_creator=True, remove_created=False, remove_modified=True, keep_timestamps=True):
    """
    处理 OOXML 包（docx/xlsx/pptx）：替换 docProps/core.xml 内容。
    """
    if not os.path.isfile(pkg_path):
        raise FileNotFoundError(f"文件不存在: {pkg_path}")
    if not pkg_path.lower().endswith(SUPPORTED_EXTS):
        raise ValueError(f"仅支持 {', '.join(SUPPORTED_EXTS)} 文件")

    with zipfile.ZipFile(pkg_path, "r") as zin:
        entries = zin.infolist()
        data_map = {}
        has_core = False
        for info in entries:
            data = zin.read(info.filename)
            if info.filename == "docProps/core.xml":
                has_core = True
                data = sanitize_core_xml(
                    data,
                    clear_creator=clear_creator,
                    remove_created=remove_created,
                    remove_modified=remove_modified,
                )
            data_map[info.filename] = (info, data)

    # 如果没有 core.xml，创建一个最小 core.xml
    if not has_core:
        core_root = ET.Element(f"{{{NS['cp']}}}coreProperties")
        ET.register_namespace("cp", NS["cp"])
        ET.register_namespace("dc", NS["dc"])
        ET.register_namespace("dcterms", NS["dcterms"])
        ET.register_namespace("xsi", NS["xsi"])
        ensure_empty_text(core_root, "cp:lastModifiedBy")
        if clear_creator:
            ensure_empty_text(core_root, "dc:creator")
        core_bytes = ET.tostring(core_root, encoding="utf-8", xml_declaration=True)
        zi_new = zipfile.ZipInfo("docProps/core.xml")
        zi_new.compress_type = zipfile.ZIP_DEFLATED
        data_map["docProps/core.xml"] = (zi_new, core_bytes)

    dir_name = os.path.dirname(pkg_path)
    fd, tmp_path = tempfile.mkstemp(suffix=os.path.splitext(pkg_path)[1], dir=dir_name or None)
    os.close(fd)

    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for filename, (info, data) in data_map.items():
                zi = zipfile.ZipInfo(filename)
                if keep_timestamps and hasattr(info, "date_time"):
                    zi.date_time = info.date_time
                    zi.external_attr = getattr(info, "external_attr", 0)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data)
        shutil.move(tmp_path, pkg_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise

def collect_targets_via_dialog():
    """
    弹窗选择处理对象：
    - 先弹出多选文件对话框（可选）
    - 再询问是否选择一个目录进行递归处理（可选）
    返回绝对路径列表（文件）与可选目录路径
    """
    root = tk.Tk()
    root.withdraw()
    root.update()

    file_paths = filedialog.askopenfilenames(
        title="选择要处理的 Office 文件（可多选）",
        filetypes=[("Office 文档", "*.docx *.xlsx *.pptx"), ("Word", "*.docx"), ("Excel", "*.xlsx"), ("PowerPoint", "*.pptx")],
    )
    file_paths = list(file_paths) if file_paths else []

    dir_path = None
    if messagebox.askyesno("选择目录", "是否还要选择一个目录进行递归处理?"):
        dir_path = filedialog.askdirectory(title="选择包含 Office 文档的目录")
        if not dir_path:
            dir_path = None

    root.destroy()
    return file_paths, dir_path

def choose_mode_dialog():
    """
    弹出模式选择，返回 (clear_creator, remove_created, remove_modified)
    1) 清空上次编辑者与作者，删除修改时间，保留创建时间
    2) 仅清空上次编辑者，保留作者，删除修改时间
    3) 清空上次编辑者与作者，删除修改时间与创建时间
    """
    root = tk.Tk()
    root.withdraw()
    root.update()

    msg = (
        "选择处理模式：\n\n"
        "1) 清空上次编辑者 与 作者；删除修改时间；保留创建时间\n"
        "2) 仅清空上次编辑者；保留作者；删除修改时间\n"
        "3) 清空上次编辑者 与 作者；删除修改时间 与 创建时间\n"
        "\n请输入 1 / 2 / 3："
    )

    while True:
        choice = simpledialog.askstring("选择模式", msg, parent=root)
        if choice is None:
            root.destroy()
            return None
        choice = choice.strip()
        if choice in ("1", "2", "3"):
            break
        messagebox.showerror("输入错误", "请输入 1、2 或 3。")

    root.destroy()

    if choice == "1":
        return True, False, True   # clear_creator, remove_created, remove_modified
    if choice == "2":
        return False, False, True
    if choice == "3":
        return True, True, True

def walk_and_process(targets, clear_creator, remove_created, remove_modified):
    """
    处理文件列表与目录（递归）
    """
    total = 0
    ok = 0
    for p in targets:
        if os.path.isfile(p):
            name = os.path.basename(p)
            if p.lower().endswith(SUPPORTED_EXTS) and not name.startswith("~$"):
                total += 1
                try:
                    process_ooxml(p, clear_creator, remove_created, remove_modified)
                    ok += 1
                    print(f"已清理: {p}")
                except Exception as e:
                    print(f"清理失败: {p} -> {e}")
        elif os.path.isdir(p):
            for root, _, files in os.walk(p):
                for name in files:
                    if name.lower().endswith(SUPPORTED_EXTS) and not name.startswith("~$"):
                        path = os.path.join(root, name)
                        total += 1
                        try:
                            process_ooxml(path, clear_creator, remove_created, remove_modified)
                            ok += 1
                            print(f"已清理: {path}")
                        except Exception as e:
                            print(f"清理失败: {path} -> {e}")
    return total, ok

def main():
    try:
        # 选择目标
        files, dir_path = collect_targets_via_dialog()
        if not files and not dir_path:
            messagebox.showinfo("提示", "未选择任何文件或目录，已取消。")
            return

        # 选择模式
        mode = choose_mode_dialog()
        if mode is None:
            messagebox.showinfo("提示", "已取消。")
            return
        clear_creator, remove_created, remove_modified = mode

        targets = []
        targets.extend(files)
        if dir_path:
            targets.append(dir_path)

        total, ok = walk_and_process(targets, clear_creator, remove_created, remove_modified)

        # 汇总结果
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("完成", f"处理完成。\n成功: {ok} / {total}")
        root.destroy()
    except Exception as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("错误", f"处理失败：{e}")
        root.destroy()
        raise

if __name__ == "__main__":
    # 便于后续用 PyInstaller 打包为 GUI 程序
    if getattr(sys, "frozen", False):
        pass
    main()
