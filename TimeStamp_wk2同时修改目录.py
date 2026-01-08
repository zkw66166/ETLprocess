#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import random
import datetime
from typing import List, Tuple, Set

# 排除的可执行/脚本类扩展名（小写，无空格）
EXCLUDE_EXTS: Set[str] = {
    # Windows 可执行/脚本
    ".exe", ".bat", ".cmd", ".com", ".msi", ".vbs", ".vbe", ".ps1", ".psm1", ".psd1",
    ".wsf", ".wsh",
    # Linux/Unix 常见脚本/可执行格式（注意：无扩展名的本地可执行文件无法仅靠扩展名识别）
    ".sh", ".run", ".bin", ".out", ".so", ".a",
    # 源码/脚本类
    ".py", ".pyw", ".pyc", ".pyo", ".pyd",
    ".rb", ".pl", ".pm",
    ".php", ".phar",
    ".js", ".mjs", ".cjs",
    ".ts",
    ".java", ".class", ".jar", ".war", ".ear",
    ".go", ".rs",
    ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hxx",
    ".cs",
    ".swift", ".kt", ".kts",
    ".lua",
    ".r", ".R",
    ".tcl",
    ".groovy", ".gradle",
    ".make", ".mk",
    ".sql",
    # 其他脚本/宏
    ".ps",  # PostScript（可能包含可执行指令）
    ".bas", ".vba",
    # 隐式执行容器
    ".apk", ".ipa",
}

def is_target_file(path: str) -> bool:
    """
    目标文件规则：
    - 包含目录下的所有文件，除了 EXCLUDE_EXTS 中的扩展名
    - 扩展名按小写比较
    """
    _, ext = os.path.splitext(path)
    return ext.lower() not in EXCLUDE_EXTS

def parse_datetime_optional(dt_str: str) -> float:
    """
    解析日期时间，允许空输入：
    - 空输入 -> 使用当前本地时间
    支持格式：
    - YYYY-MM-DD
    - YYYY-MM-DD HH:MM
    - YYYY-MM-DD HH:MM:SS
    返回 Unix 时间戳（本地时区）
    """
    if not dt_str or dt_str.strip() == "":
        return time.time()
    dt_str = dt_str.strip()
    fmts = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ]
    last_err = None
    for fmt in fmts:
        try:
            dt = datetime.datetime.strptime(dt_str, fmt)
            if fmt == "%Y-%m-%d":
                dt = datetime.datetime(dt.year, dt.month, dt.day, 0, 0, 0)
            return dt.timestamp()
        except Exception as e:
            last_err = e
    raise ValueError(f"无法解析日期时间：{dt_str}，请使用例如 2024-12-31 23:59:59 的格式。原始错误：{last_err}")

def choose_directory_interactive() -> str:
    if len(sys.argv) > 1:
        folder = sys.argv[1]
    else:
        folder = input("请输入要处理的文件夹路径：").strip('"').strip("'").strip()

    if not folder:
        print("未提供文件夹路径，程序退出。")
        sys.exit(1)
    if not os.path.isdir(folder):
        print(f"提供的路径不是有效文件夹：{folder}")
        sys.exit(1)
    return folder

def ask_target_datetime_with_default() -> float:
    while True:
        dt_str = input("请输入起始日期时间（回车使用当前时间，例如 2024-12-31 23:59:59）：").strip()
        try:
            ts = parse_datetime_optional(dt_str)
            return ts
        except Exception as e:
            print(str(e))

def collect_and_sort_files_and_dirs(folder: str) -> Tuple[List[str], List[str]]:
    """
    收集并按 mtime 降序排序所有目标文件与目录
    返回：
    - files_sorted: 目标文件路径列表（mtime 降序）
    - dirs_sorted:  目录路径列表（mtime 降序）
    说明：
    - 目录包括 folder 以及其下的所有子目录
    - 文件为“除 EXCLUDE_EXTS 外”的所有文件类型（包含图片、html 等）
    """
    file_items: List[Tuple[str, float]] = []
    dir_items: List[Tuple[str, float]] = []

    # 先记录根目录本身
    try:
        st_root = os.stat(folder)
        dir_items.append((folder, st_root.st_mtime))
    except Exception:
        pass

    for root, dirs, files in os.walk(folder):
        # 目录
        for d in dirs:
            full_dir = os.path.join(root, d)
            try:
                st = os.stat(full_dir)
                dir_items.append((full_dir, st.st_mtime))
            except Exception:
                continue
        # 文件
        for name in files:
            full_path = os.path.join(root, name)
            if not is_target_file(full_path):
                continue
            try:
                st = os.stat(full_path)
                file_items.append((full_path, st.st_mtime))
            except Exception:
                continue

    file_items.sort(key=lambda x: x[1], reverse=True)  # mtime 降序
    dir_items.sort(key=lambda x: x[1], reverse=True)   # mtime 降序

    return [p for p, _ in file_items], [p for p, _ in dir_items]

def random_second_decrement() -> float:
    """
    返回 1.0 ~ 5.0 秒之间的随机浮点秒
    """
    return random.uniform(1.0, 5.0)

