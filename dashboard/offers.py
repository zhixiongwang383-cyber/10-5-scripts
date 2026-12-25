"""美日两站商品和关键词月搜索量导入。只解析已提供的数据，不请求外部服务。"""

import csv
import io
import json
import re
from datetime import date, datetime, timezone
from html import unescape

if __package__:
    from .radar import _check_market, _number, normalize
else:
    from radar import _check_market, _number, normalize


_COLUMNS = {
    "market": "market marketplace marketplacecode site amzsite keywordsupportsite 站点 市场 国家 国家站点",
    "source": "source datasource 来源 数据来源 来源平台",
    "currency": "currency currencycode 币种 货币",
    # keyword_research_trends 的实际返回字段拼写为 keywrod。
    "keyword": "keyword keywrod keywords corekeyword 核心词 核心关键词 关键词 精准词 搜索词",
    "month": "month salesmonth 销量月份 月份 统计月 统计月份 年月",
    "verified": "verifiedat verifieddate verificationdate 核验日期 核验时间 核验日 实际核验日",
    "asin": "asin 子asin 商品asin",
    "parent": "parent parentasin 父asin 父体asin",
    "parentListed": "parentlisted 父体上架日期 父体上架日 父体上架时间 父asin上架日期",
    "parentReviewCount": "parentreviewcount 父体评论数 父体评分数 父asin评论数 父asin评分数",
    "variations": "variations variationcount variationscount 变体数 变体数量 变体个数 变体总数",
    "title": "title name 标题 商品标题 产品标题 商品名称 产品名称",
    "price": "price priceusd 售价 售价usd 价格 价格usd 售价美元 竞品参考售价",
    "sales": "units sales 月销量 月销量件 月销 其他口径月销量",
    "childSales": "monthlysales",
    "familySales": ("parentsales parentmonthlysales parentasinsales parentasinmonthlysales parentunits parentunitsales "
                    "familysales familyunits 父体月销量 父体月销量件 父asin月销量 父asin月销量件 "
                    "父体asin月销量 父体月销 父asin月销"),
    "scope": "salesscope unitsscope 销量归属 销量口径",
    "listed": "availabledate listed 上架时间 上架日 上架日期 子体上架日期",
    "fba": "fba fbausd fbafee fbafeeusd fba费用 fba费用usd fba配送费 fba配送费usd",
    "dimensions": "pkgdimensions packagedimensions 包装尺寸",
    "dims_cm": "pkgdimensionscm packagedimensionscm 包装尺寸cm 包装尺寸厘米",
    "length": "pkglengthcm packagelengthcm 包装长cm 包装长度cm 包装长厘米",
    "width": "pkgwidthcm packagewidthcm 包装宽cm 包装宽度cm 包装宽厘米",
    "height": "pkgheightcm packageheightcm 包装高cm 包装高度cm 包装高厘米",
    "weight": "pkgweight packageweight 包装重量 包装实重",
    "kg": "pkgweightkg packageweightkg 包装重量kg 包装实重kg 包装重量千克",
    "g": "pkgweightg packageweightg 包装重量g 包装实重g 包装重量克",
    "riskNote": "risknote 风险备注",
    "excludeNote": "excludenote 排除原因",
    "searches": "search searches searchvolume monthlysearchvolume 搜索量 月搜索量 月搜",
}
_KEYS = {label: key for key, aliases in _COLUMNS.items() for label in aliases.split()}
_TREND_KEYS = {**_KEYS, "time": "month", "date": "month", "value": "searches"}
_OFFER_KEYS = {
    **_KEYS,
    "batch": "batch", "批次": "batch", "导入批次": "batch",
    "evidence": "evidence", "核验记录": "evidence", "核验证据": "evidence",
    "note": "note", "备注": "note", "开发备注": "note",
    "imageurl": "imageUrl", "商品图链接": "imageUrl",
    "starrating": "starRating", "商品星级": "starRating", "在售星级": "starRating",
    "traffickeyword": "trafficKeyword", "核实主引流词": "trafficKeyword",
    "trafficpage": "trafficPage", "自然排名页": "trafficPage",
    "trafficrank": "trafficRank", "页内自然位": "trafficRank",
    "trafficdate": "trafficDate", "自然曝光日": "trafficDate",
    "firstsearchmonth": "firstSearchMonth", "首次正搜索月": "firstSearchMonth",
    "ratingdate": "ratingDate", "星级核验日": "ratingDate",
}
_LENGTH = {
    "cm": 1, "厘米": 1, "centimeters": 1, "mm": 0.1, "毫米": 0.1,
    "in": 2.54, "inches": 2.54, "inch": 2.54, "英寸": 2.54, '"': 2.54, "′′": 2.54,
}
_WEIGHT = {
    "kg": 1, "千克": 1, "公斤": 1, "kilogram": 1, "kilograms": 1,
    "g": 0.001, "克": 0.001, "gram": 0.001, "grams": 0.001,
    **dict.fromkeys(("lb", "lbs", "pound", "pounds", "磅"), 0.45359237),
    **dict.fromkeys(("oz", "ounce", "ounces", "盎司"), 0.028349523125),
}


