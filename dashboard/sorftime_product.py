"""将 Sorftime 详情和月度趋势转为相应站点的工作台导入行。"""

import re
from datetime import date

if __package__:
    from .offers import _amazon_image, _asin, _count, _date, _month, _text
    from .radar import _check_market, _number, normalize
    from .selection import _month as month_ago
else:
    from offers import _amazon_image, _asin, _count, _date, _month, _text
    from radar import _check_market, _number, normalize
    from selection import _month as month_ago


JP_CATEGORIES = {
    "ホーム＆キッチン": "家居厨卫", "ペット用品": "宠物用品", "DIY・工具・ガーデン": "工具园艺",
    "文房具・オフィス用品": "办公文具", "ホビー": "模型收藏", "おもちゃ": "玩具",
    "車＆バイク": "汽摩用品", "スポーツ＆アウトドア": "运动户外", "ドラッグストア": "日用护理",
    "パソコン・周辺機器": "电脑配件", "産業・研究開発用品": "工业用品", "ビューティー": "美妆个护",
    "ファッション": "服饰配件", "家電＆カメラ": "数码家电", "楽器・音響機器": "乐器音响",
    "ベビー＆マタニティ": "母婴", "食品・飲料・お酒": "食品饮料", "ゲーム": "电子游戏",
}


def jp_category(item):
    category = item.get("category")
    if isinstance(category, list) and category:
        category = category[0]
    if isinstance(category, str) and category.strip():
        return JP_CATEGORIES.get(category.strip(), category.strip())


def check_response(data, market):
    """在线查询已绑定站点。响应可能省略站点，显式标识冲突时不能重新贴标。"""
    if market not in ("US", "JP"):
        raise ValueError("未知 Sorftime 站点。")
    if not isinstance(data, dict):
        return
    for field in ("amz_site", "keyword_support_site", "market", "marketplace", "marketplaceCode", "site"):
        value = normalize(data.get(field))
        if value:
            _check_market(value, market)
    for field in ("currency", "currency_code", "currencyCode"):
        value = normalize(data.get(field))
        if not value:
            continue
        if market == "JP" and value not in ("jpy", "¥", "円", "日元", "日圆", "yen"):
            raise ValueError("Sorftime 日本站金额需使用日元。")
        if market == "US" and value not in ("usd", "$", "us$", "美元"):
            raise ValueError("Sorftime 美国站金额需使用美元。")


def market_price(raw, market, *, fee=False):
    if market == "JP":
        value = normalize(raw)
        if "$" in value or "usd" in value:
            raise ValueError("Sorftime 日本站金额需使用日元。")
        raw = re.sub(r"^(?:jpy|¥)\s*|\s*(?:円|日元|jpy)$", "", value)
    return _number(raw, "measure" if market == "JP" and fee else "avgPrice")


def _day(verified):
    stamp = _date(verified)
    if not stamp:
        raise ValueError("需提供有效的核验日期。")
    return date.fromisoformat(stamp)


def _monthly(points):
    """Sorftime 的月序列为 [yyyyMM, 值, ...]，周和日序列的日期有八位。"""
    result = {}
    if not isinstance(points, list) or len(points) % 2:
        return result
    for raw, value in zip(points[::2], points[1::2]):
        if not re.fullmatch(r"[0-9]{6}", str(raw)):
            continue
        month, count = _month(raw), _count(value)
        if month and count is not None and result.setdefault(month, count) != count:
            raise ValueError(f"Sorftime 在 {month} 返回了不同的数值，请核实月度趋势。")
    return result


def trend_rows(data, verified, *, market="US"):
    """从 keyword_trend(type=2) 中取最近 24 个完整月的搜索量，不补缺月。"""
    day = _day(verified)
    keyword = _text(data.get("keyword")) if isinstance(data, dict) else None
    if not keyword:
        return []
    check_response(data, market)
    start, end = month_ago(day, 24), month_ago(day, 1)
    series = _monthly(data.get("search_volume_trend"))
    site = {"market": market} if market == "JP" else {}
    return [dict(keyword=keyword, month=month, searchVolume=value, **site)
            for month, value in sorted(series.items()) if start <= month <= end]


def traffic_evidence(asin, keyword, terms, series, verified):
    """保存该 ASIN 反查的同词自然曝光。广告位和其他 ASIN 的词不能充当证据。"""
    day = _day(verified)
    result = {}
    word = normalize(keyword)
    if not word:
        return result
    if isinstance(series, dict) and normalize(series.get("keyword")) == word:
        check_response(series, "US")
        history = _monthly(series.get("search_volume_trend"))
        positive = [m for m, n in history.items() if n and m <= month_ago(day, 1)]
        if positive:
            result["firstSearchMonth"] = min(positive)
    for item in terms or []:
        if not isinstance(item, dict) or normalize(item.get("keyword")) != word:
            continue
        check_response(item, "US")
        if item.get("asin") and _asin(item["asin"]) != asin:
            continue
        rank = re.findall(r"\d+", str(item.get("latest_organic_position") or ""))
        when = _date(str(item.get("latest_organic_exposure_time") or "")[:10])
        if (len(rank) < 2 or not 1 <= int(rank[0]) <= 3 or not int(rank[1])
                or (len(rank) > 2 and int(rank[1]) > int(rank[2]))
                or not when or when > day.isoformat()):
            continue
        result.update(trafficKeyword=keyword, trafficPage=int(rank[0]),
                      trafficRank=int(rank[1]), trafficDate=when)
        break
    return result


