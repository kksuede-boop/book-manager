#!/usr/bin/env python3
"""
图书管理系统 - 统计报表生成脚本

用法:
    python3 generate_report.py inventory              # 库存总览
    python3 generate_report.py borrowing              # 借阅统计（全量）
    python3 generate_report.py borrowing --user 张三  # 借阅统计（指定用户）
    python3 generate_report.py overdue                # 逾期报表（全量）
    python3 generate_report.py overdue --user 张三    # 逾期报表（指定用户）
    python3 generate_report.py category               # 分类分布

依赖: mcporter CLI 已安装且 dingtalk-ai-table 已配置。
"""

import argparse

import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# 确保 Windows 下输出 UTF-8
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


BASE_ID = "R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG"
BOOKS_TABLE_ID = "KFn7zgt"
BORROW_TABLE_ID = "bhJ2Jd5"

# 图书信息表字段 ID
BOOK_FIELDS = {
    "title": "T3xoOhJ",
    "author": "aidgASc",
    "category": "nd7rnVP",
    "stock": "PckpD6F",
    "borrowed": "3NznE4t",
    "location": "VXIywhL",
    "status": "a9oPyb1",
}

# 借阅记录表字段 ID
BORROW_FIELDS = {
    "borrowId": "SOdezIc",
    "bookTitle": "dZL1Mg9",
    "borrower": "LljsCBM",
    "phone": "gM5NAKc",
    "borrowDate": "wQYXcPk",
    "dueDate": "qVtr1sw",
    "returnDate": "BEROE5Y",
    "borrowStatus": "sorcdzA",
}


def _find_mcporter():
    """查找 mcporter 可执行文件路径。"""
    # 优先使用 PATH 中的 mcporter
    found = shutil.which("mcporter")
    if found:
        return found
    # Windows 常见安装位置
    candidates = [
        Path(os.environ.get("APPDATA", "")) / "npm" / "mcporter.cmd",
        Path(os.environ.get("LOCALAPPDATA", "")) / "nodejs" / "mcporter.cmd",
    ]
    # 扫描 LOCALAPPDATA 下 node 目录
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        nodejs_dir = Path(local_app) / "nodejs"
        if nodejs_dir.is_dir():
            for child in nodejs_dir.iterdir():
                if child.is_dir() and child.name.startswith("node-"):
                    candidates.append(child / "mcporter.cmd")
                    candidates.append(child / "mcporter")
    for p in candidates:
        if p.is_file():
            return str(p)
    return "mcporter"


def call_mcporter(tool, args):
    """调用 mcporter 并返回解析后的 JSON。"""
    mcporter_bin = _find_mcporter()
    cmd = [
        mcporter_bin, "call", "dingtalk-ai-table", tool,
        "--args", json.dumps(args, ensure_ascii=False),
        "--output", "text",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, encoding="utf-8")
        if result.returncode != 0:
            print(f"mcporter error: {result.stderr.strip()}", file=sys.stderr)
            return None
        return json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError) as e:
        print(f"call_mcporter failed: {e}", file=sys.stderr)
        return None


def fetch_all_records(table_id, limit=100):
    """获取指定表的所有记录（单次最多 100 条，自动翻页）。"""
    all_records = []
    cursor = None
    while True:
        args = {"baseId": BASE_ID, "tableId": table_id, "limit": limit}
        if cursor:
            args["cursor"] = cursor
        result = call_mcporter("query_records", args)
        if not result or result.get("status") != "success":
            break
        data = result.get("data", {})
        records = data.get("records", [])
        if not records:
            break
        all_records.extend(records)
        cursor = data.get("cursor")
        if not cursor:
            break
    return all_records


def get_cell_value(record, field_id):
    """从记录中安全地提取单元格值。"""
    cells = record.get("cells", {})
    cell = cells.get(field_id)
    if cell is None:
        return None
    # 钉钉 AI 表格返回的值可能是直接值或嵌套对象
    if isinstance(cell, dict):
        return cell.get("value", cell.get("name", str(cell)))
    return cell


def to_int(value, default=0):
    """将值安全转为整数（钉钉 API 数字字段可能返回字符串）。"""
    if value is None:
        return default
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default