def _label(value):
    return re.sub(r"[\s_$()（）-]", "", normalize(value))


def _check_source(value, source):
    """缺省来源沿用导入入口，已有来源不可重标或混用。"""
    label = _label(value)
    if not label:
        return
    aliases = {"Sorftime": ("sorftime",), "MJJL": ("mjjl", "卖家精灵", "sellersprite")}
    declared = {key for key, names in aliases.items() if any(name in label for name in names)}
    if declared != {source}:
        raise ValueError(f"数据来源与 {source} 导入入口不一致，请按来源分别导入。")


def _jp_meta(name, value):
    """核对每一层显式声明。站点可从外层继承，但内层不得冲突。"""
    if value in (None, ""):
        return None
    key = _KEYS.get(name)
    if key == "market":
        _check_market(value, "JP")
        return "market", "JP"
    if key == "source":
        if _label(value) not in ("sorftime", "sorftimejp", "sorftime日本站", "sorftimemcp", "sorftimemcpjp"):
            raise ValueError("日本站数据来源须为 Sorftime，请勿混入其他平台或站点。")
        return "source", "Sorftime"
    if key == "currency":
        if normalize(value) not in ("jpy", "円", "日元", "日圆"):
            raise ValueError("日本站仅接受 JPY 日元金额。")
        return "currency", "JPY"


