"""蓝海选品本地服务。工作簿始终只读，偏好和导入批次单独存放。"""

import argparse
import gzip
import json
import math
import os
import re
import sqlite3
import sys
import threading
import webbrowser
import zipfile
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

if __package__:
    from . import sorftime, jp_workspace
    from .radar import DEFAULTS, build_history, evaluate, normalize, parse_batch
    from .workbook import load_workbook_data
    from .offers import parse_offers, parse_trends
    from .selection import DEFAULT_PROFILE, US_MIN_PRICE, screen, trend_metrics, validate_profile, window_metrics
else:
    import sorftime, jp_workspace
    from radar import DEFAULTS, build_history, evaluate, normalize, parse_batch
    from workbook import load_workbook_data
    from offers import parse_offers, parse_trends
    from selection import DEFAULT_PROFILE, US_MIN_PRICE, screen, trend_metrics, validate_profile, window_metrics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BOOK = ROOT / "shared-direction-database-us-working.xlsx"
SNAPSHOT = HERE / "keywords.json"
PUBLIC = HERE / "public"
STATE = HERE / ".local" / "workspace.json"
ASSETS = {"/market.js": "text/javascript", "/jp.js": "text/javascript", "/jp.css": "text/css",
          "/jp-products.js": "text/javascript", "/jp-products.css": "text/css",
          "/jp-money.js": "text/javascript", "/jp-money.css": "text/css",
          "/jp-data.js": "text/javascript", "/jp-data.css": "text/css",
          "/jp-profit.js": "text/javascript", "/jp-profit.css": "text/css",
          "/": "text/html", "/app.js": "text/javascript", "/charts.js": "text/javascript",
          "/sorftime.css": "text/css", "/sorftime-ui.js": "text/javascript",
          "/selection-ui.js": "text/javascript", "/selection.css": "text/css",
          "/development.js": "text/javascript", "/development.css": "text/css",
          "/profit.js": "text/javascript", "/profit-ui.js": "text/javascript", "/profit.css": "text/css",
          "/app.css": "text/css", "/icons.svg": "image/svg+xml", "/logo.svg": "image/svg+xml"}
CN = timezone(timedelta(hours=8))
LIMIT = 8 * 1024 * 1024
SCENARIO_RATES = {"commission", "ads", "promo", "offsite", "returns"}
SCENARIO_FIELDS = SCENARIO_RATES | {"price", "shipping", "cost", "freight", "other", "fba", "storage", "qty"}


def now():
    return datetime.now(CN).isoformat(timespec="seconds")


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def embedded_images(book):
    """以工作簿中的图片 URL 为索引，不依赖 Excel 的行号或图片排列顺序。"""
    key = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    base = "xl/richData/"
    result = {}
    with zipfile.ZipFile(book) as z:
        try:
            rels = {el.get("Id"): el.get("Target") for el in
                    ET.fromstring(z.read(base + "_rels/rdRichValueWebImage.xml.rels"))}
            for image in ET.fromstring(z.read(base + "rdRichValueWebImage.xml")):
                link = rels.get(image.find("{*}address").get(key))
                target = rels.get(image.find("{*}blip").get(key)) or ""
                if link and re.fullmatch(r"\.\./media/[\w.-]+\.(jpeg|jpg|png)", target, re.I):
                    result[link] = "xl/" + target[3:]
        except (KeyError, AttributeError, ET.ParseError):
            pass  # 有些工作簿只有外链
    return result


def checked_rules(fields):
    # 兼容旧版工作台和更新前打开的表单，停用的参数不再参与校验或持久化。
    if isinstance(fields, dict) and "minPurchase" in fields:
        fields = {k: v for k, v in fields.items() if k != "minPurchase"}
    if not isinstance(fields, dict) or set(fields) != set(DEFAULTS):
        raise ValueError("请填写全部筛选参数")
    for name, value in fields.items():
        upper = 100 if name == "maxClick" else 1e9
        if type(value) not in (int, float) or not 0 <= value <= upper or not math.isfinite(value):
            raise ValueError("参数须为非负数，百分比不能超过 100")
    if fields["maxPrice"] < fields["minPrice"]:
        raise ValueError("最高均价不能低于最低均价")
    return fields