def report_inventory():
    """库存总览报表。"""
    books = fetch_all_records(BOOKS_TABLE_ID)
    if not books:
        print("未获取到图书数据。")
        return

    total_titles = len(books)
    total_stock = 0
    total_borrowed = 0
    category_counter = Counter()
    status_counter = Counter()
    location_counter = Counter()

    for book in books:
        stock = to_int(get_cell_value(book, BOOK_FIELDS["stock"]))
        borrowed = to_int(get_cell_value(book, BOOK_FIELDS["borrowed"]))
        category = get_cell_value(book, BOOK_FIELDS["category"]) or "未分类"
        status = get_cell_value(book, BOOK_FIELDS["status"]) or "未知"
        location = get_cell_value(book, BOOK_FIELDS["location"]) or "未知"

        total_stock += stock
        total_borrowed += borrowed
        category_counter[str(category)] += 1
        status_counter[str(status)] += 1
        location_counter[str(location)] += 1

    available = total_stock - total_borrowed
    borrow_rate = (total_borrowed / total_stock * 100) if total_stock > 0 else 0

    print("# 库存总览报表")
    print(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    print("## 汇总")
    print(f"- 图书品种: **{total_titles}** 种")
    print(f"- 馆藏总量: **{total_stock}** 册")
    print(f"- 借出数量: **{total_borrowed}** 册")
    print(f"- 在馆数量: **{available}** 册")
    print(f"- 借出率: **{borrow_rate:.1f}%**")

    print("\n## 分类分布\n")
    print("| 分类 | 品种数 |")
    print("|------|--------|")
    for cat, count in category_counter.most_common():
        print(f"| {cat} | {count} |")

    print("\n## 状态分布\n")
    print("| 状态 | 数量 |")
    print("|------|------|")
    for status, count in status_counter.most_common():
        print(f"| {status} | {count} |")

    print("\n## 馆藏位置分布\n")
    print("| 位置 | 数量 |")
    print("|------|------|")
    for loc, count in location_counter.most_common():
        print(f"| {loc} | {count} |")


def report_borrowing(user_filter=None):
    """借阅统计报表。
    
    Args:
        user_filter: 可选，指定借阅人姓名进行过滤
    """
    records = fetch_all_records(BORROW_TABLE_ID)
    if not records:
        print("未获取到借阅数据。")
        return

    # 用户过滤
    if user_filter:
        records = [
            rec for rec in records
            if str(get_cell_value(rec, BORROW_FIELDS["borrower"]) or "") == user_filter
        ]
        if not records:
            print(f"未找到 {user_filter} 的借阅记录。")
            return

    total = len(records)
    status_counter = Counter()
    book_counter = Counter()
    borrower_counter = Counter()

    for rec in records:
        status = get_cell_value(rec, BORROW_FIELDS["borrowStatus"]) or "未知"
        book_title = get_cell_value(rec, BORROW_FIELDS["bookTitle"]) or "未知"
        borrower = get_cell_value(rec, BORROW_FIELDS["borrower"]) or "未知"

        status_counter[str(status)] += 1
        book_counter[str(book_title)] += 1
        borrower_counter[str(borrower)] += 1

    title = f"# 借阅统计报表" + (f" ({user_filter})" if user_filter else "")
    print(title)
    print(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    print("## 汇总")
    print(f"- 总借阅记录: **{total}** 条")
    for status, count in status_counter.most_common():
        print(f"- {status}: **{count}** 条")

    print("\n## 热门图书 (Top 10)\n")
    print("| 排名 | 书名 | 借阅次数 |")
    print("|------|------|----------|")
    for i, (book, count) in enumerate(book_counter.most_common(10), 1):
        print(f"| {i} | {book} | {count} |")

    print("\n## 活跃借阅人 (Top 10)\n")
    print("| 排名 | 借阅人 | 借阅次数 |")
    print("|------|--------|----------|")
    for i, (borrower, count) in enumerate(borrower_counter.most_common(10), 1):
        print(f"| {i} | {borrower} | {count} |")


def report_overdue(user_filter=None):
    """逾期报表。
    
    Args:
        user_filter: 可选，指定借阅人姓名进行过滤
    """
    records = fetch_all_records(BORROW_TABLE_ID)
    if not records:
        print("未获取到借阅数据。")
        return

    today = datetime.now()
    overdue_list = []

    for rec in records:
        # 用户过滤
        if user_filter:
            borrower = str(get_cell_value(rec, BORROW_FIELDS["borrower"]) or "")
            if borrower != user_filter:
                continue

        status = get_cell_value(rec, BORROW_FIELDS["borrowStatus"])
        if str(status) not in ("借阅中", "已续借"):
            continue

        due_date_str = get_cell_value(rec, BORROW_FIELDS["dueDate"])
        if not due_date_str:
            continue

        try:
            if isinstance(due_date_str, (int, float)):
                due_date = datetime.fromtimestamp(due_date_str / 1000)
            else:
                due_date = datetime.strptime(str(due_date_str)[:10], "%Y-%m-%d")
        except (ValueError, TypeError):
            continue

        if today > due_date:
            days_overdue = (today - due_date).days
            overdue_list.append({
                "borrowId": get_cell_value(rec, BORROW_FIELDS["borrowId"]) or "",
                "bookTitle": get_cell_value(rec, BORROW_FIELDS["bookTitle"]) or "",
                "borrower": get_cell_value(rec, BORROW_FIELDS["borrower"]) or "",
                "phone": get_cell_value(rec, BORROW_FIELDS["phone"]) or "",
                "dueDate": str(due_date_str)[:10],
                "daysOverdue": days_overdue,
            })

    overdue_list.sort(key=lambda x: x["daysOverdue"], reverse=True)

    title = "# 逾期报表" + (f" ({user_filter})" if user_filter else "")
    print(title)
    print(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    print(f"## 逾期总数: **{len(overdue_list)}** 条\n")

    if not overdue_list:
        print("当前无逾期未还记录。")
        return

    # 逾期天数分布
    ranges = {"1-7天": 0, "8-30天": 0, "31-90天": 0, "90天以上": 0}
    for item in overdue_list:
        d = item["daysOverdue"]
        if d <= 7:
            ranges["1-7天"] += 1
        elif d <= 30:
            ranges["8-30天"] += 1
        elif d <= 90:
            ranges["31-90天"] += 1
        else:
            ranges["90天以上"] += 1

    print("### 逾期天数分布\n")
    print("| 逾期区间 | 数量 |")
    print("|----------|------|")
    for rng, count in ranges.items():
        print(f"| {rng} | {count} |")

    print("\n### 逾期明细\n")
    print("| 借阅编号 | 书名 | 借阅人 | 联系电话 | 应还日期 | 逾期天数 |")
    print("|----------|------|--------|----------|----------|----------|")
    for item in overdue_list:
        print(
            f"| {item['borrowId']} | {item['bookTitle']} | {item['borrower']} | "
            f"{item['phone']} | {item['dueDate']} | {item['daysOverdue']} |"
        )


def report_category():
    """分类分布统计。"""
    books = fetch_all_records(BOOKS_TABLE_ID)
    if not books:
        print("未获取到图书数据。")
        return

    category_data = {}
    for book in books:
        cat = str(get_cell_value(book, BOOK_FIELDS["category"]) or "未分类")
        stock = to_int(get_cell_value(book, BOOK_FIELDS["stock"]))
        borrowed = to_int(get_cell_value(book, BOOK_FIELDS["borrowed"]))
        if cat not in category_data:
            category_data[cat] = {"titles": 0, "stock": 0, "borrowed": 0}
        category_data[cat]["titles"] += 1
        category_data[cat]["stock"] += stock
        category_data[cat]["borrowed"] += borrowed

    print("# 分类分布统计")
    print(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    print("| 分类 | 品种数 | 馆藏册数 | 借出册数 | 在馆册数 | 借出率 |")
    print("|------|--------|----------|----------|----------|--------|")

    sorted_cats = sorted(category_data.items(), key=lambda x: x[1]["stock"], reverse=True)
    total_titles = 0
    total_stock = 0
    total_borrowed = 0

    for cat, data in sorted_cats:
        available = data["stock"] - data["borrowed"]
        rate = (data["borrowed"] / data["stock"] * 100) if data["stock"] > 0 else 0
        print(
            f"| {cat} | {data['titles']} | {data['stock']} | "
            f"{data['borrowed']} | {available} | {rate:.1f}% |"
        )
        total_titles += data["titles"]
        total_stock += data["stock"]
        total_borrowed += data["borrowed"]

    total_available = total_stock - total_borrowed
    total_rate = (total_borrowed / total_stock * 100) if total_stock > 0 else 0
    print(
        f"| **合计** | **{total_titles}** | **{total_stock}** | "
        f"**{total_borrowed}** | **{total_available}** | **{total_rate:.1f}%** |"
    )


def main():
    parser = argparse.ArgumentParser(
        description="图书管理系统 - 统计报表生成脚本"
    )
    parser.add_argument(
        "report_type",
        choices=["inventory", "borrowing", "overdue", "category"],
        help="报表类型: inventory(库存总览), borrowing(借阅统计), overdue(逾期报表), category(分类分布)"
    )
    parser.add_argument(
        "--user",
        type=str,
        default=None,
        help="指定用户姓名过滤（仅适用于 borrowing 和 overdue 报表）"
    )

    args = parser.parse_args()

    if args.report_type == "inventory":
        report_inventory()
    elif args.report_type == "borrowing":
        report_borrowing(user_filter=args.user)
    elif args.report_type == "overdue":
        report_overdue(user_filter=args.user)
    elif args.report_type == "category":
        report_category()


if __name__ == "__main__":
    main()
