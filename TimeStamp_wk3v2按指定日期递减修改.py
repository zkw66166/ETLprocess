#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import random
import shutil
import zipfile
import tempfile
import datetime
from typing import List, Tuple, Set

IS_WINDOWS = os.name == "nt"

# 依赖
if IS_WINDOWS:
    import pywintypes
    import win32con
    import win32file

try:
    from lxml import etree as ET
except Exception:
    ET = None

OOXML_EXTS = {".docx", ".xlsx", ".pptx"}
EXCLUDE_EXTS: Set[str] = {
    ".exe",".dll",".sys",".bat",".cmd",".com",".msi",
    ".vbs",".vbe",".ps1",".psm1",".psd1",".wsf",".wsh",
    ".sh",".bin",".out",
    ".py",".pyw",".pyc",".pyo",".pyd",
    ".rb",".pl",".pm",".php",".js",".mjs",".cjs",".ts",
    ".java",".class",".jar",".war",".ear",
    ".go",".rs",".c",".cpp",".h",".hpp",".cs",
    ".swift",".kt",".kts",".lua",".r",".sql",
}

def is_target_file(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() not in EXCLUDE_EXTS

def parse_local_ts(s: str) -> float:
    s = (s or "").strip()
    if not s:
        return time.time()
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(s, f)
            if f == "%Y-%m-%d":
                dt = dt.replace(hour=0, minute=0, second=0)
            return dt.timestamp()
        except Exception:
            pass
    raise ValueError("时间格式错误，示例：2025-10-15 08:23:31")

# ===== 时间窗口（强制） =====
WINDOW_START = datetime.time(7, 0, 0)      # 07:00:00
WINDOW_END   = datetime.time(23, 51, 59)   # 23:51:59

def clamp_time_to_window(t: datetime.time) -> datetime.time:
    if t < WINDOW_START:
        return WINDOW_START
    if t > WINDOW_END:
        return WINDOW_END
    return t

def ensure_ts_in_window(ts: float) -> float:
    dt = datetime.datetime.fromtimestamp(ts)
    t_fixed = clamp_time_to_window(dt.time())
    if t_fixed == dt.time():
        return ts
    return datetime.datetime.combine(dt.date(), t_fixed).timestamp()

def random_time_within_window() -> datetime.time:
    s = WINDOW_START.hour*3600 + WINDOW_START.minute*60 + WINDOW_START.second
    e = WINDOW_END.hour*3600 + WINDOW_END.minute*60 + WINDOW_END.second
    r = random.randint(s, e)
    return datetime.time(r//3600, (r%3600)//60, r%60)

def random_second_decrement() -> float:
    return random.uniform(1.0, 5.0)

# ===== SetFileTime 封装（关键修复：使用本地时间） =====
def _pytime_from_unix_ts(ts: float) -> "pywintypes.Time":
    # 必须用本地时区，否则会产生 +/− 时区偏移
    # 注意：不要用 utcfromtimestamp
    return pywintypes.Time(datetime.datetime.fromtimestamp(ts))

def set_fs_times_windows(path: str, ts: float):
    ts = ensure_ts_in_window(ts)
    flags = win32con.FILE_ATTRIBUTE_NORMAL
    if os.path.isdir(path):
        flags |= win32con.FILE_FLAG_BACKUP_SEMANTICS
    handle = win32file.CreateFile(
        path,
        win32con.GENERIC_WRITE,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        flags,
        None,
    )
    try:
        pytime = _pytime_from_unix_ts(ts)
        win32file.SetFileTime(handle, pytime, pytime, pytime)  # ctime, atime, mtime
    finally:
        handle.Close()

def set_fs_times_posix(path: str, ts: float):
    ts = ensure_ts_in_window(ts)
    os.utime(path, (ts, ts))

def set_fs_times(path: str, ts: float):
    ts = ensure_ts_in_window(ts)
    if IS_WINDOWS:
        set_fs_times_windows(path, ts)
    else:
        set_fs_times_posix(path, ts)

# ===== Office 内部属性 =====
def ts_local_to_iso_utc(ts_local: float) -> str:
    # 内部属性按 UTC 存储：先确保在窗口内（本地时间），再转换为 UTC 字符串
    ts_local = ensure_ts_in_window(ts_local)
    return datetime.datetime.utcfromtimestamp(ts_local).replace(microsecond=0).isoformat() + "Z"

def update_core_xml(core_xml: bytes, created_iso: str, modified_iso: str) -> bytes:
    if ET is not None:
        root = ET.fromstring(core_xml)
        def ensure(tag):
            q = "{http://purl.org/dc/terms/}" + tag
            el = root.find(q)
            if el is None:
                el = ET.SubElement(root, q)
            el.set("{http://www.w3.org/2001/XMLSchema-instance}type", "dcterms:W3CDTF")
            return el
        ensure("created").text = created_iso
        ensure("modified").text = modified_iso
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)
    else:
        import re
        txt = core_xml.decode("utf-8", errors="ignore")
        def repl(tag, val):
            pattern = rf"<dcterms:{tag}[^>]*>.*?</dcterms:{tag}>"
            replacement = f'<dcterms:{tag} xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:type="dcterms:W3CDTF">{val}</dcterms:{tag}>'
            if re.search(pattern, txt, flags=re.S):
                return re.sub(pattern, replacement, txt, flags=re.S)
            else:
                return txt.replace("</cp:coreProperties>", f"{replacement}</cp:coreProperties>")
        txt = repl("created", created_iso)
        txt = repl("modified", created_iso)
        return txt.encode("utf-8")

def set_ooxml_internal_times(path: str, ts_local: float):
    ts_local = ensure_ts_in_window(ts_local)
    created_iso = ts_local_to_iso_utc(ts_local)
    modified_iso = created_iso
    tmp_fd, tmp_zip = tempfile.mkstemp(suffix=".zip")
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(path, "r") as zin, zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            has_core = False
            for zinfo in zin.infolist():
                data = zin.read(zinfo.filename)
                if zinfo.filename == "docProps/core.xml":
                    has_core = True
                    data = update_core_xml(data, created_iso, modified_iso)
                zout.writestr(zinfo, data)
            if not has_core:
                core_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dcterms:created xsi:type="dcterms:W3CDTF">{created_iso}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{modified_iso}</dcterms:modified>
</cp:coreProperties>'''
                zout.writestr("docProps/core.xml", core_xml.encode("utf-8"))
        shutil.move(tmp_zip, path)
    finally:
        if os.path.exists(tmp_zip):
            try: os.remove(tmp_zip)
            except Exception: pass

def maybe_set_office_internal(path: str, ts_local: float):
    ext = os.path.splitext(path)[1].lower()
    if ext in OOXML_EXTS:
        set_ooxml_internal_times(path, ts_local)

# ===== 批处理流程（顺序关键，且全程窗口内） =====
def list_files_and_dirs(root: str):
    files, dirs = [], []
    dirs.append(root)
    for r, dnames, fnames in os.walk(root):
        for d in dnames:
            dirs.append(os.path.join(r, d))
        for f in fnames:
            p = os.path.join(r, f)
            if is_target_file(p):
                files.append(p)
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    dirs.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return files, dirs

def apply_in_batches(paths: List[str], start_ts: float, touch_internal: bool):
    total = len(paths)
    ok = 0
    fails: List[Tuple[str, str]] = []
    if total == 0: return 0,0,fails

    start_ts = ensure_ts_in_window(start_ts)
    start_dt = datetime.datetime.fromtimestamp(start_ts)
    first_time_of_day = clamp_time_to_window(start_dt.time())
    current_date = start_dt.date()

    i = 0
    batch_no = 1
    while i < total:
        batch_size = min(80 if batch_no == 1 else random.randint(80,150), total - i)
        if batch_no > 1:
            current_date -= datetime.timedelta(days=1)

        batch_tod = first_time_of_day if batch_no == 1 else random_time_within_window()
        cursor_ts = datetime.datetime.combine(current_date, batch_tod).timestamp()
        cursor_ts = ensure_ts_in_window(cursor_ts)

        left = batch_size
        processed = 0
        while left > 0:
            seg = min(random.randint(1,4), left)
            for k in range(seg):
                path = paths[i + processed + k]
                t = ensure_ts_in_window(cursor_ts - random_second_decrement())
                try:
                    set_fs_times(path, t)
                    if touch_internal and os.path.isfile(path):
                        maybe_set_office_internal(path, t)
                    set_fs_times(path, t)
                    ok += 1
                except Exception as e:
                    fails.append((path, f"{e.__class__.__name__}: {e}"))
                cursor_ts = t
            cursor_ts = ensure_ts_in_window(cursor_ts - 60)
            processed += seg
            left -= seg

        i += batch_size
        batch_no += 1

    return total, ok, fails

def main():
    print("批量修改 Office 内部属性，并确保 Windows 的 ctime/mtime/atime 均在 07:00:00~23:51:59。")
    root = sys.argv[1] if len(sys.argv) > 1 else input("请输入目标文件夹路径：").strip().strip('"').strip("'")
    if not root or not os.path.isdir(root):
        print("无效路径"); sys.exit(1)
    start_ts = parse_local_ts(input("请输入起始时间（留空为当前，如 2025-10-15 08:23:31）："))

    files, dirs = list_files_and_dirs(os.path.abspath(root))
    print(f"将处理文件 {len(files)} 个，目录 {len(dirs)} 个。开始执行...")

    ftot, fok, ffails = apply_in_batches(files, start_ts, touch_internal=True)
    dtot, dok, dfails = apply_in_batches(dirs, start_ts, touch_internal=False)

    tot = ftot + dtot
    ok = fok + dok
    fails = ffails + dfails

    print("完成。")
    print(f"总数：{tot}，成功：{ok}，失败：{len(fails)}")
    if fails:
        print("失败明细：")
        for p, r in fails:
            print(f"- {p} | {r}")
    sys.exit(0 if not fails else 2)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n用户中断。")
        sys.exit(130)
