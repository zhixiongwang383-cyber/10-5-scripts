"""Sorftime 美日两站关键词。新版搜索结果、历史前三页和类目 Top100 指标严格分开。"""

import csv
import io
import json
import re
from decimal import Decimal, InvalidOperation

if __package__:
    from .offers import _date, _jp_meta, _month
    from .radar import _check_market, _number as _metric, _text, normalize, precheck
else:
    from offers import _date, _jp_meta, _month
    from radar import _check_market, _number as _metric, _text, normalize, precheck


DEFAULTS = dict(minSearch=1000, minShare=15)
_COLUMNS = {
    "market": "market amz_site keyword_support_site site marketplace marketplaceCode 站点 市场",
    "source": "source 来源 数据来源",
    "keyword": "keyword keywords 关键词 搜索词 核心词 方向原词",
    "name": "chinese keyword_cn keyword_cn_name name 中文翻译 中文名 关键词翻译",
    "month": "month data_month 统计月份 统计月 月份 数据月份",
    "date": "query_date query_time call_date date 查询日 查询日期 查询时间 采集日期",
    "searches": "monthly_search_volume search_volume searches 月搜索量",
    "stats": "search_result_product_stats",
    "newShare": "搜索结果新品数占比 搜索结果新品数量占比",
    "newSalesShare": "搜索结果新品销量占比",
    "top3SalesShare": "前三商品销量占比",
    "avgPrice": "均价",
    "oldCount": ("search_result_top3_pages_new_product_3m_count_share "
                 "前三页近3个月新品数占比 搜索结果前三页近3个月新品数占比 前三页近3个月新品数量占比"),
    "oldSales": ("search_result_top3_pages_new_product_3m_sales_share "
                 "前三页近3个月新品销售占比 搜索结果前三页近3个月新品销售占比"),
    "category": "source_category category path 类目 类目路径",
    "nodeId": "node_id 节点ID 类目ID",
    "page": "category_keywords_page page 页码",
    "riskNote": "risk_note 风险备注",
    "excludeNote": "exclude_note 排除原因",
    "brand": "has_brand_word is_brand_keyword 是否品牌词",
    "keywordCategory": "keyword_category 关键词分类",
    "scope": "metric_scope scope 统计口径",
    "pages": "page_range",
}
_STATS = {"newShare": "new_product_quantity_share", "newSalesShare": "new_product_sales_volume_share",
          "top3SalesShare": "top3_listing_sales_volume_share", "avgPrice": "avg_price"}
_SHORT = {"new_product_count_share": "shortCount", "new_product_sales_share": "shortSales"}
_EXPORT = {"新品数占比": "newShare", "新品销量占比": "newSalesShare", "新品销售占比": "newSalesShare",
           "前三商品销量占比": "top3SalesShare", "均价": "avgPrice"}
_CONTAINERS = ("structuredcontent", "data", "items", "result", "results", "records", "list", "rows",
               "categorykeywords", "keywords", "content")
_CONTEXT = ("market", "date", "month", "category", "nodeId", "page", "scope", "pages", "keywordCategory",
            "source", "directionKeyword")
_JP_FIRST_PAGE = {"organicCount": "organic_count", "low100Share": "organic_low_review_100_share",
                  "adCount": "ad_count"}
_JP_COLUMNS = {
    "firstpagecompetitionstats": "firstPage", "shareclickrate": "top3ClickShare",
    "首页自然位数": "organicCount", "自然位低评分数占比100档": "low100Share", "首页广告位数": "adCount",
    "前三点击占比": "top3ClickShare", "cpc": "cpc", "参考cpc日元": "cpc",
    "directionkeyword": "directionKeyword", "原始方向": "directionKeyword",
}


def _label(label):
    return re.sub(r"[\s_-]|\(%\)", "", normalize(label))


_FIELDS = {_label(alias): key for key, names in _COLUMNS.items() for alias in names.split()}


def checked_rules(fields):
    if not isinstance(fields, dict) or fields.keys() != DEFAULTS.keys():
        raise ValueError("请填写 Sorftime 月搜索量和新品数占比下限")
    for key, value in fields.items():
        if type(value) not in (float, int) or not 0 <= value <= (100 if key == "minShare" else 10**15):
            raise ValueError("月搜索量下限须为非负整数，新品数占比下限须在 0 到 100 之间")
    if int(fields["minSearch"]) != fields["minSearch"]:
        raise ValueError("月搜索量下限须为整数")
    return dict(fields)


