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
import random
from datetime import datetime as dt, timezone, timedelta
from typing import Optional, Dict, Tuple, List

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

OOXML_EXT = {".docx", ".xlsx", ".pptx"}
OLE_EXT = {".doc", ".xls", ".ppt"}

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
    p = argparse.ArgumentParser(description="批量调整 Windows 时间戳并更新 Office 文档内部属性；目录时间=其下所有子孙文件的最新时间；子目录文件可加随机天数偏移。")
    p.add_argument("--path", help="目标目录路径")
    p.add_argument("--months", type=int, help="文件增加的月数（可为负）")
    p.add_argument("--days", type=int, default=None, help="在月份基础上再增加的天数（可为负，默认0）")
    p.add_argument("--ole", choices=["on", "off"], default="on", help="是否修改 OLE 文档内部属性（.doc/.xls/.ppt）")
    p.add_argument("--seed", type=int, default=None, help="随机种子（可选，用于可重复的随机天数偏移）")
    args = p.parse_args()
    return args

# ----------------- 日期计算工具（仅用于文件；目录不再应用偏移/封顶） -----------------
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
    return pywintypes.Time(local_dt)

def _ole_write_summary_info_datetime(path: str, created_local: dt, modified_local: dt) -> bool:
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

        specs = []
        vals = []
        specs.append((PIDSI_CREATE_DTM, pythoncom.VT_FILETIME))
        vals.append(_filetime_from_local(created_local))
        specs.append((PIDSI_LASTSAVE_DTM, pythoncom.VT_FILETIME))
        vals.append(_filetime_from_local(modified_local))
        propstg.WriteMultiple(specs, vals)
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
    ok = _ole_write_summary_info_datetime(file_path, new_created_local, new_modified_local)
    if OLE_CTX.get("ok"):
        _ole_try_com_double_write(file_path, new_created_local, new_modified_local)
    return ok

# ----------------- 公共计算（仅用于文件；目录不再加偏移） -----------------
def add_months_and_days_for_all_capped(c_local: dt, m_local: dt, a_local: dt, months: int, days: int):
    return (
        add_months_and_days_keep_time_capped(c_local, months, days),
        add_months_and_days_keep_time_capped(m_local, months, days),
        add_months_and_days_keep_time_capped(a_local, months, days),
    )

# ----------------- 辅助：收集每个目录的“文件最新时间”（含子孙） -----------------
DirLatestFileTime: Dict[str, Tuple[float, float, float]] = {}  # dir -> (latest_ctime, latest_mtime, latest_atime)

def aggregate_directory_latest_file_times(root_path: str):
    for root, dirs, files in os.walk(root_path, topdown=False):
        latest_c = 0.0
        latest_m = 0.0
        latest_a = 0.0

        # 当前目录内文件
        for f in files:
            p = os.path.join(root, f)
            try:
                st = os.stat(p)
            except Exception:
                continue
            latest_c = max(latest_c, st.st_ctime)
            latest_m = max(latest_m, st.st_mtime)
            latest_a = max(latest_a, st.st_atime)

        # 合并子目录的“文件最新时间”
        for d in dirs:
            sub = os.path.join(root, d)
            t = DirLatestFileTime.get(sub)
            if t:
                lc, lm, la = t
                latest_c = max(latest_c, lc)
                latest_m = max(latest_m, lm)
                latest_a = max(latest_a, la)

        if latest_c > 0 or latest_m > 0 or latest_a > 0:
            DirLatestFileTime[root] = (latest_c, latest_m, latest_a)
        # 如果当前目录及其所有子孙都没有文件，则不记录（保持原时间）

# ----------------- 随机偏移映射：为目标目录的每个直接子目录分配随机天数偏移 -----------------
def build_subdir_random_day_offsets(root_dir: str, base_days: int, seed: Optional[int]) -> Dict[str, int]:
    """
    返回映射：直接子目录绝对路径 -> days_effective（= base_days + random_offset）
    random_offset 在 [-5, +5] 间整型均匀分布。
    """
    if seed is not None:
        random.seed(seed)

    offsets: Dict[str, int] = {}
    try:
        entries = [d for d in os.listdir(root_dir) if os.path.isdir(os.path.join(root_dir, d))]
    except Exception:
        entries = []
    for d in entries:
        sub_abs = os.path.join(root_dir, d)
        # 生成 1..11 随机数 r，然后映射为偏移 r-6 => [-5, +5]
        r = random.randint(1, 11)
        offset = r - 6
        offsets[sub_abs] = base_days + offset
        print(f"子目录随机天数：{sub_abs} -> 基础 {base_days}，随机 {offset:+d}，合计 {base_days + offset}")
    return offsets

