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
    import win32timezone  # type: ignore
    import pythoncom  # type: ignore
    from win32com.storagecon import ( # type: ignore
        STGM_READWRITE, STGM_SHARE_EXCLUSIVE, STGM_DIRECT,
        FMTID_SummaryInformation, PIDSI_CREATE_DTM, PIDSI_LASTSAVE_DTM
    )
    import win32com.client  # type: ignore
    HAVE_PYWIN32 = True
except Exception:
    pywintypes = None
    win32con = None
    win32file = None
    pythoncom = None
    win32com = None
    HAVE_PYWIN32 = False

try:
    import pypff  # type: ignore
except Exception:
    pypff = None

OOXML_EXT = {".docx", ".xlsx", ".pptx"}
OLE_EXT = {".doc", ".xls", ".ppt"}
MSG_EXT = {".msg"}  # 仅占位

# ----------------- 统计 -----------------
class Stats:
    def __init__(self):
        self.files_total = 0
        self.files_ts_ok = 0
        self.files_ts_fail = 0

        self.dirs_total = 0
        self.dirs_ts_ok = 0
        self.dirs_ts_fail = 0

        self.ooxml_total = 0
        self.ooxml_ok = 0
        self.ooxml_fail = 0

        self.ole_total = 0
        self.ole_ok = 0
        self.ole_fail = 0

    def print_summary(self):
        print("\n========== 汇总 ==========")
        print(f"Windows 时间戳：")
        print(f"  文件：总计 {self.files_total}，成功 {self.files_ts_ok}，失败 {self.files_ts_fail}")
        print(f"  目录：总计 {self.dirs_total}，成功 {self.dirs_ts_ok}，失败 {self.dirs_ts_fail}")
        print(f"文档内部属性：")
        print(f"  OOXML(.docx/.xlsx/.pptx)：总计 {self.ooxml_total}，成功 {self.ooxml_ok}，失败 {self.ooxml_fail}")
        print(f"  OLE(.doc/.xls/.ppt)：总计 {self.ole_total}，成功 {self.ole_ok}，失败 {self.ole_fail}")
        print("========== 结束 ==========\n")

STATS = Stats()

# ----------------- CLI -----------------
def parse_args():
    p = argparse.ArgumentParser(description="批量调整目录/文件时间（先加月后加天，保留时分秒，且不超过当前时刻），并同步更新 Office 文档内部创建/修改时间。")
    p.add_argument("--path", help="目标目录路径")
    p.add_argument("--months", type=int, help="增加的月数（可为负）")
    p.add_argument("--days", type=int, default=None, help="在月份基础上再增加的天数（可为负，默认0）")
    p.add_argument("--ole", choices=["on", "off"], default="on", help="是否修改 OLE 文档内部属性（.doc/.xls/.ppt）")
    args = p.parse_args()
    return args

# ----------------- 日期计算工具 -----------------
def add_months_keep_time(local_dt: dt, months: int) -> dt:
    year = local_dt.year + (local_dt.month - 1 + months) // 12
    month = (local_dt.month - 1 + months) % 12 + 1
    day = local_dt.day
    if month == 12:
        next_first = dt(year + 1, 1, 1)
    else:
        next_first = dt(year, month + 1, 1)
    last_day = (next_first - timedelta(days=1)).day
    day = min(day, last_day)
    return dt(year, month, day, local_dt.hour, local_dt.minute, local_dt.second, local_dt.microsecond)

def clamp_to_now(local_dt: dt) -> dt:
    now = dt.now()
    return local_dt if local_dt <= now else now

def add_months_and_days_keep_time_capped(local_dt: dt, months: int, days: int) -> dt:
    after_months = add_months_keep_time(local_dt, months)
    today = dt.now().date()
    if after_months.date() > today:
        after_months = dt(today.year, today.month, today.day, local_dt.hour, local_dt.minute, local_dt.second, local_dt.microsecond)
    after_days = after_months + timedelta(days=days)
    return clamp_to_now(after_days)

def to_local_datetime_from_timestamp(ts: float) -> dt:
    return dt.fromtimestamp(ts)

def local_datetime_to_timestamp(local_dt: dt) -> float:
    return time.mktime(local_dt.timetuple()) + local_dt.microsecond / 1_000_000.0

