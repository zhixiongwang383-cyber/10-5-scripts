"""工作台只读查询。站点由后端路由指定，只返回预览所需的字段，不写工作库。"""

import json
from datetime import timedelta

if __package__:
    from .offers import _amazon_image, _asin, _count, _text
    from .radar import normalize
    from .selection import US_MIN_PRICE, US_MIN_STARS, jp_since, JP_PROFILE
    from .sorftime import parse_batch
    from .sorftime_client import Client
    from .sorftime_product import check_response, make_offer, market_price, traffic_evidence, trend_rows
else:
    from offers import _amazon_image, _asin, _count, _text
    from radar import normalize
    from selection import US_MIN_PRICE, US_MIN_STARS, jp_since, JP_PROFILE
    from sorftime import parse_batch
    from sorftime_client import Client
    from sorftime_product import check_response, make_offer, market_price, traffic_evidence, trend_rows


def _test(client):
    tools = client.tool_names()
    clock = client.call("get_time")["data"]
    usage = client.call("common_usage_query")["data"]
    time = _text(clock.get("current_time")) if isinstance(clock, dict) else None
    credits = _count(usage.get("credit_left")) if isinstance(usage, dict) else None
    if not time or credits is None:
        raise ValueError("Sorftime 未完整返回时间和积分信息。")
    return {"credits": credits, "tools": len(tools), "time": time}


def _fetch(client, market, method, **args):
    document = client.call(method, **args)
    check_response(document, market)
    data = document["data"]
    check_response(data, market)
    return data


def _search(client, keyword, profile, market, day):
    # 搜索结果只发现线索。滚动销量和子体日期不能证明上个完整月父体达标。
    if market == "US":
        filters = dict(price_range_min=US_MIN_PRICE, price_range_max=profile["maxPrice"],
                       star_range_min=US_MIN_STARS, variation_count_range_max=profile["maxVariations"])
    else:
        filters = dict(online_date_range_min=jp_since(day, profile.get("months", JP_PROFILE["months"])),
                       online_date_range_max=(day.replace(day=1) - timedelta(days=1)).isoformat())
    data = _fetch(client, market, "product_search", keyword=keyword, page=1, **filters)
    if data is None:
        return {"hits": []}
    if not isinstance(data, list):
        raise ValueError("Sorftime 未返回可识别的商品清单。")
    hits = {}
    for item in data:
        asin = _asin(item.get("asin")) if isinstance(item, dict) else None
        if not asin or asin in hits:
            continue
        check_response(item, market)
        price = market_price(item.get("price"), market)
        if market == "US" and (price is None or not US_MIN_PRICE <= price <= profile["maxPrice"]):
            continue
        if market == "US" and item.get("ratings") is not None:
            stars = market_price(item.get("ratings"), market)
            if stars is None or not US_MIN_STARS <= stars <= 5:
                continue
        hits[asin] = dict(asin=asin, title=_text(item.get("title")), price=price,
                          parent=_asin(item.get("parent_asin")))
        if market == "JP":
            hits[asin].update(market=market, currency="JPY")
            if image := _amazon_image(item.get("main_image")):
                hits[asin]["image"] = image
        if len(hits) == 20:
            break
    return {"hits": list(hits.values())}


