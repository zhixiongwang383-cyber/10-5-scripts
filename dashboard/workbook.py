"""只读解析美国站工作库。API 中的百分数均按 0–100 表示，缺失用 None。"""

import math
import re
from datetime import date, datetime
from pathlib import Path

import openpyxl
from openpyxl.utils.datetime import from_excel


_DIRECTIONS = "共享查重数据库"
_PRODUCTS = "产品库_ASIN模板"
_DATE = re.compile(r"(?<!\d)(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?!\d)")


def _text(value):
    return "" if value is None else str(value).strip()


def _number(value):
    """Excel 错误值、空单元格和文本占位都不能当成零。"""
    try:
        result = float(_text(value).replace(",", "").replace("，", ""))
    except ValueError:
        return None
    if math.isfinite(result):
        return int(result) if result.is_integer() else result
    return None


def _percent(value):
    if isinstance(value, str) and value.endswith(("%", "％")):
        return _number(value[:-1])
    number = _number(value)
    return round(number * 100, 6) if number is not None else None


def _day(value, epoch=None):
    """保留表内日期，来源栏多次核验时仅取最后一个有效日，不推断查询时间。"""
    if epoch and isinstance(value, (int, float)) and 1 <= value < 2958465:
        value = from_excel(value, epoch)
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    dates = []
    for parts in _DATE.findall(_text(value)):
        try:
            dates.append(date(*map(int, parts)).isoformat())
        except ValueError:
            continue
    return max(dates, default=None)


def _source(evidence):
    mjjl = re.search("MJJL|卖家精灵", evidence, re.I)
    sorftime = re.search("Sorftime", evidence, re.I)
    if mjjl and sorftime:
        return "混合"
    if mjjl:
        return "MJJL"
    return "Sorftime" if sorftime else "未标注"


def _extract(pattern, text):
    match = re.search(pattern, text, re.I)
    return match.group(1).strip() if match else None


def _direction(row, epoch):
    result, note, script = map(_text, (row["最近结果"], row["备注"], row["来源脚本"]))
    # 只解析该行最近结果中的显式数值。备注里还含有阈值、别名的独立指标。
    search = _extract(r'(?:monthly_search_volume\s*=|月搜索量\s*[:：=]?)\s*"?(\d[\d,，]*\d|\d)', result)
    share = _extract(r'search_result_top3_pages_new_product_3m_count_share\s*=\s*"?(\d+(?:\.\d+)?)', result)
    if share is None:
        share = _extract(r"新品(?:数(?:占比)?|占比)\s*[:：=]?\s*(\d+(?:\.\d+)?)\s*[%％]", result)
    sales_share = _extract(r"新品销[售量](?:占比)?\s*[:：=]?\s*(\d+(?:\.\d+)?)\s*[%％]", result)
    category = _extract(r"(?:\bpath=|来源类目=|来源分类：)([^；;。\n]+)", note)
    aliases = _extract(r"(?:合并同义词|同形态/近义归并)：([^；;。\n]+)", note)
    return {
        "id": _number(row["序号"]),
        "key": _text(row["标准方向键"]),
        "keyword": _text(row["方向原词"]),
        "name": _text(row["中文翻译"]),
        "firstDate": _day(row["首次查询日期"], epoch),
        "date": _day(row["最近查询日期"], epoch),
        "source": _source(f"{script} {result} {note}"),
        "script": script,
        "status": _text(row["复查状态"]),
        "result": result,
        "reason": _text(row["淘汰/结论摘要"]),
        "note": note,
        "searchVolume": _number(search),
        "newShare": _number(share),
        "newSalesShare": _number(sales_share),
        "avgPrice": _number(_extract(r"(?:均价|平均价?)\s*\$\s*([\d.]+)", result)),
        "medianPrice": _number(_extract(r"中位(?:数|价)\s*\$\s*([\d.]+)", result)),
        "category": category or _extract(r"类目\s+([^；;。\n]+)", result),
        "nodeId": _extract(r"\bnode_id=(\d+)", note),
        "aliases": [s.strip() for s in aliases.split(" / ") if s.strip()] if aliases else [],
    }