def _unpack(value, inherited, trends, source, depth=0, market="US"):
    """只展开数据容器，避免抓取相关 ASIN、请求参数或工具通知中的指标。"""
    if depth > 10:
        raise ValueError("JSON 嵌套过深，请直接导入记录数组。")
    if isinstance(value, list):
        for item in value:
            yield from _unpack(item, inherited, trends, source, depth + 1, market)
        return
    if not isinstance(value, dict) or None in value:
        raise ValueError("记录结构有误，请检查 JSON 对象或 CSV 列数。")
    if market == "JP" and (value.get("isError") or value.get("error_code")):
        raise ValueError("Sorftime 请求未成功，不能导入错误响应。")
    if normalize(value.get("resultStatus")) == "no_data":
        return
    fields = {}
    labels = _TREND_KEYS if trends else _OFFER_KEYS
    for label, item in value.items():
        name = _label(label)
        key = labels.get(name)
        if market == "JP":
            if any(s in normalize(label) for s in ("usd", "美元", "$")):
                raise ValueError("日本站不接受美元列，请使用日元。")
            if meta := _jp_meta(name, item):
                fields[meta[0]] = meta[1]
                continue
            if trends and item not in (None, "") and (
                    (name in ("scope", "统计口径", "channel") and _label(item) in
                     ("results", "firstpage", "top33m", "搜索结果", "首页竞争")) or
                    name in ("firstpagecompetitionstats", "searchresultproductstats",
                             "organiccount", "low100share", "top3clickshare", "首页自然位数",
                             "自然位低评分数占比100档", "前三点击占比", "前三商品点击占比")):
                raise ValueError("关键词竞争快照不能作为完整月趋势导入，请使用按月搜索量。")
            if trends and name == "monthlysearchvolume" and item not in (None, ""):
                raise ValueError("不能将近 30 天滚动搜索量作为完整月趋势导入。")
            key = {"pricejpy": "price", "售价jpy": "price", "售价日元": "price",
                   "fbajpy": "fba", "fba费用jpy": "fba", "fba费用日元": "fba",
                     "parentsaleshistory": "history", "父体销量序列": "history",
                     "stylename": "styleName", "中文款式名": "styleName",
                     "productcategory": "productCategory", "商品品类": "productCategory",
                     "pickreason": "pickReason", "看款理由": "pickReason",
                     "brand": "brand", "品牌": "brand", "starrating": "starRating", "商品星级": "starRating",
                     "commissionref": "commissionRef", "参考佣金jpy": "commissionRef"}.get(name, key)
            if key in ("price", "fba") and item not in (None, ""):
                item = normalize(item).removeprefix("¥").removesuffix("円").strip()
                if "$" in item or _number(item, "measure") is None:
                    raise ValueError("日本站售价和 FBA 费用请填日元数字。")
        elif name in ("pricejpy", "售价jpy", "售价日元", "fbajpy", "fba费用jpy", "fba费用日元"):
            raise ValueError("美国站不接受日元列。")
        if not key or item in (None, ""):
            continue
        if trends and name == "date" and re.fullmatch(r"[0-9]{4}-[0-9]{2}-01", normalize(item)):
            item = normalize(item)[:7]
        if key == "batch" and isinstance(item, str) and not item.strip():
            continue
        if key == "market":
            _check_market(item, market)
            fields[key] = market
        elif key == "source":
            _check_source(item, source)
        elif key == "currency":
            if normalize(item) not in ("$", "usd", "us$", "美元"):
                raise ValueError("仅支持美国站美元数据，请检查货币单位。")
        elif key in fields and fields[key] != item:
            raise ValueError(f"同一条记录的「{label}」存在冲突，请保留一个取值。")
        else:
            fields[key] = item
    if value.get("type") == "text" and isinstance(value.get("text"), str):
        text = value["text"].strip()
        if text.startswith(("[", "{")):
            yield from _unpack(json.loads(text), {**inherited, **fields}, trends, source, depth + 1, market)
        return
    if not trends and "scope" in fields and "scope" in inherited:
        outer, inner = _scope(inherited["scope"]), _scope(fields["scope"])
        if outer and inner and outer != inner:
            raise ValueError("商品销量归属与批次声明冲突，请核实单品和父体口径。")
    context = {**inherited, **fields}
    if trends and isinstance(value.get("series"), dict):
        # V2 的购买量、排名等也用 date/value，严格限定为月搜索量序列。
        for label, item in value["series"].items():
            if market == "JP":
                name = _label(label)
                _jp_meta(name, item)
                if labels.get(name) == "keyword" and item and normalize(item) != normalize(context.get("keyword")):
                    raise ValueError("趋势序列与外层关键词不一致。")
            elif labels.get(_label(label)) == "source":
                _check_source(item, source)
        points = value["series"].get("searchVolume")
        if not isinstance(points, list):
            raise ValueError("关键词趋势缺少月搜索量序列 series.searchVolume。")
        for point in points:
            if not isinstance(point, dict) or "value" not in point:
                raise ValueError("月搜索量序列格式有误，请检查 date 和 value。")
            if market == "JP" or point["value"] not in (None, ""):
                shared = {"keyword": context.get("keyword"), "market": context.get("market")}
                for row in _unpack(point, shared, True, source, depth + 1, market):
                    if market == "JP" and normalize(row.get("keyword")) != normalize(shared["keyword"]):
                        raise ValueError("趋势数据与外层关键词不一致。")
                    if point["value"] not in (None, ""):
                        yield row
        return
    if ("searches" if trends else "asin") not in fields:
        for key in ("content", "result", "data", "items", "list", "records", "rows", "trends"):
            if isinstance(value.get(key), (dict, list)):
                shared = ("market", "keyword", "month", "scope", "verified", "batch", "evidence", "note")
                carry = {k: context[k] for k in shared if k in context}
                yield from _unpack(value[key], carry, trends, source, depth + 1, market)
                return
        if "notice" in value and not fields:
            return
    yield context


