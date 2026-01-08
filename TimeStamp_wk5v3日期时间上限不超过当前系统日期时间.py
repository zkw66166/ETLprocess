import os
import sys
import time
import shutil
import zipfile
import tempfile
import datetime
import argparse
import contextlib
import stat as pystat
from datetime import datetime as dt, timezone, timedelta
from typing import Optional

# ----------------- 依赖检测 -----------------
try:
    import pywintypes  # type: ignore
    import win32con    # type: ignore
    import win32file   # type: ignore
except Exception:
    pywintypes = None
    win32con = None
    win32file = None

try:
    import win32com.client  # type: ignore
except Exception:
    win32com = None

try:
    import pypff  # type: ignore
except Exception:
    pypff = None

OOXML_EXT = {".docx", ".xlsx", ".pptx"}
OLE_EXT = {".doc", ".xls", ".ppt"}
MSG_EXT = {".msg"}  # 仅占位，实际不改

# ----------------- CLI -----------------
def parse_args():
    p = argparse.ArgumentParser(description="批量调整指定目录及其子目录和文件的创建/修改/访问时间（仅变更日期，保留时分秒，且不超过当前系统时间）")
    p.add_argument("--path", help="目标目录路径")
    p.add_argument("--months", type=int, help="要增加的月数（可为负）")
    p.add_argument("--days", type=int, default=None, help="在月份基础上再增加的天数（可为负，不填则交互时默认 0）")
    p.add_argument("--ole", choices=["on", "off"], default="off", help="是否修改 OLE 文档内部属性（默认 off）")
    args = p.parse_args()
    return args

# ----------------- 日期计算工具 -----------------
def add_months_keep_time(local_dt: dt, months: int) -> dt:
    year = local_dt.year + (local_dt.month - 1 + months) // 12
    month = (local_dt.month - 1 + months) % 12 + 1
    day = local_dt.day
    if month == 12:
        next_month_first = dt(year + 1, 1, 1)
    else:
        next_month_first = dt(year, month + 1, 1)
    last_day = (next_month_first - timedelta(days=1)).day
    day = min(day, last_day)
    return dt(year, month, day, local_dt.hour, local_dt.minute, local_dt.second, local_dt.microsecond)

def clamp_to_now(local_dt: dt) -> dt:
    now = dt.now()
    return local_dt if local_dt <= now else now

def add_months_and_days_keep_time_capped(local_dt: dt, months: int, days: int) -> dt:
    # 先加月（保留时分秒）
    after_months = add_months_keep_time(local_dt, months)

    # 若加月后的“日期”超过今天，则用“今天 + 原时分秒”
    today = dt.now().date()
    if after_months.date() > today:
        after_months = dt(
            today.year, today.month, today.day,
            local_dt.hour, local_dt.minute, local_dt.second, local_dt.microsecond
        )

    # 再加天
    after_days = after_months + timedelta(days=days)

    # 最终不超过当前时刻
    return clamp_to_now(after_days)

def to_local_datetime_from_timestamp(ts: float) -> dt:
    return dt.fromtimestamp(ts)

def local_datetime_to_timestamp(local_dt: dt) -> float:
    return time.mktime(local_dt.timetuple()) + local_dt.microsecond / 1_000_000.0

# ----------------- 文件/目录 时间设置（Windows 优选） -----------------
def set_file_times_windows(path: str, created_ts: float, modified_ts: float, accessed_ts: float) -> None:
    # 无 pywin32 时退化为仅设置 atime/mtime（文件与目录都适用）
    if not (win32file and pywintypes and win32con):
        os.utime(path, (accessed_ts, modified_ts))
        return

    attrs = win32con.FILE_ATTRIBUTE_NORMAL
    flags = 0
    try:
        existing = win32file.GetFileAttributes(path)
        if existing & win32con.FILE_ATTRIBUTE_DIRECTORY:
            flags |= win32con.FILE_FLAG_BACKUP_SEMANTICS
    except Exception:
        pass

    handle = win32file.CreateFile(
        path,
        win32con.GENERIC_WRITE,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        attrs | flags,
        None
    )
    try:
        def to_filetime(ts: float):
            return pywintypes.Time(dt.fromtimestamp(ts))
        win32file.SetFileTime(
            handle,
            to_filetime(created_ts),
            to_filetime(accessed_ts),
            to_filetime(modified_ts)
        )
    finally:
        handle.Close()

