#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import traceback
from datetime import datetime, date

try:
    from dateutil.relativedelta import relativedelta
    HAVE_RELDELTA = True
except Exception:
    HAVE_RELDELTA = False

def format_dt(ts: float) -> str:
    """将时间戳格式化为本地时间字符串。"""
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        # 极少数文件系统时间异常时兜底
        return str(ts)

def human_ymd_span(from_date: date, to_date: date) -> str:
    """
    返回自然跨度“X年Y月Z天”（from_date -> to_date）。
    如果无 dateutil，则回退为天数：N天。
    """
    if from_date > to_date:
        from_date, to_date = to_date, from_date
    if HAVE_RELDELTA:
        rd = relativedelta(to_date, from_date)
        parts = []
        if rd.years:
            parts.append(f"{rd.years}年")
        if rd.months:
            parts.append(f"{rd.months}月")
        if rd.days or not parts:
            parts.append(f"{rd.days}天")
        return "".join(parts)
    else:
        days = (to_date - from_date).days
        return f"{days}天"

def scan_directory(root_path: str):
    """
    递归扫描 root_path。
    返回：
    - rows: 列表，每项为 (目录名, 相对子目录路径, 最新时间戳, 最旧时间戳, 距今天跨度字符串)
      注：目录名=根目录名，子目录名为相对 root 的路径（"" 代表根自身）。
    - summary: 字典，包含统计汇总。
    """
    if not os.path.isdir(root_path):
        raise NotADirectoryError(f"不是有效目录：{root_path}")

    root_path = os.path.abspath(root_path)
    root_basename = os.path.basename(root_path.rstrip(os.sep))

    total_dirs = 0       # 包含根目录
    total_subdirs = 0    # 不包含根目录
    total_files = 0

    rows = []
    global_min_ts = None
    global_max_ts = None

    # 预先获取当前日期（仅日期用于 Y-M-D 自然跨度）
    today = date.today()

    for current_dir, subdirs, files in os.walk(root_path):
        total_dirs += 1
        # 子目录数累计（不含根目录）：每次进入一个目录时，该目录的直接子目录数量先累计
        # 最终 total_subdirs 就是所有层级的子目录数量之和
        total_subdirs += len(subdirs)

        # 统计当前目录（含其子树？还是当前目录内文件？）
        # 需求理解：列表显示“目录名、子目录名、最新时间、最旧时间、距今天时间跨度”，
        # 更常见的是针对“当前这个目录自身包含的文件”进行统计，而不是其子树。
        # 这里按“当前目录自身文件”统计；汇总信息使用全局所有文件。
        dir_min_ts = None
        dir_max_ts = None

        # 仅统计当前目录中的文件（不下沉到子目录）
        for fname in files:
            fpath = os.path.join(current_dir, fname)
            try:
                st = os.stat(fpath, follow_symlinks=False)
                # 使用修改时间 mtime，若想用创建时间可改为 st.st_ctime（注意跨平台差异）
                ts = st.st_mtime
            except Exception:
                # 无法访问的文件跳过
                continue

            total_files += 1

            if dir_min_ts is None or ts < dir_min_ts:
                dir_min_ts = ts
            if dir_max_ts is None or ts > dir_max_ts:
                dir_max_ts = ts

            if global_min_ts is None or ts < global_min_ts:
                global_min_ts = ts
            if global_max_ts is None or ts > global_max_ts:
                global_max_ts = ts

        # 仅当该目录有文件时，输出一行
        if dir_min_ts is not None and dir_max_ts is not None:
            # 目录名：根目录名；子目录名：相对路径
            rel_path = os.path.relpath(current_dir, root_path)
            subdir_name = "" if rel_path == "." else rel_path

            # 距今天（当前系统时间）时间跨度（几年几月几天）：理解为“该目录中最旧文件到今天的跨度”
            span_str = human_ymd_span(date.fromtimestamp(dir_min_ts), today)

            rows.append((
                root_basename,
                subdir_name,
                dir_max_ts,
                dir_min_ts,
                span_str
            ))

    summary = {
        "total_dirs": total_dirs,
        "total_subdirs": total_subdirs,
        "total_files": total_files,
        "global_min_ts": global_min_ts,
        "global_max_ts": global_max_ts,
    }
    return rows, summary

def print_rows(rows):
    # 简单表格输出（对齐宽度动态）
    headers = ["目录名", "子目录名", "最新时间", "最旧时间", "距今天跨度（几年几月几天）"]
    rows_str = []
    for dirname, subdir, max_ts, min_ts, span in rows:
        rows_str.append([
            dirname,
            subdir,
            format_dt(max_ts),
            format_dt(min_ts),
            span
        ])

    # 计算列宽
    cols = list(zip(*([headers] + rows_str))) if rows_str else [headers]
    widths = [max(len(str(x)) for x in col) for col in cols]

    def fmt_line(values):
        return "  ".join(str(v).ljust(w) for v, w in zip(values, widths))

    print(fmt_line(headers))
    print("-" * (sum(widths) + 2 * (len(widths) - 1)))
    for r in rows_str:
        print(fmt_line(r))

def main():
    try:
        root = input("请输入要扫描的目录路径：").strip().strip('"').strip("'")
        if not root:
            print("未输入路径。")
            sys.exit(1)

        start_time = time.time()
        rows, summary = scan_directory(root)
        elapsed = time.time() - start_time

        if rows:
            print("\n每个目录（仅该目录内文件）统计：")
            print_rows(rows)
        else:
            print("\n未在该目录找到任何文件。")

        # 汇总输出
        total_dirs = summary["total_dirs"]
        total_subdirs = summary["total_subdirs"]
        total_files = summary["total_files"]
        gmin = summary["global_min_ts"]
        gmax = summary["global_max_ts"]

        print("\n处理完成。汇总：")
        print(f"- 目录数：{total_dirs}")
        # 子目录数（不含根）：已在遍历时累积
        # 注意：如果某些目录不可访问，计数可能与预期略有差异
        print(f"- 子目录数：{total_subdirs}")
        print(f"- 文件数：{total_files}")

        if gmin is not None and gmax is not None:
            min_str = format_dt(gmin)
            max_str = format_dt(gmax)
            span_days = int((datetime.fromtimestamp(gmax).date() - datetime.fromtimestamp(gmin).date()).days)
            # 距今天跨度（几年几月几天）：以全局最旧文件到今天
            today = date.today()
            span_to_today = human_ymd_span(date.fromtimestamp(gmin), today)

            print(f"- 最旧文件时间：{min_str}")
            print(f"- 最新文件时间：{max_str}")
            print(f"- 全局时间跨度（天）：{span_days}天")
            print(f"- 距今天跨度（几年几月几天）：{span_to_today}")
        else:
            print("- 未找到可统计的文件时间。")

        print(f"\n耗时：{elapsed:.2f} 秒")

        # 如需将输出保存为CSV，可在此追加写入逻辑

    except KeyboardInterrupt:
        print("\n已取消。")
    except Exception as e:
        print("发生错误：", e)
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