def _read(text, source, trends=False, market="US"):
    if market == "JP" and source != "Sorftime":
        raise ValueError("日本站数据来源须为 Sorftime。")
    if source not in ("MJJL", "Sorftime"):
        raise ValueError("无法识别数据来源。")
    text = text.strip().lstrip("\ufeff").strip() if isinstance(text, str) else ""
    if not text:
        raise ValueError("请粘贴数据或选择非空文件。")
    try:
        if text.startswith(("{", "[")):
            rows = _unpack(json.loads(text), {}, trends, source, market=market)
        else:
            delimiter = "\t" if "\t" in text.partition("\n")[0] else ","
            csv_rows = csv.DictReader(io.StringIO(text), delimiter=delimiter, strict=True)
            headers = [_label(s) for s in csv_rows.fieldnames or []]
            if len(set(headers)) != len(headers):
                raise ValueError("CSV 含有重复表头，请核实后重试。")
            rows = (row for raw in csv_rows for row in _unpack(raw, {}, trends, source, market=market))
        count = 0
        for count, row in enumerate(rows, 1):
            if count > 2000:
                raise ValueError("每批最多 2,000 条，请拆分成多个文件。")
            if market == "JP":
                _check_market(row.get("market"), "JP")
            yield count, row
        if not count:
            raise ValueError("未找到可读记录，请检查数据数组或 CSV 表头和数据行。")
    except (csv.Error, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("无法解析数据，请检查 JSON 或 UTF-8 CSV 格式。") from exc


def _month(value):
    match = re.fullmatch(r"([12]\d{3})[-./年]?(0?[1-9]|1[0-2])月?", normalize(value))
    return f"{match[1]}-{int(match[2]):02d}" if match else None


def _date(value):
    raw = normalize(value)
    if re.fullmatch(r"\d{12,13}(?:\.0+)?", raw):
        return datetime.fromtimestamp(float(raw) / 1000, timezone.utc).date().isoformat()
    match = re.fullmatch(r"(\d{4})[-./年](\d{1,2})[-./月](\d{1,2})日?(?:[t ]\d{2}:\d{2}.*)?", raw)
    if match:
        try:
            return date(*map(int, match.groups())).isoformat()
        except ValueError:
            return None


def _measure(raw, units, default=""):
    match = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)\s*([^\d\s]*)", normalize(raw))
    if match:
        value = _number(match[1], "measure")
        factor = units.get(match[2] or default)
        if value and factor:
            return value * factor


def _dimensions(row):
    combined = row.get("dimensions", row.get("dims_cm"))
    if combined is None:
        return [_measure(row.get(k), _LENGTH, "cm") for k in ("length", "width", "height")]
    text = normalize(combined)
    parts = re.split("[x×*]", text)
    if len(parts) != 3:
        return [None] * 3
    unit = re.search(r'([a-z]+|英寸|厘米|毫米|"|′′)$', text)
    default = unit[1] if unit else "cm" if "dims_cm" in row else ""
    return [_measure(part, _LENGTH, default) for part in parts]


