#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import zipfile
import tempfile
import shutil
import xml.etree.ElementTree as ET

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
    qname 示例：{namespace}localname
    返回该元素对象。
    """
    prefix, local = None, None  # 仅注释用途
    elem = root.find(qname if "}" in qname else qname, NS)
    if elem is None:
        # 解析 namespace
        if qname.startswith("{"):
            elem = ET.SubElement(root, qname)
        else:
            # 支持 "cp:lastModifiedBy" 形式
            pre, name = qname.split(":")
            elem = ET.SubElement(root, f"{{{NS[pre]}}}{name}")
    elem.text = ""
    return elem

def sanitize_core_xml(xml_bytes, clear_creator=True, remove_created=False, remove_modified=True):
    """
    修改 core.xml：
    - 清空 cp:lastModifiedBy（默认）
    - 清空 dc:creator（默认）
    - 删除 dcterms:modified（默认）
    - 可选删除 dcterms:created
    返回 bytes
    """
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        # core.xml 异常时直接返回原内容，避免破坏文档
        return xml_bytes

    # 清空上次编辑者
    ensure_empty_text(root, "cp:lastModifiedBy")

    # 可选：清空作者（创建者）
    if clear_creator:
        ensure_empty_text(root, "dc:creator")

    # 删除修改时间
    if remove_modified:
        node = root.find("dcterms:modified", NS)
        if node is not None:
            root.remove(node)

    # 可选：删除创建时间
    if remove_created:
        node = root.find("dcterms:created", NS)
        if node is not None:
            root.remove(node)

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)

def process_docx(docx_path, clear_creator=True, remove_created=False, remove_modified=True, keep_timestamps=True):
    """
    打开 docx，替换 docProps/core.xml 内容。
    """
    if not os.path.isfile(docx_path):
        raise FileNotFoundError(f"文件不存在: {docx_path}")
    if not docx_path.lower().endswith(".docx"):
        raise ValueError("仅支持 .docx 文件")

    with zipfile.ZipFile(docx_path, "r") as zin:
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

    # 如果没有 core.xml，创建一个最小 core.xml 并写入
    if not has_core:
        # 构造最小 core.xml
        core_root = ET.Element(f"{{{NS['cp']}}}coreProperties")
        ET.register_namespace("cp", NS["cp"])
        ET.register_namespace("dc", NS["dc"])
        ET.register_namespace("dcterms", NS["dcterms"])
        ET.register_namespace("xsi", NS["xsi"])
        ensure_empty_text(core_root, "cp:lastModifiedBy")
        if clear_creator:
            ensure_empty_text(core_root, "dc:creator")
        core_bytes = ET.tostring(core_root, encoding="utf-8", xml_declaration=True)
        # 伪造一个 ZipInfo
        zi = zipfile.ZipInfo("docProps/core.xml")
        zi.compress_type = zipfile.ZIP_DEFLATED
        data_map["docProps/core.xml"] = (zi, core_bytes)

    dir_name = os.path.dirname(docx_path)
    fd, tmp_path = tempfile.mkstemp(suffix=".docx", dir=dir_name)
    os.close(fd)

    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for filename, (info, data) in data_map.items():
                if isinstance(info, zipfile.ZipInfo) and hasattr(info, "date_time"):
                    zi = zipfile.ZipInfo(filename)
                    if keep_timestamps and hasattr(info, "date_time"):
                        zi.date_time = info.date_time
                        zi.external_attr = getattr(info, "external_attr", 0)
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    zout.writestr(zi, data)
                else:
                    zout.writestr(filename, data)
        shutil.move(tmp_path, docx_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise

def walk_and_process(target, clear_creator=True, remove_created=False, remove_modified=True):
    """
    递归处理目录或处理单个文件
    """
    if os.path.isfile(target):
        process_docx(
            target,
            clear_creator=clear_creator,
            remove_created=remove_created,
            remove_modified=remove_modified,
        )
        print(f"已清理: {target}")
        return

    processed = 0
    for root, _, files in os.walk(target):
        for name in files:
            if name.lower().endswith(".docx") and not name.startswith("~$"):
                path = os.path.join(root, name)
                try:
                    process_docx(
                        path,
                        clear_creator=clear_creator,
                        remove_created=remove_created,
                        remove_modified=remove_modified,
                    )
                    print(f"已清理: {path}")
                    processed += 1
                except Exception as e:
                    print(f"清理失败: {path} -> {e}")
    if processed == 0:
        print("未发现可处理的 .docx 文件。")

def main():
    if len(sys.argv) < 2:
        print("用法: python clean_docx_core.py <文件或目录路径> [--keep-creator] [--remove-created] [--keep-created]")
        print("默认：清空 lastModifiedBy 和 creator，删除 modified，保留 created。")
        print("可选：")
        print("  --keep-creator    保留作者(创建者)不清空")
        print("  --remove-created  删除创建时间")
        print("  --keep-created    保留创建时间（默认已保留）")
        sys.exit(1)

    target = sys.argv[1]
    if not os.path.exists(target):
        print(f"路径不存在: {target}")
        sys.exit(1)

    keep_creator = "--keep-creator" in sys.argv[2:]
    remove_created = "--remove-created" in sys.argv[2:]
    if "--keep-created" in sys.argv[2:]:
        remove_created = False

    try:
        walk_and_process(
            target,
            clear_creator=not keep_creator,  # 默认清空作者；传入 --keep-creator 时不清空
            remove_created=remove_created,
            remove_modified=True,
        )
    except Exception as e:
        print(f"处理失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