# ----------------- Office OOXML 文档属性处理 -----------------
def update_ooxml_core_properties(file_path: str, new_created_local: dt, new_modified_local: dt):
    def to_utc_iso(local_dt: dt) -> str:
        local_ts = local_datetime_to_timestamp(local_dt)
        utc_dt = dt.utcfromtimestamp(local_ts).replace(tzinfo=timezone.utc)
        return utc_dt.isoformat().replace("+00:00", "Z")

    created_iso = to_utc_iso(new_created_local)
    modified_iso = to_utc_iso(new_modified_local)

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=os.path.splitext(file_path)[1])
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(file_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            core_xml_found = False
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.lower() == "docprops/core.xml":
                    core_xml_found = True
                    text = data.decode('utf-8', errors='ignore')
                    import re
                    def upsert_tag(txt: str, tag: str, value: str) -> str:
                        pattern = rf"(<dcterms:{tag}[^>]*>)(.*?)(</dcterms:{tag}>)"
                        if re.search(pattern, txt, flags=re.IGNORECASE | re.DOTALL):
                            return re.sub(pattern, rf"\1{value}\3", txt, flags=re.IGNORECASE | re.DOTALL)
                        else:
                            insert_pattern = r"(</cp:coreProperties\s*>)"
                            insertion = f"<dcterms:{tag} xsi:type=\"dcterms:W3CDTF\">{value}</dcterms:{tag}>"
                            return re.sub(insert_pattern, insertion + r"\1", txt, flags=re.IGNORECASE)
                    text = upsert_tag(text, "created", created_iso)
                    text = upsert_tag(text, "modified", modified_iso)
                    data = text.encode('utf-8')
                zout.writestr(item, data)
            if not core_xml_found:
                core_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:dcmitype="http://purl.org/dc/dcmitype/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dcterms:created xsi:type="dcterms:W3CDTF">{created_iso}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{modified_iso}</dcterms:modified>
</cp:coreProperties>'''
                zout.writestr("docProps/core.xml", core_xml.encode('utf-8'))
        shutil.move(tmp_path, file_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

# ----------------- OLE（.doc/.xls/.ppt）属性处理（可选开关） -----------------
OLE_CTX = {"word": None, "excel": None, "ppt": None, "ok": False}

def try_short_path(path: str) -> str:
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.kernel32.GetShortPathNameW(path, buf, 260):
            return buf.value or path
    except Exception:
        pass
    return path

def ensure_writable(path: str):
    try:
        attrs = os.stat(path).st_mode
        if not (attrs & pystat.S_IWRITE):
            os.chmod(path, attrs | pystat.S_IWRITE)
    except Exception:
        pass

def init_ole_context(enable_ole: bool):
    global OLE_CTX
    if not enable_ole:
        return
    if not win32com:
        print("[提示] 未检测到 win32com，跳过 OLE 内部属性修改。")
        return
    try:
        from win32com.client import gencache, makepy
        with contextlib.suppress(Exception):
            makepy.main(["-i", "Microsoft Word*Object Library"])
        with contextlib.suppress(Exception):
            makepy.main(["-i", "Microsoft Excel*Object Library"])
        with contextlib.suppress(Exception):
            makepy.main(["-i", "Microsoft PowerPoint*Object Library"])

        OLE_CTX["word"] = win32com.client.gencache.EnsureDispatch("Word.Application")
        OLE_CTX["word"].Visible = False
        OLE_CTX["excel"] = win32com.client.gencache.EnsureDispatch("Excel.Application")
        OLE_CTX["excel"].Visible = False
        with contextlib.suppress(Exception):
            OLE_CTX["ppt"] = win32com.client.gencache.EnsureDispatch("PowerPoint.Application")
        OLE_CTX["ok"] = True
        print("[信息] 已初始化 Office COM，上述 OLE 内部属性将尝试修改。")
    except Exception as e:
        print(f"[提示] 初始化 Office COM 失败，跳过 OLE 内部属性修改：{e}")
        OLE_CTX = {"word": None, "excel": None, "ppt": None, "ok": False}

def close_ole_context():
    for app in ("word", "excel", "ppt"):
        try:
            obj = OLE_CTX.get(app)
            if obj:
                obj.Quit()
        except Exception:
            pass
    OLE_CTX.update({"word": None, "excel": None, "ppt": None, "ok": False})

def update_ole_properties_via_com(file_path: str, new_created_local: dt, new_modified_local: dt):
    if not OLE_CTX.get("ok"):
        return
    ext = os.path.splitext(file_path)[1].lower()
    path = try_short_path(file_path)
    ensure_writable(path)

    if ext == ".doc":
        try:
            word = OLE_CTX["word"]
            with contextlib.suppress(Exception):
                word.DisplayAlerts = 0
            doc = word.Documents.Open(FileName=path, ReadOnly=False, AddToRecentFiles=False, Visible=False)
            props = doc.BuiltInDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = new_created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = new_modified_local
            doc.Save()
            doc.Close(SaveChanges=False)
        except Exception as e:
            print(f"[警告] 修改 OLE 属性失败(Word): {file_path} -> {e}")

    elif ext == ".xls":
        try:
            excel = OLE_CTX["excel"]
            with contextlib.suppress(Exception):
                excel.DisplayAlerts = False
            wb = excel.Workbooks.Open(Filename=path, ReadOnly=False, UpdateLinks=False, AddToMru=False, Editable=True)
            props = wb.BuiltinDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = new_created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = new_modified_local
            wb.Save()
            wb.Close(SaveChanges=False)
        except Exception as e:
            print(f"[警告] 修改 OLE 属性失败(Excel): {file_path} -> {e}")

    elif ext == ".ppt" and OLE_CTX.get("ppt"):
        try:
            ppt = OLE_CTX["ppt"]
            pres = ppt.Presentations.Open(path, WithWindow=False, ReadOnly=False)
            props = pres.BuiltInDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = new_created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = new_modified_local
            pres.Save()
            pres.Close()
        except Exception as e:
            print(f"[警告] 修改 OLE 属性失败(PowerPoint): {file_path} -> {e}")

# ----------------- .msg 邮件（占位，不改内部） -----------------
def update_msg_properties(file_path: str, new_created_local: dt, new_modified_local: dt):
    if not pypff:
        return

# ----------------- 公共计算 -----------------
def add_months_and_days_for_all_capped(c_local: dt, m_local: dt, a_local: dt, months: int, days: int):
    return (
        add_months_and_days_keep_time_capped(c_local, months, days),
        add_months_and_days_keep_time_capped(m_local, months, days),
        add_months_and_days_keep_time_capped(a_local, months, days),
    )

# ----------------- 单个文件处理 -----------------
def process_file(path: str, add_months_val: int, add_days_val: int, enable_ole: bool):
    try:
        st = os.stat(path)
        created_ts = st.st_ctime
        modified_ts = st.st_mtime
        accessed_ts = st.st_atime

        created_local = to_local_datetime_from_timestamp(created_ts)
        modified_local = to_local_datetime_from_timestamp(modified_ts)
        accessed_local = to_local_datetime_from_timestamp(accessed_ts)

        new_created_local, new_modified_local, new_accessed_local = add_months_and_days_for_all_capped(
            created_local, modified_local, accessed_local, add_months_val, add_days_val
        )

        new_created_ts = local_datetime_to_timestamp(new_created_local)
        new_modified_ts = local_datetime_to_timestamp(new_modified_local)
        new_accessed_ts = local_datetime_to_timestamp(new_accessed_local)

        ext = os.path.splitext(path)[1].lower()
        if ext in OOXML_EXT:
            update_ooxml_core_properties(path, new_created_local, new_modified_local)
        elif enable_ole and ext in OLE_EXT:
            update_ole_properties_via_com(path, new_created_local, new_modified_local)
        elif ext in MSG_EXT:
            update_msg_properties(path, new_created_local, new_modified_local)

        set_file_times_windows(path, new_created_ts, new_modified_ts, new_accessed_ts)
        print(f"OK  FILE {path}")
    except Exception as e:
        print(f"FAIL FILE {path} -> {e}")

# ----------------- 单个目录处理 -----------------
def process_directory(path: str, add_months_val: int, add_days_val: int):
    try:
        st = os.stat(path)
        created_ts = st.st_ctime
        modified_ts = st.st_mtime
        accessed_ts = st.st_atime

        created_local = to_local_datetime_from_timestamp(created_ts)
        modified_local = to_local_datetime_from_timestamp(modified_ts)
        accessed_local = to_local_datetime_from_timestamp(accessed_ts)

        new_created_local, new_modified_local, new_accessed_local = add_months_and_days_for_all_capped(
            created_local, modified_local, accessed_local, add_months_val, add_days_val
        )

        new_created_ts = local_datetime_to_timestamp(new_created_local)
        new_modified_ts = local_datetime_to_timestamp(new_modified_local)
        new_accessed_ts = local_datetime_to_timestamp(new_accessed_local)

        set_file_times_windows(path, new_created_ts, new_modified_ts, new_accessed_ts)
        print(f"OK  DIR  {path}")
    except Exception as e:
        print(f"FAIL DIR  {path} -> {e}")

# ----------------- 主程序 -----------------
def main():
    if os.name != "nt":
        print("警告：此脚本主要面向 Windows。非 Windows 环境下无法设置创建时间，且 Office COM 不可用。")

    args = parse_args()

    target_dir = args.path
    months = args.months
    days = args.days
    enable_ole = (args.ole == "on")

    # 交互式补全参数
    if not target_dir:
        target_dir = input("请输入目标目录路径：").strip().strip('"')

    if months is None:
        try:
            months = int(input("请输入要增加的月数（可为负数）：").strip())
        except Exception:
            print("月数需为整数。")
            return

    if days is None:
        raw = input("请输入要增加的天数（可为负数，默认 0）：").strip()
        if raw == "":
            days = 0
        else:
            try:
                days = int(raw)
            except Exception:
                print("天数需为整数。")
                return

    if not target_dir:
        print("未输入目录，退出。")
        return
    if not os.path.isdir(target_dir):
        print("目录不存在或不可访问。")
        return

    if win32file is None:
        print("提示：缺少 pywin32 或未在 Windows 上运行，将无法修改创建时间（仅能改访问/修改时间）。")

    if enable_ole and not win32com:
        print("提示：未检测到 win32com，OLE 内部属性修改将被跳过。")

    # 初始化 OLE（如果开启）
    init_ole_context(enable_ole)

    file_count = 0
    dir_count = 0

    # 第一遍：处理所有文件
    print("开始处理文件（第一遍，仅文件）...")
    for root, dirs, files in os.walk(target_dir):
        for name in files:
            path = os.path.join(root, name)
            process_file(path, months, days, enable_ole)
            file_count += 1

    # 第二遍：处理所有目录（自底向上），包括目标根目录
    print("开始处理目录（第二遍，自底向上）...")
    for root, dirs, files in os.walk(target_dir, topdown=False):
        for d in dirs:
            dir_path = os.path.join(root, d)
            process_directory(dir_path, months, days)
            dir_count += 1
        process_directory(root, months, days)
        dir_count += 1

    # 关闭 OLE
    close_ole_context()

    print(f"处理完成：文件 {file_count} 个，目录 {dir_count} 个（包含目标根目录）")

if __name__ == "__main__":
    main()