def checked_overrides(fields):
    """只保存手动调整项。未填成本保留为 null，不能被当作零成本。"""
    if not isinstance(fields, dict) or fields.keys() - SCENARIO_FIELDS:
        raise ValueError("毛利测算参数无效")
    result = {}
    for key, value in fields.items():
        if isinstance(value, str):
            value = value.strip() or None
            if value is not None:
                if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", value):
                    raise ValueError("毛利测算参数须为数字")
                value = float(value)
        if value is None and key not in ("price", "qty"):
            result[key] = None
            continue
        if type(value) not in (int, float) or not 0 <= value <= sys.float_info.max:
            raise ValueError("毛利测算参数须为非负有限数字")
        if key in SCENARIO_RATES and value > 100:
            raise ValueError("百分比应在 0 至 100 之间")
        if key == "price" and not value:
            raise ValueError("商品售价须大于零")
        if key == "qty":
            if value < 1 or value != int(value):
                raise ValueError("测算数量须为正整数")
            value = int(value)
        result[key] = value
    return result


def valid_supplier_url(url):
    if re.search(r"[\s\\\x00-\x1f\x7f]", url):
        return False
    try:
        parts = urlsplit(url)
        # urlsplit 在访问 port 属性时才校验端口格式与范围。
        parts.port
        return (parts.scheme in ("http", "https") and bool(parts.hostname)
                and parts.username is None and not re.search(r"[%<>^|]", parts.hostname))
    except ValueError:
        return False


def checked_suppliers(rows):
    # null 表示移出确定开发，空数组表示保留该产品，暂未填写供应商。
    if rows is None:
        return None
    if not isinstance(rows, list) or len(rows) > 3:
        raise ValueError("供应商须为列表，每个产品最多 3 家")
    limits = {"name": 80, "url": 2048, "contact": 300}
    result = []
    for row in rows:
        if not isinstance(row, dict) or row.keys() - limits.keys():
            raise ValueError("供应商信息格式无效")
        supplier = {}
        for key, limit in limits.items():
            value = row.get(key, "")
            if not isinstance(value, str) or len(value.strip()) > limit:
                raise ValueError("供应商名称、链接或联系方式格式无效或超出长度限制")
            supplier[key] = value.strip()
        if not any(supplier.values()):
            raise ValueError("请填写供应商信息或删除空白项")
        if supplier["url"] and not valid_supplier_url(supplier["url"]):
            raise ValueError("请填写有效的 HTTP 或 HTTPS 供应商链接，不得包含账号、密码或空白字符")
        result.append(supplier)
    return result


def radar_key(item):
    return (normalize(item["keyword"]), item.get("month") or "")


def combine(old, new):
    """同月同词优先使用新导入指标，保留本地已有的人工风险标记。"""
    rows = {radar_key(row): row for row in old}
    for row in new:
        key = radar_key(row)
        previous = rows.get(key, {})
        notes = {k: previous[k] for k in ("riskNote", "excludeNote") if previous.get(k)}
        rows[key] = {**row, **notes}
    return list(rows.values())


def merge_offers(*batches):
    """一个 ASIN 一条在售规格。不能把不同时间点的价格、包装、费用拼成一次核验。"""
    unique = {}
    for batch in batches:
        for row in batch:
            previous = unique.get(row["asin"], {})
            saved = {k: previous[k] for k in ("image", "riskNote", "excludeNote") if previous.get(k)}
            if previous.get("historyStatus"):
                saved["historyStatus"] = previous["historyStatus"]
            unique[row["asin"]] = {**row, **saved}
    return list(unique.values())


