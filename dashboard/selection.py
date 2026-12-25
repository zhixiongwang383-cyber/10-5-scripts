"""美日两站各自判断入选条件。只有父体证据与完整月口径共用。"""

import math
import re
from calendar import monthrange
from datetime import date

if __package__:
    from .radar import _EXCLUSIONS, normalize
else:
    from radar import _EXCLUSIONS, normalize


normalized = normalize
US_MIN_PRICE = 6
US_MIN_STARS = 3.5
JP_PROFILE = dict(months=6, minSales=300)
DEFAULT_PROFILE = dict(months=12, preferred=6, minSales=500, maxVariations=5, maxParentReviews=1000, maxPrice=20,
                       maxLong=30, maxMiddle=20, maxShort=10)
_STATES = ("优先复核", "符合条件", "待补数据", "未达门槛", "已排除")
# spring 可能是弹簧，fall 可能指跌落，仅排除明确的季节主题。
_PRODUCT_EXCLUSIONS = _EXCLUSIONS + (
    ("春秋季主题", r"春季|秋季|\b(?:spring|fall|autumn)\s+(?:bulletin board |porch |home |yard )?"
                  r"(?:decorations?|decor|wreaths?|needlepoint|garlands?|ornaments?|banners?)\b"),
    ("指定年份", r"20\d\d年?.{0,6}(?:日历|台历|挂历|墙历|计划本)"),
)


def _numeric(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def validate_profile(profile):
    # 兼容旧配置与已打开的旧表单，原始商品实重仍可用于单独的运费试算。
    if isinstance(profile, dict):
        profile = {key: value for key, value in profile.items() if key != "maxKg"}
        profile.setdefault("maxParentReviews", DEFAULT_PROFILE["maxParentReviews"])
    if not isinstance(profile, dict) or profile.keys() != DEFAULT_PROFILE.keys():
        raise ValueError("请完整填写产品筛选参数")
    for key, value in profile.items():
        if not _numeric(value) or value < 0 or (value == 0 and key not in ("minSales", "maxVariations", "maxParentReviews")):
            raise ValueError("父体月销量下限、变体数上限和父体评论数上限可为零，其余参数必须为正数")
        if key in ("months", "preferred", "minSales", "maxVariations", "maxParentReviews") and int(value) != value:
            raise ValueError("上架月数、父体月销量下限、变体数上限和父体评论数上限必须为整数")
    if profile["preferred"] > profile["months"]:
        raise ValueError("偏好月数不能超过上架月数上限")
    if not profile["maxLong"] >= profile["maxMiddle"] >= profile["maxShort"]:
        raise ValueError("包装尺寸上限请按最长边、中间边、最短边依次填写")
    return dict(profile)


def _month(asof, ago):
    year, month = divmod(asof.year * 12 + asof.month - 1 - ago, 12)
    return f"{year:04d}-{month + 1:02d}"


def jp_since(asof, months):
    """东京当天向前按日历月回推，月底遇到短月时取月末。"""
    year, month = map(int, _month(asof, months).split("-"))
    return date(year, month, min(asof.day, monthrange(year, month)[1])).isoformat()


def _growth(current, baseline):
    if current is None or not baseline:
        return None
    return (current - baseline) * 100 / baseline


def trend_metrics(series: dict, asof: date) -> dict:
    """以最近一个完整自然月为锚。月同比只需同期两点，年累计同比需完整 24 月。"""
    counts = []
    for ago in range(1, 25):
        n = series.get(_month(asof, ago))
        counts.append(n if _numeric(n) and n >= 0 else None)
    return {
        "mom": _growth(counts[0], counts[1]),
        "yoy": _growth(counts[0], counts[12]),
        "annual": None if None in counts else _growth(sum(counts[:12]), sum(counts[12:])),
    }


def _age(listed, asof):
    """从筛选日往回推日历月，遇短月时取当月最后一天。"""
    try:
        start = date.fromisoformat(listed)
    except (TypeError, ValueError):
        return None
    if start.isoformat() != listed or start > asof:
        return None
    months = (asof.year - start.year) * 12 + asof.month - start.month
    days = monthrange(start.year, start.month)[1]
    return round(months + (min(asof.day, days) - start.day) / days, 2)


def _exclusion(row):
    for key in ("historyStatus", "status"):
        status = row.get(key) or ""
        if any(s in status for s in ("不通过", "避雷", "已排除", "禁用")):
            return f"原记录标记为{status}"
    if row.get("excludeNote"):
        return row["excludeNote"]
    # 仅检查商品实际名称和核心词，避免因类目、品牌、旧备注中的词误判。
    for term in (normalize(row.get("keyword")), normalize(row.get("name"))):
        for reason, pattern in _PRODUCT_EXCLUSIONS:
            if hit := re.search(pattern, term):
                return f"{reason}（{hit[0]}）"
    return None


def _parent(row):
    value = row.get("parent")
    if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9]{10}", value.strip()):
        return value.strip().upper()


