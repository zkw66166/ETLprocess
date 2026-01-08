#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import random
import datetime
from typing import List, Tuple

# 目标扩展名（小写）
TARGET_EXTS = {
    ".pdf",
    ".doc", ".docx",
    ".xls", ".xlsx",
    ".ppt", ".pptx",
    ".txt",
    ".wps",
}

def is_target_file(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() in TARGET_EXTS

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

def collect_and_sort_files(folder: str) -> List[str]:
    """
    收集并按 mtime 降序排序所有目标文件
    """
    items: List[Tuple[str, float]] = []
    for root, _, files in os.walk(folder):
        for name in files:
            full_path = os.path.join(root, name)
            if not is_target_file(full_path):
                continue
            try:
                st = os.stat(full_path)
                items.append((full_path, st.st_mtime))
            except Exception:
                continue
    items.sort(key=lambda x: x[1], reverse=True)  # mtime 降序
    return [p for p, _ in items]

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
    批处理时间设置：
    - 第一批固定 20（不足则实际数量）
    - 后续每批随机 20~50
    - 每批日期在前一批基础上减 1 天
    - 第一批内：
        * 批内起点时间 = 起始时间的时分秒
        * 分段：每段 3~5 个文件
        * 段间减 1 分钟；每个文件再减 1~5 秒（浮点）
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
            batch_size = min(20, total - idx)
        else:
            batch_size = min(random.randint(20, 50), total - idx)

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
            seg_len = min(random.randint(3, 5), remaining)

            for k in range(seg_len):
                path = paths[idx + processed_in_batch + k]

                # 文件最终时间：当前光标时间再减 1~5 秒（浮点秒）
                final_ts = batch_cursor_ts - random_second_decrement()

                try:
                    os.utime(path, (final_ts, final_ts))
                    success += 1
                except Exception as e:
                    failed_items.append((path, f"{e.__class__.__name__}: {e}"))

                # 更新光标到该文件最终时间
                batch_cursor_ts = final_ts

            # 一段结束后，段间再额外减 1 分钟
            batch_cursor_ts -= 60.0

            processed_in_batch += seg_len
            remaining -= seg_len

        idx += batch_size
        batch_num += 1

    return total, success, failed_items

def main():
    print("批量修改文件保存日期（文件系统 mtime/atime）- 分批、段间减1分钟，文件内再减1~5秒；第二批起批内起点为随机时刻[07:28:01, 23:33:59]")
    print("支持类型：pdf, doc, docx, xls, xlsx, ppt, pptx, txt, wps")
    print("-" * 60)

    folder = choose_directory_interactive()
    start_ts = ask_target_datetime_with_default()

    # 收集并按 mtime 降序排序
    paths = collect_and_sort_files(folder)
    print(f"已找到匹配文件：{len(paths)} 个（将按 mtime 降序分批处理）")

    total, success, failed_items = apply_times_in_batches(paths, start_ts)

    print("-" * 60)
    print("处理完成。")
    print(f"目标文件夹：{folder}")
    print(f"起始时间：{datetime.datetime.fromtimestamp(start_ts).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"共匹配文件数：{total}")
    print(f"成功：{success}")
    print(f"失败：{len(failed_items)}")

    if failed_items:
        print("\n失败文件列表：")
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