def random_time_between(start_hms: Tuple[int, int, int], end_hms: Tuple[int, int, int]) -> datetime.time:
    """
    在给定时分秒区间内（闭区间）随机一个时刻（秒级，随后会叠加小数秒的递减）
    """
    sh, sm, ss = start_hms
    eh, em, es = end_hms
    start_seconds = sh * 3600 + sm * 60 + ss
    end_seconds = eh * 3600 + em * 60 + es
    rnd_sec = random.randint(start_seconds, end_seconds)
    h = rnd_sec // 3600
    m = (rnd_sec % 3600) // 60
    s = rnd_sec % 60
    return datetime.time(h, m, s)

def apply_times_in_batches(paths: List[str], start_ts: float) -> Tuple[int, int, List[Tuple[str, str]]]:
    """
    批处理时间设置（通用，适用于文件或目录路径）：
    - 第一批固定 80（不足则实际数量）
    - 后续每批随机 80~150
    - 每批日期在前一批基础上减 1 天
    - 第一批内：
        * 批内起点时间 = 起始时间的时分秒
        * 分段：每段 3~5 个项目
        * 段间减 1 分钟；每个项目再减 1~5 秒（浮点）
    - 第二批及以后：
        * 批内起点时间 = 当天在 [07:28:01, 23:33:59] 间随机的时间
        * 其余与第一批相同（分段/递减规则）
    """
    total = len(paths)
    success = 0
    failed_items: List[Tuple[str, str]] = []

    if total == 0:
        return 0, 0, failed_items

    start_dt = datetime.datetime.fromtimestamp(start_ts)
    first_batch_time_of_day = start_dt.time()  # 第一批起点的时分秒
    current_batch_date = start_dt.date()

    idx = 0
    batch_num = 1

    while idx < total:
        # 批大小
        if batch_num == 1:
            batch_size = min(80, total - idx)
        else:
            batch_size = min(random.randint(80, 150), total - idx)

        # 第二批及以后，日期减一天
        if batch_num > 1:
            current_batch_date = current_batch_date - datetime.timedelta(days=1)

        # 确定本批起点时间
        if batch_num == 1:
            batch_start_tod = first_batch_time_of_day
        else:
            # 在 07:28:01 到 23:33:59（闭区间）随机一个时间
            batch_start_tod = random_time_between((7, 28, 1), (23, 33, 59))

        # 批内时间光标从“本批日期 + 起点时分秒”开始
        batch_cursor_dt = datetime.datetime.combine(current_batch_date, batch_start_tod)
        batch_cursor_ts = batch_cursor_dt.timestamp()

        # 分段处理
        remaining = batch_size
        processed_in_batch = 0

        while remaining > 0:
            seg_len = min(random.randint(1, 4), remaining)

            for k in range(seg_len):
                path = paths[idx + processed_in_batch + k]

                # 项目最终时间：当前光标时间再减 1~5 秒（浮点秒）
                final_ts = batch_cursor_ts - random_second_decrement()

                try:
                    # 同时更新 atime 与 mtime
                    os.utime(path, (final_ts, final_ts))
                    success += 1
                except Exception as e:
                    failed_items.append((path, f"{e.__class__.__name__}: {e}"))

                # 更新光标到该项目最终时间
                batch_cursor_ts = final_ts

            # 一段结束后，段间再额外减 1.5 分钟
            batch_cursor_ts -= 60.0

            processed_in_batch += seg_len
            remaining -= seg_len

        idx += batch_size
        batch_num += 1

    return total, success, failed_items

def main():
    print("批量修改文件与目录保存日期（文件系统 mtime/atime）- 分批、段间减1分钟，项目内再减1~5秒；第二批起批内起点为随机时刻[07:28:01, 23:33:59]")
    print("文件选择规则：除 exe、py、pyw 等可执行/脚本类扩展外的所有文件（包含图片、HTML、文档等）")
    print("-" * 60)

    folder = choose_directory_interactive()
    start_ts = ask_target_datetime_with_default()

    # 收集并按 mtime 降序排序：文件与目录分别处理，但逻辑一致
    files_sorted, dirs_sorted = collect_and_sort_files_and_dirs(folder)
    print(f"已找到匹配文件：{len(files_sorted)} 个（将按 mtime 降序分批处理）")
    print(f"已找到目录（含根目录）：{len(dirs_sorted)} 个（将按 mtime 降序分批处理）")

    # 先处理文件
    f_total, f_success, f_failed = apply_times_in_batches(files_sorted, start_ts)

    # 再处理目录（使用同一套规则与起始时间）
    d_total, d_success, d_failed = apply_times_in_batches(dirs_sorted, start_ts)

    total = f_total + d_total
    success = f_success + d_success
    failed_items = f_failed + d_failed

    print("-" * 60)
    print("处理完成。")
    print(f"目标文件夹：{folder}")
    print(f"起始时间：{datetime.datetime.fromtimestamp(start_ts).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"共匹配文件数：{f_total}")
    print(f"共目录数：{d_total}")
    print(f"总计处理项目：{total}")
    print(f"成功：{success}")
    print(f"失败：{len(failed_items)}")

    if failed_items:
        print("\n失败项目列表：")
        for p, reason in failed_items:
            print(f"- {p} | {reason}")

    # 退出码：有失败则 2，无失败 0
    sys.exit(0 if not failed_items else 2)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n用户中断。")
        sys.exit(130)