def merge_trends(*batches):
    result = {}
    for batch in batches:
        for term, series in batch.items():
            result.setdefault(normalize(term), {}).update(series)
    return result


class Workspace:
    def __init__(self, state=STATE):
        self.lock = threading.RLock()
        self.state_path = state
        self.jp_path = jp_workspace.FILE if state == STATE else state.parent / jp_workspace.FILE.name
        self.data = None
        self.wire = None

    def refresh(self):
        data = load_workbook_data(BOOK)
        examples = json.loads((ROOT / "dashboard/verified-offers.json").read_text("utf-8")) if (
            ROOT / "dashboard/verified-offers.json").exists() else {}
        photos = embedded_images(BOOK)
        images = {}
        for product in data["products"]:
            product.update(origin="工作库", historyStatus=product["status"])
            path = photos.get(product.pop("image"))
            if path:
                images[product["asin"]] = path
                product["image"] = "/api/image/" + product["asin"]
        history = build_history(ROOT, data["directions"])
        sample = json.loads(SNAPSHOT.read_text("utf-8"))
        seed = sample.pop("rows")
        state = {"favorites": [], "rows": [], "rules": dict(DEFAULTS), "importedAt": None,
                 "sfRows": [], "sfOffers": [], "sfRules": dict(sorftime.DEFAULTS), "sfTrends": {},
                 "offers": [], "trends": {}, "profile": dict(DEFAULT_PROFILE), "scenarios": {},
                 "development": {}}
        if self.state_path.exists():
            state.update(json.loads(self.state_path.read_text("utf-8")))
            state["rules"] = checked_rules({**DEFAULTS, **state["rules"]})
            state["sfRules"] = sorftime.checked_rules(state["sfRules"])
            # 仅在内存中补齐旧配置、移除停用参数，刷新时不改写本地快照。
            state["profile"] = validate_profile({**DEFAULT_PROFILE, **state["profile"]})
        data["meta"].update(historyCount=len(history), loadedAt=now(), photoCount=len(images),
                            profileDefaults=DEFAULT_PROFILE, offerSampleDate=examples.get("captured"),
                            offerSampleCalls=examples.get("calls", 0),
                            sample=sample, defaults=DEFAULTS, sfDefaults=sorftime.DEFAULTS, sampleCount=len(seed))
        self.offers = merge_offers(data.pop("products"), [
            dict(row, origin="MJJL 实测") for row in examples.get("offers", [])])
        self.trends = examples.get("trends", {})
        self.avoids = {normalize(term) for d in data["directions"]
                       if "避雷" in (d.get("status") or "")
                       for term in (d.get("keyword"), d.get("key"), *(d.get("aliases") or [])) if term}
        self.asof = None
        self.seed, self.state, self.images, self.history = seed, state, images, history
        self.data = data
        self.wire = None

    def radar(self, rows, rules=None):
        return evaluate(rows, self.history, rules or self.state["rules"])

    def full_data(self):
        if self.wire is None or self.asof != now()[:10]:
            self.wire = gzip.compress(encode({**self.data, **self.dynamic()}), compresslevel=3)
            self.asof = now()[:10]
        return self.wire

    def candidates(self, state):
        day = datetime.fromisoformat(now()).date()
        series = merge_trends(self.trends, state["trends"])
        offers = merge_offers(self.offers, state["offers"], state["sfOffers"])
        sf_series = state["sfTrends"]
        previous = {row["asin"]: row for row in merge_offers(self.offers, state["offers"])}
        month = (day.replace(day=1) - timedelta(days=1)).isoformat()[:7]
        markets = {}
        # 新版的近 30 天搜索量只能作快照。明确标注统计月时按基准月，否则限当月查询。
        for mark in sorftime.evaluate(state["sfRows"], self.history, state["sfRules"]):
            date = mark.get("date") or ""
            if mark.get("scope") != "results" or date > day.isoformat():
                continue
            matches = mark["month"] == month if mark.get("month") else date[:7] == day.isoformat()[:7]
            if not matches:
                continue
            word = normalize(mark["keyword"])
            if date >= (markets.get(word, {}).get("date") or ""):
                markets[word] = mark
        for row in offers:
            word = normalize(row.get("keyword"))
            if row.get("source") == "Sorftime":
                row["sfMarket"] = markets.get(word)
                old = previous.get(row["asin"])
                if old and old.get("source") != "Sorftime":
                    row["previous"] = {k: old.get(k) for k in ("batch", "source", "salesMonth", "sales",
                                                                 "salesScope", "parent", "parentReviewCount", "date")}
            if word and word in self.avoids:
                row["excludeNote"] = "核心词命中工作库避雷记录"
            row["searchHistory"] = (sf_series if row.get("source") == "Sorftime" else series).get(word, {})
        products = screen(offers, series, day, state["profile"], sorftime_trends=sf_series)
        # 同父体多条达标时仅保留排序最靠前的一条进入候选，不丢失其他规格的原始记录。
        seen = {}
        def market_passes(item):
            return (item.get("sfMarket") or {}).get("state") == "优先复核"

        for item in sorted(products, key=lambda x: (not market_passes(x), x["selection"]["rank"])):
            decision = item["selection"]
            if decision["state"] in ("优先复核", "符合条件"):
                family = item["parent"].strip().upper()
                if family in seen:
                    decision.update(state="已排除", reason="与 " + seen[family] + " 同父体，已留优先规格")
                else:
                    seen[family] = item["asin"]
            decision["blueOcean"] = (decision["state"] in ("优先复核", "符合条件") and market_passes(item)
                                     and decision["trafficState"] in ("持续增长", "新词增长"))
        return {"products": products, "profile": state["profile"], "scenarios": state["scenarios"],
                "asOf": day.isoformat(),
                "salesPeriod": month,
                "trendTerms": len(series.keys() | sf_series.keys())}

    def dynamic(self):
        state = self.state
        return {**self.candidates(state), "radar": self.radar(combine(self.seed, state["rows"])),
                "sorftime": sorftime.evaluate(state["sfRows"], self.history, state["sfRules"]),
                "sfRules": state["sfRules"],
                "rules": state["rules"], "favorites": state["favorites"], "development": state["development"],
                "importedAt": state["importedAt"], "importCount": len(state["rows"])}

    def save(self, **changes):
        updated = {**self.state, **changes}
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_bytes(encode(updated))
        os.replace(tmp, self.state_path)
        self.state = updated
        self.wire = None

    def sorftime_batch(self, body, save):
        """一次预览或保存同一轮的关键词、父体证据与月趋势，任一部分失败均不落盘。"""
        kind, raw = body["kind"], body.get("text")
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("请提供 Sorftime 美国站数据")
        if kind == "sfPack":
            pack = json.loads(raw, parse_float=str)
            if not isinstance(pack, dict) or pack.keys() - {"rows", "offers", "trends"}:
                raise ValueError("Sorftime 批次仅接受 rows、offers 和 trends")
            parts = {k: json.dumps(v, ensure_ascii=False) for k, v in pack.items() if v != []}
        else:
            parts = {{"sorftime": "rows", "sfOffers": "offers", "sfTrends": "trends"}[kind]: raw}
        if not parts:
            raise ValueError("没有可用的 Sorftime 记录")
        changes, state, preview, updates = {}, self.state, [], 0
        stamp = now()
        if "rows" in parts:
            rows = sorftime.parse_batch(parts["rows"])
            keys = {sorftime.row_key(r) for r in rows}
            merged = sorftime.combine(state["sfRows"], rows)
            updates += len(state["sfRows"]) + len(rows) - len(merged)
            changes["sfRows"] = merged
            preview.extend(sorftime.evaluate([r for r in merged if sorftime.row_key(r) in keys],
                                             self.history, state["sfRules"]))
        if "trends" in parts:
            batch = parse_trends(parts["trends"], source="Sorftime")
            old = state["sfTrends"]
            updates += sum(len(set(v).intersection(old.get(k, {}))) for k, v in batch.items())
            changes["sfTrends"] = merge_trends(old, batch)
            for word, months in batch.items():
                history = changes["sfTrends"][word]
                day = datetime.fromisoformat(stamp).date()
                windows = window_metrics(history, day)
                metrics = trend_metrics(history, day)
                summary = "　".join(label + ("待补" if n is None else f"{n:+.2f}%") for label, n in (
                    ("近 3 月较前 3 月", windows["quarterGrowth"]), ("近 3 月同比", windows["quarterYoY"]),
                    ("全年同比", metrics["annual"]), ("单月环比（参考）", metrics["mom"])))
                preview.append(dict(keyword=word, month=f"{len(months)} 个月", state="趋势", reason=summary))
        if "offers" in parts:
            offers = [dict(r, origin="本地导入", importedAt=stamp)
                      for r in parse_offers(parts["offers"], source="Sorftime")]
            changes["sfOffers"] = merge_offers(state["sfOffers"], offers)
            keys = {r["asin"] for r in offers}
            updates += len(keys.intersection(r["asin"] for r in self.offers + state["offers"] + state["sfOffers"]))
            if not save:
                result = self.candidates({**state, **changes})
                preview.extend(dict(keyword=r["asin"], month=r["salesMonth"], name=r["name"],
                                    sales=r["sales"], reviews=r["parentReviewCount"], **r["selection"])
                               for r in result["products"] if r["asin"] in keys)
        if not save:
            return {"preview": preview, "updates": updates}
        self.save(**changes)
        return self.dynamic()

    def product_asin(self, value):
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9]{10}", value):
            raise ValueError("请提交有效的 ASIN")
        asin = value.upper()
        if not any(row["asin"] == asin for batch in (self.offers, self.state["offers"], self.state["sfOffers"])
                   for row in batch):
            raise ValueError("工作台中没有该 ASIN")
        return asin

    def change(self, route, body):
        if not isinstance(body, dict):
            raise ValueError("需要 JSON 对象")
        if route == "/api/development":
            if body.keys() - {"expectedSuppliers"} != {"asin", "suppliers"}:
                raise ValueError("请提交有效的 ASIN 和供应链信息")
            asin = self.product_asin(body["asin"])
            development = self.state["development"].copy()
            if "expectedSuppliers" in body and checked_suppliers(body["expectedSuppliers"]) != development.get(asin):
                raise ValueError("该产品的开发状态或供应商信息已更新，请刷新后再编辑。")
            suppliers = checked_suppliers(body["suppliers"])
            if suppliers is None:
                development.pop(asin, None)
            else:
                development[asin] = suppliers
            self.save(development=development)
            return {"development": development}
        if route == "/api/scenario":
            if body.keys() != {"asin", "overrides"}:
                raise ValueError("请提交有效的 ASIN 和毛利测算参数")
            asin = self.product_asin(body["asin"])
            overrides = checked_overrides(body["overrides"])
            scenarios = self.state["scenarios"].copy()
            if overrides:
                scenarios[asin] = overrides
            else:
                scenarios.pop(asin, None)
            self.save(scenarios=scenarios)
            return {"scenarios": scenarios}
        if route == "/api/profile":
            submitted = body.get("profile")
            if isinstance(submitted, dict) and "maxParentReviews" not in submitted:
                # 旧表单不显示评论数上限，避免用户保存时重置已设定的值。
                submitted = {**submitted, "maxParentReviews": self.state["profile"]["maxParentReviews"]}
            if isinstance(submitted, dict) and "maxKg" in submitted and "maxVariations" not in submitted:
                # 较早的页面没有变体数字段，提交时沿用工作台原有上限。
                submitted = {**submitted, "maxVariations": self.state["profile"]["maxVariations"]}
            profile = validate_profile(submitted)
            if profile["maxPrice"] < US_MIN_PRICE:
                raise ValueError(f"美国站售价上限不能低于 {US_MIN_PRICE} 美元")
            result = self.candidates({**self.state, "profile": profile})
            self.save(profile=profile)
            return result
        if route == "/api/sorftime-rules":
            self.save(sfRules=sorftime.checked_rules(body.get("rules")))
            return self.dynamic()
        if route in ("/api/preview", "/api/import") and body.get("kind") in (
                "sorftime", "sfOffers", "sfTrends", "sfPack"):
            return self.sorftime_batch(body, route == "/api/import")
        if route in ("/api/preview", "/api/import") and body.get("kind") in ("offers", "trends"):
            kind = body["kind"]
            existing = self.state[kind]
            if kind == "offers":
                stamp = now()
                batch = [dict(row, origin="本地导入", importedAt=stamp)
                         for row in parse_offers(body.get("text"))]
                merged = merge_offers(existing, batch)
                changed = {row["asin"] for row in batch}
                updates = len(changed.intersection(row["asin"] for row in self.offers + existing))
            else:
                batch = parse_trends(body.get("text"))
                combined = merge_trends(self.trends, existing)
                updates = sum(len(set(values).intersection(combined.get(word, {}))) for word, values in batch.items())
                merged = merge_trends(existing, batch)
            result = self.candidates({**self.state, kind: merged})
            if route == "/api/preview":
                if kind == "offers":
                    preview = [dict(keyword=r["asin"], month=r["salesMonth"], **r["selection"])
                               for r in result["products"] if r["asin"] in changed]
                else:
                    today = datetime.fromisoformat(now()).date()
                    preview = []
                    for word, values in batch.items():
                        metrics = trend_metrics({**combined.get(word, {}), **values}, today)
                        preview.append(dict(keyword=word, month=f"{len(values)} 个月", state="趋势",
                                            reason="　".join(label + ("待补" if value is None else f"{value:+.2f}%")
                                               for label, value in zip(("环比", "同比", "全年"), metrics.values()))))
                return {"preview": preview, "updates": updates}
            self.save(**{kind: merged})
            return result
        if route == "/api/favorite":
            key = body.get("key")
            if not isinstance(key, str) or not 1 <= len(key) <= 600 or not isinstance(body.get("add"), bool):
                raise ValueError("无效的收藏项")
            favorites = [k for k in self.state["favorites"] if k != key]
            if body.get("add") is True:
                favorites.insert(0, key)
            self.save(favorites=favorites)
            return {"favorites": favorites}
        if route == "/api/rules":
            self.save(rules=checked_rules(body.get("rules")))
            return self.dynamic()
        if route in ("/api/preview", "/api/import"):
            raw = body.get("text")
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("请导入 MJJL 的 US 关键词数据")
            stamp = now()
            rows = [dict(row, sample="本地导入", importedAt=stamp) for row in parse_batch(raw)]
            existing = combine(self.seed, self.state["rows"])
            merged = combine(existing, rows)
            changed_keys = {radar_key(r) for r in rows}
            if route == "/api/preview":
                return {"preview": self.radar([r for r in merged if radar_key(r) in changed_keys]),
                        "updates": len(rows) + len(existing) - len(merged)}
            self.save(rows=combine(self.state["rows"], rows), importedAt=stamp)
            return self.dynamic()
        raise ValueError("未知操作")


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, mime="application/json; charset=utf-8", zipped=False):
        if not isinstance(body, bytes):
            body = encode(body)
        if zipped and "gzip" not in self.headers.get("Accept-Encoding", ""):
            body = gzip.decompress(body)
            zipped = False
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data: https://m.media-amazon.com; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        if zipped:
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(body)

    def handle_route(self, post):
        port = self.server.server_port
        host = self.headers.get("Host")
        path = urlsplit(self.path).path
        landing = not post and path == "/" and self.headers.get("Sec-Fetch-Mode") == "navigate"
        if (host not in (f"127.0.0.1:{port}", f"localhost:{port}")
                or self.headers.get("Origin", "http://" + host) != "http://" + host
                or (self.headers.get("Sec-Fetch-Site") == "cross-site" and not landing)):
            return self.reply(403, {"error": "仅允许本机同源访问"})
        if not post and path in ASSETS:
            asset = PUBLIC / ("index.html" if path == "/" else path[1:])
            return self.reply(200, asset.read_bytes(), ASSETS[path] + "; charset=utf-8")
        ws = self.server.workspace
        if post:
            length = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 0 < length <= LIMIT:
                raise ValueError("请提交 JSON，请求上限 8 MB")
            body = json.loads(self.rfile.read(length))
        if path.startswith("/api/jp/"):
            action = path.removeprefix("/api/jp/")
            if (post and action == "workspace") or (not post and action != "workspace"):
                return self.reply(405, {"error": "请求方法不适用"})
            result = jp_workspace.request(action, body if post else None, path=ws.jp_path)
            return self.reply(200, result)
        if post and path == "/api/sorftime-live":
            if not isinstance(body, dict):
                raise ValueError("查询参数无效")
            if __package__:
                from .sorftime_live import query
            else:
                from sorftime_live import query
            with ws.lock:
                if not ws.data:
                    ws.refresh()
                profile = dict(ws.state["profile"])
            # 网络请求不占用工作库锁。只读预览和确认写入分开。
            return self.reply(200, query(body, datetime.fromisoformat(now()).date(), profile))
        with ws.lock:
            if path == "/api/health" and not post:
                return self.reply(200, {"app": "blueocean", "ready": ws.data is not None, "markets": ["US", "JP"]})
            if not ws.data or (post and path == "/api/refresh"):
                ws.refresh()
            if (not post and path == "/api/workspace") or (post and path == "/api/refresh"):
                payload = ws.full_data()
            elif post:
                payload = None
                result = ws.change(path, body)
            elif path.startswith("/api/image/") and (photo := ws.images.get(path[11:])):
                with zipfile.ZipFile(BOOK) as archive:
                    content = archive.read(photo)
                return self.reply(200, content, "image/png" if photo.lower().endswith(".png") else "image/jpeg")
            else:
                return self.reply(404, {"error": "未找到资源"})
        if payload is not None:
            return self.reply(200, payload, zipped=True)
        return self.reply(200, result)

    def dispatch(self, post):
        try:
            self.handle_route(post)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except sqlite3.Error:
            self.reply(503, {"error": "日本站数据库不可读写，请检查文件权限、完整性或占用情况。"})
        except (OSError, zipfile.BadZipFile):
            self.reply(503, {"error": "本地文件不可读写。请确认工作库已保存、文件未损坏且目录可访问。"})
        except (ValueError, RecursionError) as exc:
            self.reply(400, {"error": str(exc)[:200]})
        except Exception:
            self.reply(500, {"error": "读取失败，请检查工作簿结构或导入数据。"})
            raise

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)


class LocalServer(ThreadingHTTPServer):
    # Windows 的 SO_REUSEADDR 允许抢占其他服务正在使用的端口。
    allow_reuse_address = os.name != "nt"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}/"
    try:
        server = LocalServer(("127.0.0.1", args.port), Handler)
    except OSError:
        if args.open:
            from urllib.request import urlopen
            try:
                with urlopen(base + "api/health", timeout=2) as response:
                    if json.load(response).get("app") == "blueocean":
                        webbrowser.open(base)
                        return
            except (OSError, ValueError):
                pass
        raise SystemExit(f"无法监听端口 {args.port}，请用 --port 指定其他本地端口。")
    server.workspace = Workspace()
    print(f"Blue Ocean   {base}   Ctrl+C to stop", flush=True)
    if args.open:
        webbrowser.open(base)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