def _count(value):
    return _numeric(value) and value >= 0 and int(value) == value


def _conflicts(rows, previous_month, *, jp=False):
    """同父体证据只核对，不互相补齐。销量和变体总数只比较目标月份。"""
    observed = {}
    siblings = {}
    for row in rows:
        parent = _parent(row)
        if not parent:
            continue
        values = observed.setdefault(parent, {"sales": set(), "variations": set(),
                                               "parentListed": set(), "parentReviewCount": set()})
        listed = row.get("parentListed")
        if isinstance(listed, str) and listed:
            values["parentListed"].add(listed)
        if _count(row.get("parentReviewCount")):
            values["parentReviewCount"].add(row["parentReviewCount"])
        if jp:
            history_sales = (row.get("parentSalesHistory") or {}).get(previous_month)
            if _count(history_sales):
                values["sales"].add(history_sales)
        if row.get("salesMonth") != previous_month:
            continue
        child = (row.get("asin") or "").strip().upper()
        if child and child != parent:
            siblings.setdefault(parent, set()).add(child)
        if normalize(row.get("salesScope")) == "family" and _count(row.get("sales")):
            values["sales"].add(row["sales"])
        if _count(row.get("variations")):
            values["variations"].add(row["variations"])
    conflicts = {parent: {field for field, counts in values.items() if len(counts) > 1}
                 for parent, values in observed.items()}
    # 导入清单不一定完整，只用不同子体个数识别明显矛盾，不据此填补变体数。
    for parent, children in siblings.items():
        if any(len(children) > max(1, count) for count in observed[parent]["variations"]):
            conflicts[parent].add("variations")
    return conflicts


def _sales(row, previous_month, conflicts):
    value = row.get("sales")
    if not _parent(row):
        return None, "需有效的 10 位父 ASIN 及对应父体销量"
    if normalize(row.get("salesScope")) != "family":
        return None, "需父 ASIN 月销量，不能用子体或未知口径"
    if row.get("salesMonth") != previous_month:
        return None, f"需 {previous_month} 完整月父体销量"
    if "sales" in conflicts:
        return None, f"同父 ASIN 的 {previous_month} 父体销量有冲突"
    if not _count(value):
        return None, "需有效的父 ASIN 月销量"
    return value, None


def _jp_decision(row, since, minimum, previous_month, age, conflicts):
    failed, missing = [], []
    listed = row.get("parentListed")
    if age is None or listed == "1970-01-01":
        missing.append("需核实父体上架日期")
    elif "parentListed" in conflicts:
        missing.append("同父 ASIN 的父体上架日期有冲突")
    elif listed < since:
        failed.append(f"父体上架早于 {since}")
    elif any(_count(v) and v > 0 and m < listed[:7] for m, v in (row.get("parentSalesHistory") or {}).items()):
        missing.append("上架月份前已有父体销量，需核实上架日期")
    sales, warning = _sales(row, previous_month, conflicts)
    if "sales" in conflicts:
        missing.append(f"同父 ASIN 的 {previous_month} 父体销量有冲突")
    elif warning:
        missing.append(warning)
    elif sales <= minimum:
        failed.append(f"{previous_month} 父体销量 {sales} 件，须大于 {minimum} 件")
    if failed:
        return "未达门槛", "；".join(failed + missing)
    if missing:
        return "待补数据", "；".join(missing)
    return "符合条件", f"父体 {listed} 上架，{previous_month} 售出 {sales:,} 件，超过 {minimum} 件"


