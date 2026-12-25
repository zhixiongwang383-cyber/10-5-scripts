"""日本站只按父体上架时间和上月销量选款。关键词、成本和人工复核独立展示。"""

import re
from decimal import Decimal
from statistics import median

if __package__:
    from . import jp_compliance, jp_profit, selection
    from .radar import normalize
else:
    import jp_compliance, jp_profit, selection
    from radar import normalize

DEFAULTS = selection.JP_PROFILE.copy()
# 原雷达的分组仅用于查词，不决定选品。目标贡献率仅供试投测算。
RADAR = dict(minSearch=300, minTail=120, minShare=8, minNewSales=3, maxTop3=60,
             minOrganic=20, minLow100=25, maxTopClicks=40)
TRIAL_MARGIN = 15
EXCLUSIONS = (
    ("节庆或年份限定", r"クリスマス|ハロウィン|正月飾り|雛祭り|こどもの日|バレンタイン|20\d\d年?.{0,5}(?:手帳|カレンダー)"),
    ("定制款", r"名入れ|オーダーメイド|名前入り"),
    ("手机与智能手表周边", r"スマホ|スマートフォン|iphone|スマートウォッチ|apple ?watch"),
    ("服装尺码风险", r"(?:tシャツ|ワンピース|パジャマ|ジーンズ|下着)(?!用|収納|ケース|ハンガー)"),
)
STAGES = ("可小批试投", "待复核", "待测算", "待补数据", "继续观察", "利润不足", "未达门槛", "同父规格", "已排除")


def checked_rules(values):
    if not isinstance(values, dict) or values.keys() != DEFAULTS.keys():
        raise ValueError("日本站仅设置父体上架月数及上月销量下限。")
    for key, n in values.items():
        low, high = (1, 1200) if key == "months" else (0, 10**9)
        if type(n) not in (float, int) or not low <= n <= high or int(n) != n:
            raise ValueError("上架月数须为正整数，销量下限须为非负整数。")
    return {k: int(v) for k, v in values.items()}


def exclusion(row):
    if row.get("excludeNote"):
        return row["excludeNote"]
    for text in (normalize(row.get("keyword")), normalize(row.get("name"))):
        for reason, pattern in EXCLUSIONS:
            if hit := re.search(pattern, text):
                return f"{reason}（{hit[0]}）"


def momentum(series, months):
    points = [series.get(m) for m in months]
    med = median(points[:3]) if None not in points[:3] else None
    growth = None
    if None not in points and sum(points[3:]):
        growth = (sum(points[:3]) / sum(points[3:]) - 1) * 100
    return med, growth


def direction(row, series, day, months, rules):
    word = normalize(row["keyword"])
    med, growth = momentum(series, months)
    date = row.get("date") or ""
    fresh = (date <= day.isoformat() and (row["month"] == months[0] if row["month"]
                                          else date[:7] == day.isoformat()[:7]))
    checks = jp_compliance.flags(row["keyword"], row.get("name"))
    volume = row["searches"]
    tail = volume is not None and volume < rules["minSearch"]
    failed, missing = [], []
    if volume is None:
        missing.append("近 30 天搜索量")
    elif volume < rules["minTail"]:
        failed.append(f"搜索量低于 {rules['minTail']}")
    elif tail:
        if med is None:
            missing.append("长尾词近 3 个完整月搜索量")
        elif med < rules["minTail"]:
            failed.append(f"近 3 月搜索中位数低于 {rules['minTail']}")
    # JP keyword_detail 无 US 搜索结果新品统计。分口径核验，绝不跨口径补数。
    old = (("newShare", "minShare", "新品数占比"), ("newSalesShare", "minNewSales", "新品销量占比"),
           ("top3SalesShare", "maxTop3", "前三销量占比"))
    first = (("organicCount", "minOrganic", "首页自然位数"), ("low100Share", "minLow100", "自然位低评分数占比（100 档）"),
             ("top3ClickShare", "maxTopClicks", "前三点击占比"))
    if any(row.get(key) is not None for key, _, _ in old):
        channel, metrics = "results", old
        # 混合导入若两组齐全，独立核查两组，不用另一组抵消失败项或填补缺失项。
        if all(row.get(k) is not None for k, _, _ in old + first):
            metrics = old + first
    elif any(row.get(key) is not None for key, _, _ in first):
        channel, metrics = "firstPage", first
    else:
        channel, metrics = "unavailable", first
    for key, param, name in metrics:
        if row.get(key) is None:
            missing.append(name)
            continue
        n, limit = Decimal(str(row.get(key + "Exact", row[key]))), Decimal(str(rules[param]))
        upper = key in ("top3SalesShare", "top3ClickShare")
        if (n > limit if upper else n < limit):
            unit = "" if key == "organicCount" else "%"
            failed.append(name + ("超过" if upper else "低于") + f"{limit}{unit}")
    if channel == "firstPage" and growth is not None and growth < -20:
        failed.append("近三个月同词搜索总量较前三月下降超过 20%，先观察季节性")
    blocked = exclusion(row)
    if blocked:
        state, reason = "已排除", blocked
    elif not fresh:
        state, reason = "历史快照", "请补本月查询或上月统计快照"
    elif failed:
        state, reason = "继续观察", "、".join(failed)
    elif missing:
        state, reason = "待补数据", "缺少" + "、".join(missing)
    elif row.get("riskNote") or checks:
        state, reason = "待复核", row.get("riskNote") or "核对" + "、".join(c["label"] for c in checks)
    elif channel == "firstPage":
        state = "长尾机会" if tail else "常规机会"
        reason = "搜索需求、首页自然位样本、低评分数商品占比和前三点击占比达标，需另查父体动销"
    elif tail:
        state, reason = "长尾机会", "近 3 月搜索中位数达标，新品有成交，头部集中度在范围内"
    else:
        state, reason = "常规机会", "需求、新品数量和销量份额、头部集中度均达标"
    return dict(row, word=word, channel=channel, current=fresh, median=med, growth=growth, tail=tail, checks=checks,
                eligible=bool(fresh and not blocked and not failed and not missing), state=state, reason=reason)


