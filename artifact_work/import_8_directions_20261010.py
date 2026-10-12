from copy import copy
from datetime import datetime
import unicodedata
import openpyxl

path = r"E:\10.5-脚本\shared-direction-database-us-working.xlsx"
wb = openpyxl.load_workbook(path)
ws = wb.worksheets[0]

rows = [
    ("grease fitting cleaning tool", "黄油嘴清洁工具", 39.00, 10.35, 29407, 26.27, 22.67),
    ("car dent puller", "汽车凹痕拉拔器", 36.00, 27.72, 41880, 28.85, 23.88),
    ("mending plates for wood", "木材修补平板连接片", 12.50, 2.22, 2307, 10.24, 7.09),
    ("cuttable aquarium lid", "可裁剪鱼缸盖板", 12.00, 7.46, 114, 31.51, 31.49),
    ("aquarium lid clips", "鱼缸盖固定夹", 11.00, 6.67, 529, 12.94, 9.99),
    ("diamond painting accessories", "钻石画配件", 10.00, 5.65, 85976, 13.18, 9.24),
    ("egg crate aquarium", "鱼缸蛋格板", 8.79, 15.53, 141, 14.04, 12.99),
    ("aquarium breeder box", "鱼缸繁殖隔离盒", 8.00, 5.81, 367, 13.17, 11.92),
]

def norm(v):
    return " ".join(unicodedata.normalize("NFKC", str(v or "")).casefold().strip().split())

existing = {norm(ws.cell(r, 2).value): r for r in range(7, ws.max_row + 1) if ws.cell(r, 2).value}
dupes = [r[0] for r in rows if norm(r[0]) in existing]
if dupes:
    raise RuntimeError(f"duplicate keys: {dupes}")

source_time = datetime(2026, 10, 10, 15, 8, 14)
first_date = datetime(2026, 10, 10)
template = ws.max_row
serial = max(int(ws.cell(r, 1).value) for r in range(7, ws.max_row + 1) if isinstance(ws.cell(r, 1).value, (int, float))) + 1

for i, (kw, cn, count_share, sales_share, volume, avg_price, median_price) in enumerate(rows):
    r = ws.max_row + 1
    for c in range(1, ws.max_column + 1):
        src, dst = ws.cell(template, c), ws.cell(r, c)
        if src.has_style:
            dst._style = copy(src._style)
        if src.number_format:
            dst.number_format = src.number_format
        if src.alignment:
            dst.alignment = copy(src.alignment)
        if src.protection:
            dst.protection = copy(src.protection)
    result = (f"新品数占比 {count_share:.2f}%；新品销售额占比 {sales_share:.2f}%；"
              f"月搜索量 {volume:,}；P1均价 ${avg_price:.2f}；中位数 ${median_price:.2f}")
    conclusion = "PASS候选；新品占比门槛通过；P1均价和中位数均不超过$40；继续核对规格、供应链和ASIN"
    note = "Sorftime US；方向选品；2026-10-10 15:08:14 Asia/Shanghai；历史查重通过；排除明显季节性方向"
    vals = [serial + i, kw, kw, cn, first_date, source_time, "方向选品", result, "待复核", conclusion, note]
    for c, v in enumerate(vals, 1):
        ws.cell(r, c).value = v
    ws.cell(r, 5).number_format = "yyyy-mm-dd"
    ws.cell(r, 6).number_format = "yyyy-mm-dd hh:mm:ss"

wb.save(path)

check = openpyxl.load_workbook(path, data_only=False)
ws2 = check.worksheets[0]
for kw, *_ in rows:
    matches = [r for r in range(7, ws2.max_row + 1) if norm(ws2.cell(r, 2).value) == norm(kw)]
    if len(matches) != 1 or not isinstance(ws2.cell(matches[0], 5).value, datetime) or not isinstance(ws2.cell(matches[0], 6).value, datetime):
        raise RuntimeError(f"validation failed: {kw}, {matches}")
print({"added": len(rows), "first_row": ws2.max_row - len(rows) + 1, "last_row": ws2.max_row, "last_serial": ws2.cell(ws2.max_row, 1).value})