def _product(row):
    evidence = _text(row["数据来源及核验时间"])
    raw_cost = _number(row["采购价"])
    # 旧模板 ¥10 和本地批量填充的 ¥0.001 可能是占位值，保留原数供人工核对。
    cost = raw_cost if raw_cost is not None and raw_cost > 0.001 and raw_cost != 10 else None
    asin = _text(row["ASIN"]).upper()
    return {
        "id": _number(row["产品编号"]),
        "asin": asin,
        "name": _text(row["产品名称"]),
        "image": _text(row["白底图链接"]),
        "url": f"https://www.amazon.com/dp/{asin}",
        "price": _number(row["竞品参考售价"]),
        "sales": _number(row["月销量"]),
        "cost": cost,
        "rawCost": raw_cost,
        "margin": _percent(row["筛选毛利率"]),
        "grossMargin": _percent(row["采购后毛利率"]) if cost is not None else None,
        "netMargin": _percent(row["预计净利率"]) if cost is not None else None,
        "fba": _number(row["FBA USD"]),
        "freight": _number(row["头程 USD"]),
        "weight": _number(row["实重 kg"]),
        "dimensions": [_number(row[k]) for k in ("长 cm", "宽 cm", "高 cm")],
        "age": _number(row["上架月数"]),
        "key": _text(row["标准方向键"]),
        "keyword": _text(row["精准词"]),
        "status": _text(row["筛选状态"]),
        "note": _text(row["开发备注"]),
        "source": _source(evidence),
        "evidence": evidence,
        "date": _day(evidence),
    }


def _records(sheet, key_column, parse):
    rows = sheet.iter_rows(min_row=6, values_only=True)
    header = [_text(v) for v in next(rows, ())]
    if key_column not in header:
        raise ValueError(f"表「{sheet.title}」第 6 行缺少「{key_column}」表头")
    by_key = {}
    duplicates = 0
    invalid = 0
    for values in rows:
        row = dict(zip(header, values))
        key = " ".join(_text(row[key_column]).casefold().split())
        if not key:
            continue  # 忽略预填公式的空行
        if key_column == "ASIN" and not re.fullmatch("[a-z0-9]{10}", key):
            invalid += 1
            continue
        try:
            item = parse(row)
        except KeyError as exc:
            raise ValueError(f"表「{sheet.title}」第 6 行缺少「{exc.args[0]}」表头") from exc
        previous = by_key.get(key)
        if previous:
            duplicates += 1
            # 旧记录的避雷标记不可被普通记录覆盖。其余按核验日取新。
            if ("避雷" in previous["status"], previous["date"] or "") > (
                "避雷" in item["status"], item["date"] or ""
            ):
                continue
        by_key[key] = item
    return list(by_key.values()), duplicates, invalid


def load_workbook_data(path):
    """读取已保存的 Excel 值。只展示原表缓存，不重新计算或写回公式。"""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        for name in (_DIRECTIONS, _PRODUCTS):
            if name not in book.sheetnames:
                raise ValueError(f"工作库缺少「{name}」表")
        directions, dup_d, _ = _records(
            book[_DIRECTIONS], "标准方向键", lambda row: _direction(row, book.epoch)
        )
        sheet = book[_PRODUCTS]
        products, dup_p, invalid = _records(sheet, "ASIN", _product)
        parameters = next(sheet.iter_rows(min_row=3, max_row=3, max_col=12, values_only=True))
        settings = dict(zip(parameters[::2], parameters[1::2]))
    finally:
        book.close()

    return {
        "directions": directions,
        "products": products,
        "meta": {
            "file": Path(path).name,
            "latestDate": max((r["date"] for r in directions + products if r["date"]), default=None),
            "directionCount": len(directions),
            "productCount": len(products),
            "duplicateDirections": dup_d,
            "duplicateProducts": dup_p,
            "invalidAsins": invalid,
            "exchangeRate": _number(settings.get("人民币/美元")),
            "freightRate": _number(settings.get("头程 ¥/kg")),
            "commissionRate": _percent(settings.get("佣金率")),
            "returnRate": _percent(settings.get("退货预留率")),
        },
    }