def resolve_effective_days_for_path(path: str, root_dir: str, subdir_days_map: Dict[str, int], base_days: int) -> int:
    """
    对任意 path（文件）决策采用的天数：
    - 若位于 root_dir 直接子目录或其子孙，则使用该直接子目录映射的 days。
    - 若位于 root_dir 自身（无子目录名称层级），使用 base_days。
    """
    # 归一化比较
    path_dir = os.path.dirname(path)
    # 找出其所属的“直接子目录”
    for sub_abs, days in subdir_days_map.items():
        # 若 path_dir 在 sub_abs 树下
        if os.path.commonpath([path_dir, sub_abs]) == sub_abs:
            return days
    return base_days

# ----------------- 单个文件处理 -----------------
def process_file(path: str, add_months_val: int, effective_days: int, enable_ole: bool):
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
            created_local, modified_local, accessed_local, add_months_val, effective_days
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

# ----------------- 单个目录处理（直接用最新文件时间，不做加月/加天/封顶） -----------------
def process_directory_by_latest_file(root: str):
    STATS.dirs_total += 1
    t = DirLatestFileTime.get(root)
    if not t:
        print(f"SKIP DIR(no files) {root}")
        return
    latest_c_ts, latest_m_ts, latest_a_ts = t
    try:
        set_file_times_windows(root, latest_c_ts, latest_m_ts, latest_a_ts)
        STATS.dirs_ts_ok += 1
        print(f"OK  DIR  {root}")
    except Exception as e:
        STATS.dirs_ts_fail += 1
        print(f"FAIL DIR {root} -> {e}")

# ----------------- 主程序 -----------------
def main():
    if os.name != "nt":
        print("警告：此脚本主要面向 Windows。非 Windows 环境下无法设置创建时间，也无法写 OLE 属性集。")

    args = parse_args()
    target_dir = args.path or input("请输入目标目录路径：").strip().strip('"')
    months = args.months
    if months is None:
        months = int(input("请输入要增加的月数（可为负数，仅作用于文件）：").strip())
    days = args.days
    if days is None:
        s = input("请输入要增加的天数（可为负数，仅作用于文件，默认0）：").strip()
        days = int(s) if s else 0
    enable_ole = (args.ole == "on")
    seed = args.seed

    if not os.path.isdir(target_dir):
        print("目录不存在或不可访问。")
        return

    if not HAVE_PYWIN32:
        print("提示：未检测到 pywin32；将无法修改“创建时间”，目录/文件仅能改访问/修改时间，且无法写 OLE 内部属性。")
        print("安装：pip install pywin32")

    # 初始化可选 COM（双保险）
    init_ole_context(enable_ole)

    # 构建“直接子目录 -> 随机天数偏移后总天数”的映射
    # 仅当目标目录包含至少一个直接子目录时启用随机偏移；根目录自身文件仍用原 days
    subdir_days_map = build_subdir_random_day_offsets(target_dir, days, seed)

    # 第一遍：先处理所有文件（也便于 Office 内部属性与 Windows 时间同步）
    print("开始处理文件（第一遍，仅文件，含子目录随机天数偏移）...")
    for root, dirs, files in os.walk(target_dir):
        for name in files:
            path = os.path.join(root, name)
            eff_days = resolve_effective_days_for_path(path, target_dir, subdir_days_map, days)
            process_file(path, months, eff_days, enable_ole)

    # 第二遍A：自底向上汇总每个目录“文件的最新时间”（含子孙）
    print("汇总每个目录中（含子孙）文件的最新时间...")
    aggregate_directory_latest_file_times(target_dir)

    # 第二遍B：按最新文件时间设置目录时间（直接设置，不做偏移）
    print("开始处理目录（按最新文件时间直接设置）...")
    for root, dirs, files in os.walk(target_dir, topdown=False):
        # 子目录
        for d in dirs:
            process_directory_by_latest_file(os.path.join(root, d))
        # 当前目录
        process_directory_by_latest_file(root)

    close_ole_context()
    STATS.print_summary()

if __name__ == "__main__":
    main()