def _number(value, *, percent=False):
    raw = normalize(value)
    if percent:
        raw = raw.removesuffix("%").strip()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", raw):
        return None
    try:
        number = Decimal(raw.replace(",", ""))
    except InvalidOperation:
        return None
    if percent:
        return number if number <= 100 else None
    if number <= 10**15 and number == int(number):
        return int(number)


def _jp_field(name, item):
    """只接收详情统计和工作台同口径导出，不能用别名绕过旧口径检查。"""
    if item in (None, ""):
        return None
    key = _FIELDS.get(name)
    if name == "searchvolume":
        raise ValueError("请提供同词 keyword_detail，不能使用类目搜索量。")
    if key == "pages" or (key == "scope" and normalize(item) != "results"):
        raise ValueError("日本站仅接受新版搜索结果口径。")
    if key in ("oldCount", "oldSales"):
        raise ValueError("日本站不接受历史前三页占比。")
    if name in ("avgprice", "均价") and re.search(r"\$|usd|美元", normalize(item)):
        raise ValueError("日本站不接受美元均价。")
    if "cpc" in name and re.search(r"\$|usd|美元|cny|rmb|人民币", name):
        raise ValueError("日本站参考 CPC 须为日元。")
    return _jp_meta(name, item)


def _jp_cpc(value):
    """精确匹配参考竞价。缺失、占位值和零价不表示免费流量。"""
    raw = normalize(value)
    if re.search(r"\$|usd|美元|cny|rmb|人民币|€|eur|£|gbp", raw):
        raise ValueError("日本站参考 CPC 须为日元。")
    raw = re.sub(r"^(?:jpy|¥)\s*|\s*(?:円|日元|jpy)$", "", raw)
    return _metric(raw, "avgPrice")


def _jp_stats(group, keyword):
    if group is None:
        return {}
    if not isinstance(group, dict):
        raise ValueError("首页及搜索结果统计须为同词 keyword_detail 中的对象。")
    for label, item in group.items():
        name = _label(label)
        _jp_field(name, item)
        if _FIELDS.get(name) == "keyword" and item and normalize(item) != normalize(keyword):
            raise ValueError("统计对象与外层关键词不一致。")
    return group


def _share(result, key, raw):
    number = _number(raw, percent=True)
    result[key] = float(number) if number is not None else None
    # 超过双精度有效位时，单独保留精确比较值，防止边界被截断。
    if number is not None and Decimal(str(result[key])) != number:
        result[key + "Exact"] = str(number)


def _jp_metrics(raw):
    """首页统计与搜索结果新品占比相互独立。首页对象不从平铺列补值。"""
    first = raw.get("firstPage")
    metrics = {k: first.get(field) for k, field in _JP_FIRST_PAGE.items()} if first is not None else raw
    direction = _text(raw.get("directionKeyword"))
    if len(direction) > 200 or (direction and not direction.replace("　", " ").isprintable()):
        raise ValueError("原始方向须为 200 个字符以内的单行文本。")
    result = dict(directionKeyword=direction or None, cpc=_jp_cpc(raw.get("cpc")),
                  organicCount=_number(metrics.get("organicCount")), adCount=_number(metrics.get("adCount")))
    _share(result, "low100Share", metrics.get("low100Share"))
    _share(result, "top3ClickShare", raw.get("top3ClickShare"))
    return result


def jp_detail(data):
    """在线详情进入预览前做同样的来源、统计对象和数值检查，只保留所需字段。"""
    for label, item in data.items():
        _jp_meta(_label(label), item)
    first = _jp_stats(data.get("first_page_competition_stats"), data.get("keyword"))
    stats = _jp_stats(data.get("search_result_product_stats"), data.get("keyword"))
    values = _jp_metrics(dict(firstPage=first, top3ClickShare=data.get("share_click_rate"), cpc=data.get("cpc")))
    return stats, {
        "share_click_rate": values.get("top3ClickShareExact", values["top3ClickShare"]),
        "cpc": values["cpc"],
        "first_page_competition_stats": {name: values.get(key + "Exact", values[key])
                                         for key, name in _JP_FIRST_PAGE.items() if name in first},
    }


