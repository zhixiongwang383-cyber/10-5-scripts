from copy import copy
from datetime import datetime
import unicodedata
import openpyxl

PATH = r"E:\10.5-脚本\shared-direction-database-us-working.xlsx"
SHEET = "共享查重数据库"

ROWS = [
    ("backup camera rain shield", "汽车倒车摄像头防雨罩", 64.41, 59.93, 22090, 8.89, 8.99),
    ("flower arranging grid", "插花定位网格", 35.00, 7.40, 19080, 12.60, 9.89),
    ("titanium cutting board", "钛金属砧板", 31.00, 23.55, 212112, 34.71, 30.96),
    ("cookie stamps for baking cookies", "饼干压花印章", 26.00, 14.47, 8270, 12.58, 9.99),
    ("screw rivets", "螺钉铆钉", 20.45, 6.53, 2284, 25.09, 27.49),
    ("rice washing bowl", "淘米碗", 20.00, 10.69, 24550, 18.48, 18.49),
    ("dog nose print kit", "狗鼻印泥套装", 17.00, 5.13, 31889, 14.16, 13.49),
    ("sun visor extender for car", "汽车遮阳板延长器", 15.00, 6.98, 67977, 23.00, 21.82),
    ("turtle ramp", "龟缸爬台", 15.00, 6.70, 8753, 21.27, 15.99),
    ("sports card cleaning kit", "球星卡清洁套装", 15.00, 6.03, 50, 27.01, 19.99),
    ("turtle tank basking platforms", "龟缸晒背台", 15.00, 5.99, 6725, 28.38, 22.49),
    ("card repair tools", "卡片修复工具", 15.00, 3.10, 105, 14.11, 9.97),
    ("corner bread box", "转角面包盒", 14.00, 8.77, 93965, 27.20, 28.87),
    ("cat window perch", "猫窗台栖架", 14.00, 2.10, 209604, 30.90, 26.74),
    ("grommets for fabric", "布料鸡眼扣", 13.85, 1.30, 24862, 21.85, 17.98),
    ("yogurt strainer", "酸奶过滤器", 13.75, 3.40, 56250, 19.42, 15.19),
    ("anti vibration pads for washing machine", "洗衣机防震垫", 13.16, 1.59, 32658, 18.42, 16.50),
    ("travel vacuum bags with pump", "带泵旅行真空压缩袋", 13.00, 10.23, 126126, 20.40, 20.44),
    ("cat scratch furniture protector", "猫抓家具保护垫", 12.00, 4.15, 110240, 18.41, 18.13),
    ("receipt spike", "收据插针", 12.00, 1.81, 26295, 9.99, 7.49),
    ("shims", "垫片", 10.53, 8.44, 36760, 11.70, 8.99),
    ("compression packing cubes", "压缩收纳立方袋", 10.00, 8.19, 168995, 22.42, 22.87),
    ("self watering globes", "自动浇水球", 10.00, 5.16, 30292, 18.84, 18.11),
    ("card centering grading tool", "卡片居中评级工具", 9.00, 8.08, 7578, 36.90, 29.99),
    ("pee pad holder", "宠物尿垫固定架", 9.00, 6.77, 36808, 21.19, 18.68),
    ("bath table", "浴缸托盘桌", 9.00, 5.70, 23368, 26.88, 25.99),
    ("cast iron trivet", "铸铁锅垫", 8.00, 10.65, 9472, 16.48, 15.49),
    ("faucet mat", "水龙头接水垫", 8.00, 6.50, 32309, 12.57, 11.94),
    ("quilt squares", "拼布方块", 8.00, 5.79, 11240, 17.44, 12.94),
    ("silicone sink splash guard", "硅胶水槽防溅挡板", 8.00, 5.42, 19368, 13.42, 13.42),
]

def norm(value):
    value = unicodedata.normalize("NFKC", str(value or ""))
    return " ".join(value.casefold().strip().split())

wb = openpyxl.load_workbook(PATH)
ws = wb[SHEET]
existing = {norm(ws.cell(r, 2).value): r for r in range(7, ws.max_row + 1) if ws.cell(r, 2).value}
duplicates = [kw for kw, *_ in ROWS if norm(kw) in existing]
if duplicates:
    raise RuntimeError(f"already present: {duplicates}")

source_time = datetime(2026, 10, 8, 15, 8, 20)
first_date = datetime(2026, 10, 8)
next_serial = max(int(ws.cell(r, 1).value) for r in range(7, ws.max_row + 1) if isinstance(ws.cell(r, 1).value, (int, float))) + 1
template_row = ws.max_row
for i, (kw, cn, count_share, sales_share, volume, avg_price, median_price) in enumerate(ROWS):
    r = ws.max_row + 1
    for c in range(1, ws.max_column + 1):
        src = ws.cell(template_row, c)
        dst = ws.cell(r, c)
        if src.has_style:
            dst._style = copy(src._style)
        if src.number_format:
            dst.number_format = src.number_format
        if src.alignment:
            dst.alignment = copy(src.alignment)
        if src.protection:
            dst.protection = copy(src.protection)
    ws.row_dimensions[r].height = ws.row_dimensions[template_row].height
    result = (f"新品数占比 {count_share:.2f}%；新品销售额占比 {sales_share:.2f}%；"
              f"月搜索量 {volume:,}；P1均价 ${avg_price:.2f}；中位数 ${median_price:.2f}")
    conclusion = ("PASS候选；新品占比门槛通过；P1均价和中位数均不超过$40；"
                  "继续核对规格、供应链和ASIN")
    note = ("Sorftime US；方向选品；2026-10-08 15:08:20 Asia/Shanghai；"
            "历史查重通过；按当前规则排除明显季节性方向")
    values = [next_serial + i, kw, kw, cn, first_date, source_time,
              "方向选品", result, "待复核", conclusion, note]
    for c, value in enumerate(values, 1):
        ws.cell(r, c).value = value
    ws.cell(r, 5).number_format = "yyyy-mm-dd"
    ws.cell(r, 6).number_format = "yyyy-mm-dd hh:mm:ss"
    existing[norm(kw)] = r

wb.save(PATH)

# Reopen and validate the written keys, serials, and date types.
check = openpyxl.load_workbook(PATH, data_only=False)
ws2 = check[SHEET]
written = []
for kw, *_ in ROWS:
    matches = [r for r in range(7, ws2.max_row + 1) if norm(ws2.cell(r, 2).value) == norm(kw)]
    if len(matches) != 1:
        raise RuntimeError(f"key count {kw}: {matches}")
    r = matches[0]
    if not isinstance(ws2.cell(r, 5).value, datetime) or not isinstance(ws2.cell(r, 6).value, datetime):
        raise RuntimeError(f"date type failure {kw}: row {r}")
    written.append((kw, r, ws2.cell(r, 1).value))
print({"added": len(written), "rows": written[:2] + written[-2:], "max_row": ws2.max_row})