def _verify(client, keyword, asin, day, market):
    detail = _fetch(client, market, "product_detail", asin=asin)
    if not isinstance(detail, dict) or _asin(detail.get("asin")) != asin:
        raise ValueError("Sorftime 未返回所选 ASIN 的详情，请核实商品链接。")
    family = _asin(detail.get("parent_asin"))
    parent = trend = None
    if family:
        parent = detail if family == asin else _fetch(client, market, "product_detail", asin=family)
        # 父体查询若跳回代表子体，保留待补。不可顺着返回的另一条链接继续取数。
        if (isinstance(parent, dict) and _asin(parent.get("asin")) == family
                and (not parent.get("parent_asin") or _asin(parent["parent_asin"]) == family)):
            trend = _fetch(client, market, "product_trend", asin=family, type="SalesVolume", period="Monthly")
        else:
            parent = None
    row = make_offer(detail, parent, trend, keyword=keyword, verified=day, market=market,
                     batch=f"sorftime-{market.lower()}-{day:%Y%m%d}")
    if market == "JP":
        return {"offers": [row], "trends": []}
    series = _fetch(client, market, "keyword_trend", keyword=keyword, type=2)
    same_term = isinstance(series, dict) and normalize(series.get("keyword")) == normalize(keyword)
    # 先查近期自然曝光，避免把手填的关键词直接当作该商品的引流证据。
    for page in range(1, 4):
        data = _fetch(client, market, "product_traffic_terms", asin=asin, page=page)
        terms = data if isinstance(data, list) else []
        row.update(traffic_evidence(asin, keyword, terms, series, day))
        if row.get("trafficKeyword") or len(terms) < 20:
            break
    return {"offers": [row], "trends": trend_rows(series, day, market=market) if same_term else []}


def _jp_keyword(data, day):
    if __package__:
        from .sorftime import jp_detail
    else:
        from sorftime import jp_detail

    # 只保留同一 keyword_detail 的指标，不带回无关商品、文档或服务通知。
    stats, first_page = jp_detail(data)
    selected = {key: stats[key] for key in ("new_product_quantity_share", "new_product_sales_volume_share",
                                            "top3_listing_sales_volume_share") if key in stats}
    selected["avg_price"] = market_price(stats.get("avg_price"), "JP")
    row = {key: data[key] for key in ("keyword", "chinese", "keyword_cn", "keyword_cn_name", "keyword_category",
                                      "has_brand_word", "is_brand_keyword", "directionKeyword", "原始方向") if key in data}
    return {**row, "market": "JP", "currency": "JPY", "source": "Sorftime", "date": day.isoformat(),
            "monthly_search_volume": _count(data.get("monthly_search_volume")),
            "search_result_product_stats": selected, **first_page}


def query(body, day, profile, market="US"):
    """先检查本地参数，再按模式发起最少量请求。拒绝从表单改写目标站点。"""
    allowed = ("test", "keyword", "search", "verify") + (("trend",) if market == "JP" else ())
    if not isinstance(body, dict) or body.get("mode") not in allowed:
        raise ValueError("请选择 Sorftime 连接测试、关键词、商品搜索或商品复核。")
    check_response(body, market)
    mode = body["mode"]
    if mode == "test":
        return _test(Client(market=market))
    keyword = _text(body.get("keyword"))
    if keyword and market == "JP":
        # 允许日文输入法常用的全角空格。换行符仍然不合法。
        keyword = keyword.replace("\u3000", " ")
    if not keyword or len(keyword) > 200 or not keyword.isprintable():
        raise ValueError("请提供单个有效关键词，最多 200 个字符。")
    if mode == "verify":
        asin = _asin(_text(body.get("asin")))
        if not asin:
            raise ValueError("请提供有效的 10 位 ASIN。")
        return _verify(Client(market=market), keyword, asin, day, market)
    client = Client(market=market)
    if mode == "search":
        return _search(client, keyword, profile, market, day)
    if mode == "trend":
        series = _fetch(client, market, "keyword_trend", keyword=keyword, type=2)
        if not isinstance(series, dict) or normalize(series.get("keyword")) != normalize(keyword):
            raise ValueError("未取得同一日文词的搜索趋势。")
        trends = trend_rows(series, day, market=market)
        if not trends:
            raise ValueError("未取得该关键词的完整月搜索量，请核对关键词或稍后重试。")
        return {"trends": trends}
    data = _fetch(client, market, "keyword_detail", keyword=keyword)
    if not isinstance(data, dict) or normalize(_text(data.get("keyword"))) != normalize(keyword):
        raise ValueError("Sorftime 未返回同一关键词的数据，请核实拼写。")
    if market == "JP":
        return {"rows": [_jp_keyword(data, day)]}
    rows = parse_batch(json.dumps(data, ensure_ascii=False))
    for row in rows:
        row["date"] = day.isoformat()
    return {"rows": rows}