def _unpack(value, inherited=None, depth=0, market="US"):
    """只继承采集信息和关键词分类，不向下传递数值指标。"""
    if depth > 10:
        raise ValueError("JSON 嵌套过深，请直接导入 Sorftime 关键词数组。")
    if isinstance(value, list):
        for entry in value:
            yield from _unpack(entry, inherited, depth + 1, market)
        return
    if not isinstance(value, dict) or None in value:
        raise ValueError("记录结构有误，请检查 JSON 对象或 CSV 列数。")
    if value.get("isError") or value.get("error_code"):
        raise ValueError("Sorftime 请求未成功，不能导入错误响应。")
    if value.get("type") == "text":
        if market == "JP":
            inherited = dict(inherited or {})
            for label, item in value.items():
                if meta := _jp_field(_label(label), item):
                    inherited[meta[0]] = meta[1]
        text = _text(value.get("text"))
        if text.startswith(("{", "[")):
            yield from _unpack(json.loads(text, parse_float=Decimal), inherited, depth + 1, market)
        return
    fields = {}
    nested = {}
    for label, item in value.items():
        name = _label(label)
        if market == "JP":
            if meta := _jp_field(name, item):
                fields[meta[0]] = meta[1]
                continue
        elif name in ("currency", "currencycode", "币种", "货币") and item:
            if normalize(item) not in ("usd", "$", "us$", "美元"):
                raise ValueError("关键词币种与所选站点不符。")
        if name in _CONTAINERS and isinstance(item, (dict, list)):
            nested[name] = item
            continue
        # 不去掉旧版缩写的下划线，避免误读类目 Top100 的 newproduct_sales_share。
        key = _SHORT.get(normalize(label)) or _FIELDS.get(name)
        if market == "JP" and not key:
            key = _JP_COLUMNS.get(name)
        if not key or item is None or item == "":
            continue
        if key == "market":
            _check_market(item, market)
            fields[key] = market
        elif key == "source" and re.search("mjjl|卖家精灵", normalize(item)):
            raise ValueError("请勿将卖家精灵数据作为 Sorftime 关键词导入。")
        elif key in fields and fields[key] != item:
            raise ValueError(f"同条记录的「{label}」有冲突。")
        else:
            fields[key] = item
    row = {**(inherited or {}), **fields}
    if "keyword" in fields:
        scope = normalize(row.get("scope"))
        if scope in ("results", "top3_3m"):
            for label, key in _EXPORT.items():
                if value.get(label) not in (None, ""):
                    row.setdefault(key, value[label])
            # 工作台导出的标准 JSON 必须明确来源和口径，不能直接信任其他来源的 newShare。
            if normalize(row.get("source")) == "sorftime":
                keys = [*_STATS, *_JP_FIRST_PAGE, "top3ClickShare"] if market == "JP" else _STATS
                for key in keys:
                    if key in value:
                        row.setdefault(key, value.get(key + "Exact", value[key]))
        if market == "JP":
            _check_market(row.get("market"), "JP")
            for field in ("stats", "firstPage"):
                if field in row:
                    _jp_stats(row[field], row["keyword"])
        yield row
    elif nested:
        shared = {key: row[key] for key in _CONTEXT if key in row}
        container = next(key for key in _CONTAINERS if key in nested)
        if market == "JP" and container == "categorykeywords":
            raise ValueError("请提供同词 keyword_detail，不能使用类目关键词列表。")
        yield from _unpack(nested[container], shared, depth + 1, market)
    elif "notice" not in value:
        raise ValueError("缺少 Sorftime 关键词，请检查 keyword 或「关键词」列。")


def _record(raw):
    keyword = _text(raw.get("keyword"))
    if not keyword:
        raise ValueError("关键词不能为空。")
    node = normalize(raw.get("nodeId"))
    page = _number(raw.get("page"))
    result = {
        "keyword": keyword, "name": _text(raw.get("name")) or None, "source": "Sorftime",
        "month": _month(raw.get("month")), "date": _date(raw.get("date")),
        "searches": _number(raw.get("searches")),
        "nodeId": node if node.isascii() and node.isdigit() else None,
        "page": page or None, "category": _text(raw.get("category")) or None,
        "riskNote": _text(raw.get("riskNote")) or None, "excludeNote": _text(raw.get("excludeNote")) or None,
    }
    branded = ("品牌词" in normalize(raw.get("keywordCategory"))
               or normalize(raw.get("brand")) in ("true", "y", "1", "是"))
    if not result["riskNote"] and branded:
        result["riskNote"] = "接口标注品牌词，需核对授权和兼容性"

    # 新版 keyword_detail 只读 search_result_product_stats，禁止从其他统计对象拼接。
    # 旧 V5.0 使用缩写和 page_range=1–3。page 是分页，不能证明指标范围。
    scope = normalize(raw.get("scope"))
    scoped = (scope in ("same_keyword_search_result_top3_pages_within_3_months", "top3_3m") or
              (not scope and re.fullmatch(r"1\s*[-–—~至]\s*3", normalize(raw.get("pages")))))
    if "stats" in raw:
        if scope == "top3_3m":
            raise ValueError("新版搜索结果统计不可标为历史前三页口径。")
        stats = raw["stats"] if isinstance(raw["stats"], dict) else {}
        metrics = {key: stats.get(field) for key, field in _STATS.items()}
        result["scope"] = "results"
    elif "oldCount" in raw or "oldSales" in raw or (scoped and ("shortCount" in raw or "shortSales" in raw)):
        if scope == "results":
            raise ValueError("历史前三页数据不可标为新版搜索结果口径。")
        metrics = {"newShare": raw.get("oldCount", raw.get("shortCount") if scoped else None),
                   "newSalesShare": raw.get("oldSales", raw.get("shortSales") if scoped else None)}
        result["scope"] = "top3_3m"
    else:
        metrics = raw
        result["scope"] = "top3_3m" if scope == "top3_3m" else "results"
    result["avgPrice"] = _metric(metrics.get("avgPrice"), "avgPrice")
    for key in ("newShare", "newSalesShare", "top3SalesShare"):
        _share(result, key, metrics.get(key))
    return result