def window_metrics(series, asof, first_month=None):
    """基准月向前取完整自然月。仅在未截短的原始历史可证时按新词评价。"""
    def value(i):
        n = series.get(_month(asof, i))
        return n if _numeric(n) and n >= 0 else None

    def total(start, count):
        vals = [value(i) for i in range(start, start + count)]
        return sum(vals) if None not in vals else None

    known_month = (isinstance(first_month, str) and
                   re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", first_month))
    emerging = bool(known_month and _month(asof, 12) <= first_month <= _month(asof, 1)
                    and _numeric(series.get(first_month)) and series[first_month] > 0
                    and not any(isinstance(k, str) and k < first_month and _numeric(v) and v > 0
                                for k, v in series.items()))
    length = 6
    if emerging:
        # 从基准月往前连续取数，遇到缺月就停止，不能跨过断点拟合或填零。
        length = 0
        for i in range(1, 7):
            if _month(asof, i) < first_month or value(i) is None:
                break
            length += 1
    values = [value(i) for i in range(length, 0, -1)]
    slope = None
    if length >= 3 and None not in values:
        # 以月序号为横轴。斜率单位是每月搜索量的增量，保留未舍入的正负号。
        mean = (length - 1) / 2
        slope = sum((i - mean) * n for i, n in enumerate(values)) / sum(
            (i - mean) ** 2 for i in range(length))
    recent = total(1, 3)
    prior, last_year = total(4, 3), total(13, 3)
    return dict(quarterSearches=recent, prevQuarterSearches=prior, yearAgoSearches=last_year,
                quarterGrowth=_growth(recent, prior), quarterYoY=_growth(recent, last_year),
                slope=slope, windowMonths=length, emerging=emerging,
                sustainedDrop=bool(length >= 4 and None not in values[-4:]
                                   and all(a > b for a, b in zip(values[-4:-1], values[-3:]))))


def volume_growth(windows, metrics):
    """只评价同源搜索量的整体趋势。候选商品还要另核实 ASIN 引流证据。"""
    change, year_change = windows["quarterGrowth"], windows["quarterYoY"]
    annual, slope = metrics["annual"], windows["slope"]
    if windows["sustainedDrop"]:
        return "未达门槛", "核心词搜索量连续三个月下滑"
    if annual is not None and annual < 0:
        return "未达门槛", "核心词最近 12 个月搜索量合计同比下滑"
    if year_change is not None and year_change <= 0:
        return "未达门槛", "核心词近 3 个月搜索量合计同比未增长"
    if slope is not None and slope <= 0:
        return "未达门槛", f"核心词近 {windows['windowMonths']} 个月整体趋势未上升"
    if change is not None and change <= 0:
        return "未达门槛", "核心词近 3 个月搜索量未超过前 3 个月"
    if slope is None:
        return "待补数据", "老词需连续 6 个完整月，新词需至少连续 3 个完整月"
    if windows["emerging"]:
        return "新词增长", f"近 {windows['windowMonths']} 个月整体增长"
    if change is None or (year_change is None and (annual is None or annual <= 0)):
        return "待补数据", "需可比的两个 3 个月区间及同比数据，或核实新词起始月份"
    return "持续增长", "主引流词半年走势向上，近 3 个月超过前 3 个月，且有同比增长"


def traffic_growth(row, windows, metrics, asof):
    """单月环比仅供查看。更换核心词后旧词的自然位不能沿用。"""
    state, reason = volume_growth(windows, metrics)
    if state == "未达门槛":
        return state, reason
    word = normalize(row.get("keyword"))
    if not word or normalize(row.get("trafficKeyword")) != word:
        return "待补数据", "需反查确认该 ASIN 的主要引流词与核心词一致"
    page, rank = row.get("trafficPage"), row.get("trafficRank")
    if (not _count(page) or not 1 <= page <= 3 or not _count(rank) or rank < 1
            or _age(row.get("trafficDate"), asof) is None):
        return "待补数据", "需核实主引流词的自然排名页、页内自然位及曝光日"
    if state == "新词增长":
        reason = f"主引流词首次可见正搜索量为 {row['firstSearchMonth']}，{reason}"
    return state, reason


def _decision(row, limits, previous_month, age, recent, conflicts, growth):
    if reason := _exclusion(row):
        return "已排除", reason

    failed, missing = [], []
    historical = "age" in row and not row.get("parentListed")
    stars = row.get("starRating")
    if not _numeric(stars) or not 0 < stars <= 5:
        missing.append("需核实在售商品星级")
    elif stars < US_MIN_STARS:
        failed.append(f"在售商品 {stars:g} 星，低于 {US_MIN_STARS} 星")
    if growth[0] == "未达门槛":
        failed.append(growth[1])
    elif growth[0] == "待补数据":
        missing.append(growth[1])
    if age is None:
        missing.append("历史上架月数需补父体上架日期" if historical else "需核实父体上架日期")
    elif age > limits["months"]:
        failed.append(f"父体上架超过 {limits['months']} 个月")
    elif "parentListed" in conflicts:
        missing.append("同父 ASIN 的父体上架日期有冲突")

    reviews = row.get("parentReviewCount")
    if not _parent(row) or not _count(reviews):
        missing.append("需核实父体评论数")
    elif reviews > limits["maxParentReviews"]:
        failed.append(f"父体评论数 {reviews} 超过上限 {limits['maxParentReviews']}")
    elif "parentReviewCount" in conflicts:
        missing.append("同父 ASIN 的父体评论数有冲突")

    sales, warning = _sales(row, previous_month, conflicts)
    if warning:
        missing.append(warning)
    elif sales <= limits["minSales"]:
        failed.append(f"父 ASIN 月销量须大于 {limits['minSales']} 件")
    variations = row.get("variations")
    if not _count(variations):
        missing.append("需同父 ASIN 的变体总数")
    elif variations > limits["maxVariations"]:
        failed.append(f"变体数 {variations} 超过上限 {limits['maxVariations']}")
    elif "variations" in conflicts and row.get("salesMonth") == previous_month:
        missing.append(f"同父 ASIN 的 {previous_month} 变体数有冲突")

    price = row.get("price")
    if not _numeric(price):
        missing.append("缺少售价")
    elif not US_MIN_PRICE <= price <= limits["maxPrice"]:
        failed.append(f"售价须在 {US_MIN_PRICE} 至 {limits['maxPrice']} 美元之间（含边界）")
    sides = row.get("dimensions")
    if (not isinstance(sides, (list, tuple)) or len(sides) != 3
            or any(not _numeric(n) or n <= 0 for n in sides)):
        missing.append("需完整包装三边尺寸")
    else:
        bounds = [limits[k] for k in ("maxLong", "maxMiddle", "maxShort")]
        if any(n > bound for n, bound in zip(sorted(sides, reverse=True), bounds)):
            failed.append("包装尺寸超过 " + " × ".join(map(str, bounds)) + " cm")

    if row.get("riskNote"):
        missing.append(row["riskNote"])
    if failed:
        return "未达门槛", ("历史快照中" if historical else "") + "；".join(failed)
    if missing:
        return "待补数据", "；".join(missing)
    if recent:
        return "优先复核", f"星级与父体条件达标，父体近 {limits['preferred']} 个月上架，{growth[1]}"
    return "符合条件", f"{previous_month} 父体、商品星级、售价及包装尺寸达标，{growth[1]}"


def screen(products, trends, asof: date, profile=None, *, sorftime_trends=None, market="US") -> list[dict]:
    """保留输入顺序和原字段。美国站在同状态下优先两项新品占比都高的方向。"""
    if profile is not None and not isinstance(profile, dict):
        raise ValueError("产品筛选参数格式错误")
    jp = market == "JP"
    if jp:
        limits = {**JP_PROFILE, **(profile or {})}
        since = jp_since(asof, limits["months"])
    else:
        limits = validate_profile({**DEFAULT_PROFILE, **(profile or {})})
    previous_month = _month(asof, 1)
    products = list(products)
    conflicts = _conflicts(products, previous_month, jp=jp)
    cache, result = {}, []
    for row in products:
        # 精准词不能用商品名、方向键、类目或相似长尾词替代。
        keyword = normalize(row.get("keyword"))
        sorftime = row.get("source") == "Sorftime"
        source = (sorftime_trends or {}) if sorftime else trends
        key = sorftime, keyword
        if key not in cache:
            cache[key] = trend_metrics(source.get(keyword, {}) if keyword else {}, asof)
        metrics = cache[key]
        positive = sum(v is not None and v > 0 for v in metrics.values())
        parent = _parent(row)
        age = _age(row.get("parentListed"), asof) if parent else None
        issues = conflicts.get(parent, ())
        if jp:
            recent = row["parentListed"] >= since if age is not None else None
            state, reason = _jp_decision(row, since, limits["minSales"], previous_month, age, issues)
        else:
            recent = age <= limits["preferred"] if age is not None else None
            windows = window_metrics(source.get(keyword, {}), asof, row.get("firstSearchMonth"))
            growth = traffic_growth(row, windows, metrics, asof)
            state, reason = _decision(row, limits, previous_month, age, recent, issues, growth)
        selection = dict(state=state, reason=reason, ageMonths=age, recent=recent,
                         trendCount=positive, **metrics)
        if not jp:
            selection.update(trafficState=growth[0], trafficReason=growth[1], **windows)
        result.append({**row, "selection": selection})

    def priority(item):
        s = item["selection"]
        sales, _ = _sales(item, previous_month, conflicts.get(_parent(item), ()))
        if jp:
            return _STATES.index(s["state"]), -sales if sales is not None else 1, item.get("asin", "")
        market_row = item.get("sfMarket") or {}
        qty, volume = market_row.get("newShare"), market_row.get("newSalesShare")
        complete = _numeric(qty) and _numeric(volume)
        return (_STATES.index(s["state"]), s["recent"] is not True, not complete,
                -min(qty, volume) if complete else 0, -volume if complete else 0,
                not (_numeric(item.get("price")) and item["price"] >= 7),
                -sales if sales is not None else 1)

    for rank, item in enumerate(sorted(result, key=priority), 1):
        item["selection"]["rank"] = rank
    return result