def _scope(value):
    text = _label(value)
    if text in ("asin", "child", "childasin", "singleasin", "单品", "单品asin", "子asin", "子体", "子体asin"):
        return "asin"
    if text in ("family", "parent", "parentasin", "父体", "父asin", "父体asin", "家族", "父体合计"):
        return "family"


def _count(value):
    """计数只接受非负整数，保留明确的零，不把缺失或非法值当作零。"""
    raw = normalize(value)
    if re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?", raw):
        return _number(raw, "searches")


def _sales(row, asin):
    scope = _scope(row.get("scope"))
    units = _count(row.get("sales"))
    if "familySales" not in row:
        # V2 asin_list 的 monthlySales 属于当前子体，不能继承外层的父体口径。
        if "childSales" in row and "sales" not in row:
            return _count(row["childSales"]), "asin"
        return units, scope
    if scope == "asin":
        raise ValueError(f"{asin} 的父体月销量与单品销量归属冲突，请核实后导入。")
    parent_units = _count(row["familySales"])
    if scope == "family" and units is not None and parent_units is not None and units != parent_units:
        raise ValueError(f"{asin} 的两列父体月销量冲突，请核实后导入。")
    # 未标注口径的 units 不能用来替换父体字段，尤其不能作为无效父体销量的回退值。
    return parent_units, "family"


def _text(value):
    return (value.strip() or None) if isinstance(value, str) else None


def _asin(value):
    text = normalize(value).upper()
    return text if re.fullmatch("[A-Z0-9]{10}", text) else None


def _amazon_image(value):
    """仅把 V2 商品图的合法文件名转到现有白名单域名，不转发查询参数。"""
    picture = _text(value)
    if not picture:
        return None
    # 日本站搜索结果带矩形裁切后缀，保留同一图片 ID，在既有 CDN 域名上显示完整主图。
    jp = re.fullmatch(
        r"https://(?:images-fe\.ssl-images-amazon\.com|m\.media-amazon\.com)/images/I/"
        r"((?:[a-zA-Z0-9_+~-]|%2[Bb])+)(?:\._AC_UL\d{1,4}_SR\d{1,4},\d{1,4}_)?\.(jpg|jpeg|png|webp)",
        picture,
    )
    if jp:
        return f"https://m.media-amazon.com/images/I/{jp[1]}.{jp[2]}"
    legacy = re.fullmatch(
        r"https://images-na\.ssl-images-amazon\.com/images/I/((?:[a-zA-Z0-9_+.~-]|%2[Bb])+\.(?:jpg|jpeg|png|webp))",
        picture,
    )
    if legacy:
        return "https://m.media-amazon.com/images/I/" + legacy[1]
    if re.fullmatch(
        r"https://m\.media-amazon\.com/images/(?:W/[a-zA-Z0-9_-]+/images/)?I/[a-zA-Z0-9_+.%~-]+\.(?:jpg|jpeg|png|webp)",
        picture,
    ):
        return picture