def _package(value):
    # package_size_cm 为 ["长,宽,高"]，多个包装记录的尺寸不可按最小值拼接。
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if isinstance(value, str):
        value = value.split(",")
    if isinstance(value, list) and len(value) == 3:
        sides = [_number(n, "measure") for n in value]
        if all(sides):
            return " x ".join(map(str, sides))


def make_offer(detail, parent, trend, *, keyword, verified, batch, name=None, image=None, market="US"):
    """按 ASIN 核对三份独立证据，返回供 parse_offers(..., source='Sorftime') 导入的商品行。"""
    day = _day(verified)
    month = month_ago(day, 1)
    asin = _asin(detail.get("asin")) if isinstance(detail, dict) else None
    if not asin:
        raise ValueError("Sorftime 商品详情缺少有效 ASIN。")
    for payload in (detail, parent, trend):
        check_response(payload, market)

    family = _asin(detail.get("parent_asin"))
    if family == asin and not parent:
        parent = detail
    # 部分父体查询会重定向到代表子体。此时即使 parent_asin 相同也不能采信。
    if (not family or not isinstance(parent, dict) or _asin(parent.get("asin")) != family
            or (parent.get("parent_asin") and _asin(parent["parent_asin"]) != family)):
        parent = {}
    listed, online = _date(parent.get("listing_date")), _date(parent.get("online_date"))
    if market == "JP" and listed == "1970-01-01":
        # JP 不可售父体常返回 Unix 纪元占位值，不能用子体或采集日替代上架证据。
        listed = None
    if market == "JP" and online == "1970-01-01":
        online = None
    first = listed if listed and listed <= day.isoformat() else None
    if first and online and online < first:
        first = online
    reviews = _count(parent.get("review_count"))
    if market == "JP" and _date(parent.get("listing_date")) == "1970-01-01" and reviews == 0:
        reviews = None
    variations = _count(parent.get("variation_count"))

    history = {}
    if (family and (parent or market == "US") and isinstance(trend, dict) and _asin(trend.get("asin")) == family
            and str(trend.get("type")) in ("1", "SalesVolume")
            and str(trend.get("period", "Monthly")) in ("1", "Monthly")):
        history = _monthly(trend.get("data"))
    sales = history.get(month)
    evidence = [f"Sorftime {market} · {day} · product_detail 在售 ASIN {asin}"]
    if parent:
        evidence.append(f"父体 {family} 的 listing_date 为 {listed or '待补'}，online_date 为 {online or '待补'}")
        if first and first != listed:
            evidence.append("按较早的 online_date 计算上架时间")
        evidence.append(f"父体 review_count {reviews if reviews is not None else '待补'}，"
                        f"variation_count {variations if variations is not None else '待补'}")
    else:
        evidence.append("父体详情未核实")
    evidence.append(f"父体 {family or '待补'} 的 product_trend（SalesVolume，Monthly）"
                    f"{month} 为 {sales if sales is not None else '待补'}")
    row = dict(source="Sorftime", asin=asin, parent=family, title=_text(name) or _text(detail.get("title")),
               keyword=_text(keyword), verifiedAt=day.isoformat(), batch=batch, imageUrl=_amazon_image(image),
               parentListed=first, parentReviewCount=reviews, variations=variations,
               parentSales=sales, salesMonth=month if sales is not None else None,
               listed=_date(detail.get("listing_date")), price=market_price(detail.get("price"), market),
               fba=market_price(detail.get("fba_fee"), market, fee=True),
               pkgDimensionsCm=_package(detail.get("package_size_cm")),
               pkgWeightG=_number(detail.get("weight_g"), "measure"), evidence="；".join(evidence))
    if market == "US":
        stars = _number(detail.get("star_rating"), "measure")
        if stars is not None and 0 < stars <= 5:
            row.update(starRating=stars, ratingDate=day.isoformat())
    if market == "JP":
        start = month_ago(day, 3)
        if category := jp_category(detail):
            row["productCategory"] = category
        row.update(brand=_text(detail.get("brand")), starRating=_number(detail.get("star_rating"), "measure"),
                   commissionRef=market_price(detail.get("platform_fee"), market, fee=True))
        row["imageUrl"] = _amazon_image(detail.get("main_image")) or row.get("imageUrl")
        row.update(market="JP", currency="JPY",
                   parentSalesHistory={m: v for m, v in sorted(history.items()) if start <= m <= month})
    if first and any(value > 0 and period < first[:7] for period, value in history.items()):
        row["riskNote"] = "父体上架月份之前已有销量，请复查父体首次上架时间"
    return row