def row_key(row):
    return normalize(row["keyword"]), row.get("month") or row.get("date") or "", row.get("scope", "results")


def combine(old, new):
    """按同词同统计月替换整个快照，未提供统计月时按查询日去重。"""
    result = {row_key(row): row for row in old}
    for row in new:
        key = row_key(row)
        previous = result.get(key, {})
        saved = {k: previous[k] for k in ("riskNote", "excludeNote") if previous.get(k)}
        result[key] = {**row, **saved}
    return list(result.values())


def parse_batch(text: str, *, market="US") -> list[dict]:
    text = _text(text).lstrip("\ufeff").strip()
    if not text:
        raise ValueError("请提供 Sorftime 关键词数据。")
    result = {}
    try:
        if text.startswith(("[", "{")):
            rows = _unpack(json.loads(text, parse_float=Decimal), market=market)
        else:
            delimiter = "\t" if "\t" in text.partition("\n")[0] else ","
            table = csv.DictReader(io.StringIO(text), delimiter=delimiter, strict=True)
            labels = [_label(header) for header in table.fieldnames or []]
            if len(labels) != len(set(labels)):
                raise ValueError("关键词 CSV 含有重复表头。")
            rows = (row for raw in table for row in _unpack(raw, market=market))
        for index, raw in enumerate(rows, 1):
            if index > 2000:
                raise ValueError("每批最多 2,000 条关键词，请分批导入。")
            row = _record(raw)
            if market == "JP":
                if row["scope"] != "results":
                    raise ValueError("日本站仅接受新版搜索结果口径。")
                row.update(market="JP", currency="JPY", **_jp_metrics(raw))
            # 同批重复词保留第一条，后续行仅补充排雷标记。
            selected = result.setdefault(row_key(row), row)
            for key in ("riskNote", "excludeNote"):
                if not selected[key] and row[key]:
                    selected[key] = row[key]
    except (csv.Error, json.JSONDecodeError, RecursionError, InvalidOperation) as exc:
        raise ValueError("数据格式有误，请检查 Sorftime JSON 或 CSV。") from exc
    if not result:
        raise ValueError("未找到 Sorftime 关键词记录。")
    return list(result.values())


def _decision(row, history, rules):
    if preliminary := precheck(row, history):
        return preliminary
    missing, failed = [], []
    searches = _number(row.get("searches"))
    share = _number(row.get("newShareExact", row.get("newShare")), percent=True)
    label = "前三页近3个月新品数占比" if row.get("scope") == "top3_3m" else "搜索结果新品数占比"
    if not normalize(row.get("keyword")):
        missing.append("关键词")
    for title, value, key, suffix in (("月搜索量", searches, "minSearch", ""),
                                      (label, share, "minShare", "%")):
        if value is None:
            missing.append(title)
        elif value <= Decimal(str(rules[key])):
            failed.append(f"{title} {value}{suffix}，要求 > {rules[key]}{suffix}")
    if failed:
        return "未达门槛", "；".join(failed)
    if missing:
        return "数据待补", "缺少" + "、".join(missing)
    return "优先复核", f"月搜索量和{label}达标，需核实父体、商品形态与合规风险"


def evaluate(rows, history, rules=None):
    if rules is not None and not isinstance(rules, dict):
        raise ValueError("请检查 Sorftime 筛选条件。")
    limits = checked_rules({**DEFAULTS, **(rules or {})})
    result = []
    for row in rows:
        state, reason = _decision(row, history, limits)
        result.append({**row, "state": state, "reason": reason})
    return result