def parse_offers(text: str, source: str = "MJJL", *, market="US") -> list[dict]:
    """每个 ASIN 保留一条独立证据，不从同父体商品补字段，不推定销量归属。"""
    result = {}
    for i, row in _read(text, source, market=market):
        asin = _asin(row.get("asin"))
        if not asin:
            raise ValueError(f"第 {i} 条缺少有效的 10 位 ASIN。")
        weight_key = next((k for k in ("weight", "kg", "g") if k in row), "weight")
        title = _text(row.get("title"))
        sales, scope = _sales(row, asin)
        offer = {
            "asin": asin, "parent": _asin(row.get("parent")), "name": unescape(title) if title else None,
            # asin_list 的 availableDate 与 reviewCount 不能用作父体证据。
            "parentListed": _date(row.get("parentListed")),
            "parentReviewCount": _count(row.get("parentReviewCount")),
            "variations": _count(row.get("variations")),
            "keyword": _text(row.get("keyword")), "price": _number(row.get("price"), "avgPrice"),
            "sales": sales, "salesMonth": _month(row.get("month")),
            "salesScope": scope, "listed": _date(row.get("listed")),
            "dimensions": _dimensions(row),
            "weight": _measure(row.get(weight_key), _WEIGHT, weight_key),
            "fba": _number(row.get("fba"), "avgPrice"), "date": _date(row.get("verified")),
            "source": source, "url": f"https://www.amazon.com/dp/{asin}", "status": "待复核",
        }
        if market == "US":
            stars = _number(row.get("starRating"), "measure")
            if stars is not None and 0 < stars <= 5:
                offer["starRating"] = stars
                offer["ratingDate"] = _date(row.get("ratingDate")) or offer["date"]
            if word := _text(row.get("trafficKeyword")):
                offer["trafficKeyword"] = word
                offer["trafficPage"] = _count(row.get("trafficPage"))
                offer["trafficRank"] = _count(row.get("trafficRank"))
                offer["trafficDate"] = _date(row.get("trafficDate"))
            if first := _month(row.get("firstSearchMonth")):
                offer["firstSearchMonth"] = first
        if market == "JP":
            series = row.get("history", {})
            if isinstance(series, str):
                series = json.loads(series)
            if not isinstance(series, dict):
                raise ValueError("父体销量序列须为月份到件数的 JSON 对象。")
            history = {}
            for period, count in series.items():
                month, value = _month(period), _count(count)
                if not month or value is None or history.setdefault(month, value) != value:
                    raise ValueError(f"{asin} 父体销量序列无效或有冲突。")
            if scope == "family" and sales is not None and offer["salesMonth"]:
                if history.setdefault(offer["salesMonth"], sales) != sales:
                    raise ValueError(f"{asin} 父体销量与序列有冲突。")
            offer.update(market="JP", currency="JPY", url=f"https://www.amazon.co.jp/dp/{asin}",
                         parentSalesHistory=history, fba=_number(row.get("fba"), "measure"))
            for key in ("styleName", "brand", "pickReason", "productCategory"):
                if text := _text(row.get(key)):
                    offer[key] = text
            stars = _number(row.get("starRating"), "measure")
            if stars is not None and 0 < stars <= 5:
                offer["starRating"] = stars
            fee = _number(row.get("commissionRef"), "measure")
            if fee is not None and fee > 0:
                offer["commissionRef"] = fee
        if "batch" in row:
            batch = row["batch"]
            if not isinstance(batch, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", batch):
                raise ValueError(f"第 {i} 条批次标识仅限 1 至 48 位英文字母、数字、连字符或下划线。")
            offer["batch"] = batch
        if picture := _amazon_image(row.get("imageUrl")):
            offer["image"] = picture
        for field in ("riskNote", "excludeNote", "evidence", "note"):
            if _text(row.get(field)):
                offer[field] = row[field]
        if result.setdefault(asin, offer) != offer:
            raise ValueError(f"同批 ASIN {asin} 存在不同记录，请先核对月份、规格和数据来源。")
    return list(result.values())


def parse_trends(text: str, source: str = "MJJL", *, market="US") -> dict[str, dict[str, int]]:
    """同词、同月的多条数据不能相加；缺月不插值。"""
    result = {}
    for i, row in _read(text, source, trends=True, market=market):
        keyword = normalize(_text(row.get("keyword")))
        month = _month(row.get("month"))
        volume = _number(row.get("searches"), "searches")
        if not keyword or not month or volume is None:
            raise ValueError(f"第 {i} 条需提供核心词、有效月份和非负整数搜索量。")
        series = result.setdefault(keyword, {})
        if series.setdefault(month, volume) != volume:
            raise ValueError(f"关键词「{keyword}」在 {month} 的搜索量冲突，请核实后导入。")
    return {word: dict(sorted(series.items())) for word, series in result.items()}