def review_context(p, mark):
    # 数字更新不影响人工记录。商品、规格、核查项目或风险提示变化后重新复核。
    return [p["word"], p["parent"], p["name"], p["dimensions"], p.get("riskNote"),
            [c["id"] for c in p["checks"]], (mark or {}).get("riskNote")]


def decide(p, market):
    """已入选的款式另算复核/试投进度。改变成本或雷达数据不改变选品结果。"""
    base, review, calc = p["selection"], p["review"], p["calc"]
    if review.get("status") == "blocked":
        return "已排除", review["evidence"]
    if base["state"] not in ("优先复核", "符合条件"):
        return base["state"], base["reason"]
    if calc["margin"] is not None and (calc["margin"] < TRIAL_MARGIN or calc["profit"] <= 0):
        return "利润不足", "广告后贡献需为正且达到目标贡献率"
    alert = p.get("riskNote") or p.get("excludeNote") or (market or {}).get("riskNote")
    if (p["checks"] or alert) and review.get("status") != "checked":
        return "待复核", alert or "核对" + "、".join(c["label"] for c in p["checks"])
    if calc["margin"] is None:
        return "待测算", "补齐单件成本、汇率、实际费用和广告假设"
    if review.get("status") != "checked":
        return "待复核", "记录日文规格、差异点及合规核查依据"
    return "可小批试投", "新品达标，贡献率和人工复核已通过"


def evaluate(rows, offers, trends, reviews, scenarios, rules, day):
    months = [selection._month(day, ago) for ago in range(1, 7)]
    scored = [direction(row, trends.get(normalize(row["keyword"]), {}), day, months, RADAR) for row in rows]
    scored.sort(key=lambda d: (d["current"], d["date"] or d["month"] or ""), reverse=True)
    latest = {}
    for row in scored:
        row["latest"] = row["word"] not in latest
        latest.setdefault(row["word"], row)
    offers = [dict(p) for p in offers]
    for p in offers:
        p.update(originalRisk=p.get("riskNote"), originalExclusion=p.get("excludeNote"))
        word = normalize(p.get("keyword"))
        mark = latest.get(word)
        # 已排除方向的同词商品也不得进入试投。
        if reason := exclusion(p) or (mark and exclusion(mark)):
            p["excludeNote"] = reason
        p["word"] = word
        if not word:
            p["riskNote"] = p.get("riskNote") or "需补核心词"
    products = selection.screen(offers, trends, day, rules, market="JP")
    for p in products:
        asin = p["asin"]
        mark = latest.get(p["word"])
        if mark and not mark["current"]:
            mark = None
        p.update(review=reviews.get(asin, {}), fields=scenarios.get(asin, {}),
                 checks=jp_compliance.flags(p.get("keyword"), p.get("name"), mark and mark.get("name")),
                 calc=jp_profit.calculate(p, scenarios.get(asin, {})))
        review = p["review"]
        if (review.get("status") == "checked" and "context" in review
                and review["context"] != review_context(p, mark)):
            p["review"] = dict(review, status="pending", outdated=True)
        p["state"], p["reason"] = decide(p, mark)
    products.sort(key=lambda p: (STAGES.index(p["state"]), p["selection"]["recent"] is not True,
                                 -(p["calc"]["margin"] if p["calc"]["margin"] is not None else -1e10),
                                 -(p.get("sales") or 0), p["asin"]))
    seen = {}
    for p in products:
        if p["selection"]["state"] == "符合条件" and p["state"] != "已排除":
            other = seen.setdefault(p["parent"], p["asin"])
            if other != p["asin"]:
                p.update(state="同父规格", reason=f"同父体优先保留 {other}。本规格原判断为{p['state']}，{p['reason']}")
    for p in products:
        p["qualified"] = p["selection"]["state"] == "符合条件" and p["state"] not in ("同父规格", "已排除")
    return dict(rows=scored, products=products, months=months, asOf=day.isoformat(), rules=rules,
                since=selection.jp_since(day, rules["months"]), trialMargin=TRIAL_MARGIN,
                defaults=DEFAULTS, trends=trends, checks=jp_compliance.CHECKS, stages=STAGES)