# ----------------- 文件/目录 时间设置（Windows 优选） -----------------
def set_file_times_windows(path: str, created_ts: float, modified_ts: float, accessed_ts: float) -> None:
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
    h = win32file.CreateFile(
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
        win32file.SetFileTime(h, to_filetime(created_ts), to_filetime(accessed_ts), to_filetime(modified_ts))
    finally:
        h.Close()

# ----------------- OOXML 核心属性 -----------------
def update_ooxml_core_properties(file_path: str, new_created_local: dt, new_modified_local: dt) -> bool:
    def to_utc_iso(local_dt: dt) -> str:
        local_ts = local_datetime_to_timestamp(local_dt)
        utc_dt = dt.utcfromtimestamp(local_ts).replace(tzinfo=timezone.utc)
        return utc_dt.isoformat().replace("+00:00", "Z")
    created_iso = to_utc_iso(new_created_local)
    modified_iso = to_utc_iso(new_modified_local)

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=os.path.splitext(file_path)[1])
    os.close(tmp_fd)
    ok = False
    try:
        with zipfile.ZipFile(file_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            core_xml_found = False
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.lower() == "docprops/core.xml":
                    core_xml_found = True
                    text = data.decode('utf-8', errors='ignore')
                    import re
                    def upsert(txt: str, tag: str, val: str) -> str:
                        pattern = rf"(<dcterms:{tag}[^>]*>)(.*?)(</dcterms:{tag}>)"
                        if re.search(pattern, txt, flags=re.IGNORECASE | re.DOTALL):
                            return re.sub(pattern, rf"\1{val}\3", txt, flags=re.IGNORECASE | re.DOTALL)
                        else:
                            ins_pat = r"(</cp:coreProperties\s*>)"
                            ins = f"<dcterms:{tag} xsi:type=\"dcterms:W3CDTF\">{val}</dcterms:{tag}>"
                            return re.sub(ins_pat, ins + r"\1", txt, flags=re.IGNORECASE)
                    text = upsert(text, "created", created_iso)
                    text = upsert(text, "modified", modified_iso)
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
        ok = True
    except Exception:
        ok = False
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
    return ok

# ----------------- OLE 属性（低级 IPropertySetStorage + 可选 COM 双保险） -----------------
OLE_CTX = {"word": None, "excel": None, "ppt": None, "ok": False}

def try_short_path(path: str) -> str:
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(32767)
        if ctypes.windll.kernel32.GetShortPathNameW(path, buf, 32767):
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
    if not enable_ole or not win32com:
        return
    try:
        OLE_CTX["word"] = win32com.client.gencache.EnsureDispatch("Word.Application")
        OLE_CTX["word"].Visible = False
    except Exception:
        OLE_CTX["word"] = None
    try:
        OLE_CTX["excel"] = win32com.client.gencache.EnsureDispatch("Excel.Application")
        OLE_CTX["excel"].Visible = False
    except Exception:
        OLE_CTX["excel"] = None
    try:
        OLE_CTX["ppt"] = win32com.client.gencache.EnsureDispatch("PowerPoint.Application")
    except Exception:
        OLE_CTX["ppt"] = None
    if any(OLE_CTX.values()):
        OLE_CTX["ok"] = True

def close_ole_context():
    for app in ("word", "excel", "ppt"):
        try:
            obj = OLE_CTX.get(app)
            if obj:
                obj.Quit()
        except Exception:
            pass
    OLE_CTX.update({"word": None, "excel": None, "ppt": None, "ok": False})

def _filetime_from_local(local_dt: dt):
    # 返回 pywintypes.Time（本地时间 -> FILETIME）
    return pywintypes.Time(local_dt)

def _ole_write_summary_info_datetime(path: str, created_local: dt, modified_local: dt) -> bool:
    # 直接写入 SummaryInformation 属性集的创建/最后保存时间
    if not HAVE_PYWIN32:
        return False
    try:
        pythoncom.CoInitialize()
        storage = pythoncom.StgOpenStorage(
            path, None,
            STGM_READWRITE | STGM_SHARE_EXCLUSIVE | STGM_DIRECT
        )
        pset = storage.QueryInterface(pythoncom.IID_IPropertySetStorage)
        try:
            propstg = pset.Open(FMTID_SummaryInformation, STGM_READWRITE | STGM_SHARE_EXCLUSIVE)
        except pythoncom.com_error:
            propstg = pset.Create(FMTID_SummaryInformation, None, 0, STGM_READWRITE | STGM_SHARE_EXCLUSIVE)

        from win32com.propsys import propsys  # type: ignore
        # 组装 PROPVARIANT 数组
        vars = []
        specs = []

        # Creation Time
        specs.append((PIDSI_CREATE_DTM, pythoncom.VT_FILETIME))
        vars.append(_filetime_from_local(created_local))

        # Last Save Time
        specs.append((PIDSI_LASTSAVE_DTM, pythoncom.VT_FILETIME))
        vars.append(_filetime_from_local(modified_local))

        propstg.WriteMultiple(specs, vars)
        propstg.Commit(0)
        return True
    except Exception:
        return False

def _ole_try_com_double_write(file_path: str, created_local: dt, modified_local: dt):
    ext = os.path.splitext(file_path)[1].lower()
    path = try_short_path(file_path)
    ensure_writable(path)
    if not OLE_CTX.get("ok"):
        return
    if ext == ".doc" and OLE_CTX.get("word"):
        try:
            word = OLE_CTX["word"]
            with contextlib.suppress(Exception):
                word.DisplayAlerts = 0
            doc = word.Documents.Open(FileName=path, ReadOnly=False, AddToRecentFiles=False, Visible=False)
            props = doc.BuiltInDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = modified_local
            doc.Save()
            doc.Close(SaveChanges=False)
        except Exception:
            pass
    elif ext == ".xls" and OLE_CTX.get("excel"):
        try:
            excel = OLE_CTX["excel"]
            with contextlib.suppress(Exception):
                excel.DisplayAlerts = False
            wb = excel.Workbooks.Open(Filename=path, ReadOnly=False, UpdateLinks=False, AddToMru=False, Editable=True)
            props = wb.BuiltinDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = modified_local
            wb.Save()
            wb.Close(SaveChanges=False)
        except Exception:
            pass
    elif ext == ".ppt" and OLE_CTX.get("ppt"):
        try:
            ppt = OLE_CTX["ppt"]
            pres = ppt.Presentations.Open(path, WithWindow=False, ReadOnly=False)
            props = pres.BuiltInDocumentProperties
            with contextlib.suppress(Exception): props("Creation Date").Value = created_local
            with contextlib.suppress(Exception): props("Last Save Time").Value = modified_local
            pres.Save()
            pres.Close()
        except Exception:
            pass

def update_ole_properties(file_path: str, new_created_local: dt, new_modified_local: dt) -> bool:
    # 先写 SummaryInformation（底层属性集），再尝试 COM（若可用）
    ok = _ole_write_summary_info_datetime(file_path, new_created_local, new_modified_local)
    if OLE_CTX.get("ok"):
        _ole_try_com_double_write(file_path, new_created_local, new_modified_local)
    return ok

# ----------------- .msg（占位） -----------------
def update_msg_properties(file_path: str, new_created_local: dt, new_modified_local: dt):
    pass

# ----------------- 公共计算 -----------------
def add_months_and_days_for_all_capped(c_local: dt, m_local: dt, a_local: dt, months: int, days: int):
    return (
        add_months_and_days_keep_time_capped(c_local, months, days),
        add_months_and_days_keep_time_capped(m_local, months, days),
        add_months_and_days_keep_time_capped(a_local, months, days),
    )

# ----------------- 单个文件处理 -----------------
def process_file(path: str, add_months_val: int, add_days_val: int, enable_ole: bool):
    STATS.files_total += 1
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

        # Office 内部属性
        ext = os.path.splitext(path)[1].lower()
        if ext in OOXML_EXT:
            STATS.ooxml_total += 1
            ok = update_ooxml_core_properties(path, new_created_local, new_modified_local)
            if ok: STATS.ooxml_ok += 1
            else:  STATS.ooxml_fail += 1
        elif enable_ole and ext in OLE_EXT and HAVE_PYWIN32:
            STATS.ole_total += 1
            ok = update_ole_properties(path, new_created_local, new_modified_local)
            if ok: STATS.ole_ok += 1
            else:  STATS.ole_fail += 1

        # Windows 文件时间戳
        new_created_ts = local_datetime_to_timestamp(new_created_local)
        new_modified_ts = local_datetime_to_timestamp(new_modified_local)
        new_accessed_ts = local_datetime_to_timestamp(new_accessed_local)

        try:
            set_file_times_windows(path, new_created_ts, new_modified_ts, new_accessed_ts)
            STATS.files_ts_ok += 1
            print(f"OK  FILE {path}")
        except Exception as e:
            STATS.files_ts_fail += 1
            print(f"FAIL FILE-TS {path} -> {e}")

    except Exception as e:
        STATS.files_ts_fail += 1
        print(f"FAIL FILE {path} -> {e}")

# ----------------- 单个目录处理 -----------------
def process_directory(path: str, add_months_val: int, add_days_val: int):
    STATS.dirs_total += 1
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
        STATS.dirs_ts_ok += 1
        print(f"OK  DIR  {path}")
    except Exception as e:
        STATS.dirs_ts_fail += 1
        print(f"FAIL DIR {path} -> {e}")

# ----------------- 主程序 -----------------
def main():
    if os.name != "nt":
        print("警告：此脚本主要面向 Windows。非 Windows 环境下无法设置创建时间，也无法写 OLE 属性集。")

    args = parse_args()
    target_dir = args.path or input("请输入目标目录路径：").strip().strip('"')
    months = args.months
    if months is None:
        months = int(input("请输入要增加的月数（可为负数）：").strip())
    days = args.days
    if days is None:
        s = input("请输入要增加的天数（可为负数，默认0）：").strip()
        days = int(s) if s else 0
    enable_ole = (args.ole == "on")

    if not os.path.isdir(target_dir):
        print("目录不存在或不可访问。")
        return

    if not HAVE_PYWIN32:
        print("提示：未检测到 pywin32；将无法修改文件创建时间，也无法写 OLE 内部属性。")

    # 初始化可选 COM（双保险）
    init_ole_context(enable_ole)

    # 第一遍：文件
    print("开始处理文件（第一遍，仅文件）...")
    for root, dirs, files in os.walk(target_dir):
        for name in files:
            path = os.path.join(root, name)
            process_file(path, months, days, enable_ole)

    # 第二遍：目录（自底向上）
    print("开始处理目录（第二遍，自底向上）...")
    for root, dirs, files in os.walk(target_dir, topdown=False):
        for d in dirs:
            process_directory(os.path.join(root, d), months, days)
        process_directory(root, months, days)

    close_ole_context()
    STATS.print_summary()

if __name__ == "__main__":
    main()
