"""日本站 SQLite 工作库。按一次请求一个事务处理，不读取 US 快照或工作簿。"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

if __package__:
    from . import jp_exchange, jp_profit, jp_selection, offers, sorftime
    from .radar import normalize
else:
    import jp_exchange, jp_profit, jp_selection, offers, sorftime
    from radar import normalize

FILE = Path(__file__).resolve().parent.parent / "shared-direction-database-jp-working.sqlite3"
JST = timezone(timedelta(hours=9))
SCHEMA = """
CREATE TABLE IF NOT EXISTS directions(
    word TEXT PRIMARY KEY, keyword TEXT NOT NULL, name TEXT, category TEXT, focus TEXT);
CREATE TABLE IF NOT EXISTS snapshots(
    word TEXT NOT NULL, period TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(word,period));
CREATE TABLE IF NOT EXISTS offers(asin TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trends(
    word TEXT NOT NULL, month TEXT NOT NULL, searches INTEGER NOT NULL, PRIMARY KEY(word,month));
CREATE TABLE IF NOT EXISTS reviews(asin TEXT PRIMARY KEY REFERENCES offers(asin), payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scenarios(asin TEXT PRIMARY KEY REFERENCES offers(asin), payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS favorites(key TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, payload TEXT NOT NULL);
"""
# 选题假设，与实际查询结果分表。没有搜索量、销量、价格或通过结论。
STARTERS = [
    ("引き出し 仕切り", "抽屉分隔板", "家居收纳", "测量内宽和高度，核对可裁剪范围及固定方式"),
    ("傘 マーカー", "雨伞识别环", "出行配件", "核对伞柄直径、拆取手感及多色套装需求"),
    ("ケーブルタグ", "线缆标签", "办公整理", "按线径和可书写面积区分规格，实测擦拭后字迹"),
    ("網戸 補修シール", "纱窗修补贴", "家居修缮", "验证网目、颜色及粘贴后开合间隙"),
    ("マスキングテープ 収納", "和纸胶带收纳", "文具手作", "区分胶带卷宽度与直径，核对叠放高度"),
    ("鉢底ネット", "花盆底网", "园艺用品", "按盆底孔径、网孔和片数拆分，检查旺季偏差"),
    ("バッグハンガー 卓上", "桌边挂包钩", "出行配件", "说明适用桌板厚度，核对承重测试和防滑垫"),
    ("ファスナー 引き手", "拉链替换拉片", "家居修缮", "核对拉头孔径、开口结构和是否免工具安装"),
    ("ブックバンド", "书本束带", "文具手作", "区分文库本和 A5 规格，测量弹性和回弹"),
    ("棚板 ダボ", "层板托钉", "家居修缮", "按孔径和插入深度分词，核对承重与安装说明"),
    ("コードクリップ", "理线夹", "办公整理", "对照粘贴面材质与线径，复核残胶和脱落问题"),
    ("帽子 収納クリップ", "帽子收纳夹", "家居收纳", "区分夹帽檐和夹后带，检查夹痕与挂杆直径"),
]


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def init(path=FILE):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA)
        db.executemany("INSERT OR IGNORE INTO directions VALUES(?,?,?,?,?)",
                       [(normalize(row[0]), *row) for row in STARTERS])


def rules(db):
    row = db.execute("SELECT payload FROM settings WHERE key='rules'").fetchone()
    stored = json.loads(row[0]) if row else {}
    # 旧版配置包含售价/尺寸等门槛，不能把旧版 18 个月和 80 件继承到两项新规则。
    if "maxPrice" in stored:
        stored = {}
    return jp_selection.checked_rules({**jp_selection.DEFAULTS, **stored})


def snapshot(db, day):
    terms = {}
    for word, month, n in db.execute("SELECT word,month,searches FROM trends ORDER BY month"):
        terms.setdefault(word, {})[month] = n
    records = [json.loads(r[0]) for r in db.execute("SELECT payload FROM snapshots ORDER BY rowid DESC")]
    products = [json.loads(r[0]) for r in db.execute("SELECT payload FROM offers")]
    reviews = {a: json.loads(v) for a, v in db.execute("SELECT asin,payload FROM reviews")}
    scenarios = {a: json.loads(v) for a, v in db.execute("SELECT asin,payload FROM scenarios")}
    data = jp_selection.evaluate(records, products, terms, reviews, scenarios, rules(db), day)
    directions = [dict(zip(("word", "keyword", "name", "category", "focus"), row))
                  for row in db.execute("SELECT word,keyword,name,category,focus FROM directions ORDER BY rowid")]
    return dict(data, market="JP", directions=directions, exchange=jp_exchange.current(db),
                favorites=[r[0] for r in db.execute("SELECT key FROM favorites ORDER BY rowid DESC")])


def parse(body, day):
    raw, kind = body.get("text"), body.get("kind")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("请提供日本站数据。")
    if kind == "sfPack":
        parts = json.loads(raw, parse_float=str)
        if not isinstance(parts, dict) or parts.keys() - {"rows", "offers", "trends"}:
            raise ValueError("组合批次只接受 rows、offers 和 trends。")
        parts = {k: dump(v) for k, v in parts.items() if v != []}
    else:
        key = {"sorftime": "rows", "sfOffers": "offers", "sfTrends": "trends"}.get(kind)
        parts = {key: raw} if key else {}
    if not parts:
        raise ValueError("请选择有效的导入类型并提供记录。")
    rows = sorftime.parse_batch(parts["rows"], market="JP") if "rows" in parts else []
    products = offers.parse_offers(parts["offers"], "Sorftime", market="JP") if "offers" in parts else []
    series = offers.parse_trends(parts["trends"], "Sorftime", market="JP") if "trends" in parts else {}
    for row in rows:
        if not row["month"] and not row["date"]:
            raise ValueError("请标明关键词的查询日期或统计月份。")
        if row["date"] and row["month"] and row["month"] >= row["date"][:7]:
            raise ValueError("统计月份须在关键词查询当月之前。")
    for p in products:
        if p["date"] and any(m and m >= p["date"][:7] for m in [p["salesMonth"], *p["parentSalesHistory"]]):
            raise ValueError("父体销量须在核验日期前已结束的完整月份内。")
    for row in rows + products:
        if (row["date"] or "") > day.isoformat():
            raise ValueError("查询或核验日期不能晚于东京当天。")
        if len(row.get("keyword") or "") > 200:
            raise ValueError("核心词最多 200 个字符。")
    current = day.isoformat()[:7]
    periods = [r["month"] for r in rows] + [r["salesMonth"] for r in products]
    for item in [*series.values(), *(p["parentSalesHistory"] for p in products)]:
        periods.extend(item)
    if any(m and m >= current for m in periods):
        raise ValueError("统计月份、趋势和父体销量只能填东京时间已结束的完整月份。")
    return rows, products, series


def apply_batch(db, parts, day, preview):
    rows, products, series = parts
    seen, changed, updates = set(), set(), 0
    for row in rows:
        word, period, _ = sorftime.row_key(row)
        seen.add((word, period))
        if not row.get("directionKeyword"):
            prior_term = db.execute("SELECT payload FROM snapshots WHERE word=? ORDER BY period DESC LIMIT 1",
                                    (word,)).fetchone()
            if prior_term:
                row["directionKeyword"] = json.loads(prior_term[0]).get("directionKeyword")
        old = db.execute("SELECT payload FROM snapshots WHERE word=? AND period=?", (word, period)).fetchone()
        if old:
            updates += 1
            previous = json.loads(old[0])
            if (previous.get("date") or "") > (row.get("date") or ""):
                raise ValueError("已存在更新的同月关键词快照，不能用旧数据覆盖。")
            row = sorftime.combine([previous], [row])[0]
        db.execute("INSERT OR REPLACE INTO snapshots VALUES(?,?,?)", (word, period, dump(row)))
    for p in products:
        asin = p["asin"]
        changed.add(asin)
        old = db.execute("SELECT payload FROM offers WHERE asin=?", (asin,)).fetchone()
        if old:
            updates += 1
            prior = json.loads(old[0])
            if (prior.get("date") or "") > (p.get("date") or ""):
                raise ValueError(f"{asin} 已有更新核验，不能用更早或未标日期的记录覆盖。")
            if prior["parent"] and prior["parent"] == p["parent"]:
                p["parentSalesHistory"] = {**prior["parentSalesHistory"], **p["parentSalesHistory"]}
            if prior.get("image") and not p.get("image"):
                p["image"] = prior["image"]
            if prior.get("name") == p.get("name"):
                for key in ("styleName", "brand", "pickReason", "productCategory"):
                    if prior.get(key) and not p.get(key):
                        p[key] = prior[key]
            # 复核不能抹掉最初的选品批次。再次导入时另记本次批次。
            if prior.get("batch"):
                incoming = p.get("batch")
                p["batch"] = prior["batch"]
                if incoming and incoming != prior["batch"]:
                    p["lastBatch"] = incoming
                elif prior.get("lastBatch"):
                    p["lastBatch"] = prior["lastBatch"]
            if prior.get("excludeNote"):
                p["excludeNote"] = prior["excludeNote"]
        db.execute("INSERT INTO offers VALUES(?,?) ON CONFLICT(asin) DO UPDATE SET payload=excluded.payload",
                   (asin, dump(p)))
    for word, values in series.items():
        for month, n in values.items():
            updates += bool(db.execute("SELECT 1 FROM trends WHERE word=? AND month=?", (word, month)).fetchone())
            db.execute("INSERT OR REPLACE INTO trends VALUES(?,?,?)", (word, month, n))
    data = snapshot(db, day)
    if not preview:
        return data
    items = [dict(keyword=r["keyword"], month=r["month"] or r["date"], state=r["state"],
                  reason=r["reason"], searches=r["searches"], name=r["name"], newShare=r["newShare"],
                  newSalesShare=r["newSalesShare"], top3SalesShare=r["top3SalesShare"],
                  **{k: r.get(k) for k in ("channel", "organicCount", "low100Share", "adCount",
                                            "top3ClickShare", "cpc", "directionKeyword")})
             for r in data["rows"] if sorftime.row_key(r)[:2] in seen]
    items.extend(dict(keyword=p["asin"], month=p["salesMonth"], state=p["state"], reason=p["reason"],
                      sales=p["sales"], price=p["price"], name=p["name"])
                 for p in data["products"] if p["asin"] in changed)
    items.extend(dict(keyword=word, month=f"{len(values)} 个月", state="搜索趋势",
                      reason=f"{min(values)} 至 {max(values)}，缺月不补零") for word, values in series.items())
    return {"preview": items, "updates": updates}


def text_field(body, key, size=500):
    value = body.get(key, "")
    if not isinstance(value, str) or len(value) > size:
        raise ValueError(f"请填写不超过 {size} 个字符的文本。")
    return value.strip()


def change(db, action, body, day):
    if action == "rules":
        values = jp_selection.checked_rules(body.get("rules"))
        db.execute("INSERT OR REPLACE INTO settings VALUES('rules',?)", (dump(values),))
    elif action == "direction":
        keyword = text_field(body, "keyword", 200)
        if not keyword or not keyword.replace("　", " ").isprintable():
            raise ValueError("请填写单行日文关键词。")
        args = (normalize(keyword), keyword, text_field(body, "name"), text_field(body, "category"),
                text_field(body, "focus"))
        if not db.execute("INSERT OR IGNORE INTO directions VALUES(?,?,?,?,?)", args).rowcount:
            raise ValueError("日本站方向库已有相同关键词。")
    elif action == "favorite":
        key = text_field(body, "key")
        if not key.startswith(("p:", "k:")) or type(body.get("add")) is not bool:
            raise ValueError("请指定有效的收藏。")
        db.execute("INSERT OR IGNORE INTO favorites VALUES(?)" if body["add"] else
                   "DELETE FROM favorites WHERE key=?", (key,))
    elif action in ("review", "calculate", "scenario"):
        asin = offers._asin(body.get("asin"))
        row = db.execute("SELECT payload FROM offers WHERE asin=?", (asin,)).fetchone()
        if not row:
            raise ValueError("未找到该日本站商品。")
        if action == "calculate":
            return jp_profit.calculate(json.loads(row[0]), body.get("fields"))
        if action == "scenario":
            values = jp_profit.checked_scenario(body.get("fields"))
            db.execute("INSERT OR REPLACE INTO scenarios VALUES(?,?)", (asin, dump(values)))
        else:
            review = {k: text_field(body, k, 1200) for k in ("status", "evidence", "plan")}
            if review["status"] not in ("pending", "checked", "blocked"):
                raise ValueError("复核状态无效。")
            if review["status"] != "pending" and not review["evidence"]:
                raise ValueError("请填写复核依据或排除原因。")
            if review["status"] == "checked" and not review["plan"]:
                raise ValueError("请填写适配规格、差异点与日文推广计划。")
            if review["status"] == "checked":
                current = snapshot(db, day)
                item = next(p for p in current["products"] if p["asin"] == asin)
                mark = next((r for r in current["rows"] if r["word"] == item["word"] and r["current"]), None)
                review["context"] = jp_selection.review_context(item, mark)
            db.execute("INSERT OR REPLACE INTO reviews VALUES(?,?)", (asin, dump(dict(review, date=day.isoformat()))))
    else:
        raise ValueError("未知的日本站操作。")
    return snapshot(db, day)


def request(action, body=None, *, path=FILE, day=None):
    day = day or datetime.now(JST).date()
    if action != "workspace" and not isinstance(body, dict):
        raise ValueError("请提交日本站操作参数。")
    if isinstance(body, dict) and body.get("market", "JP") != "JP":
        raise ValueError("日本站操作不能指定其他站点。")
    parts = parse(body, day) if action in ("preview", "import") else None
    # 先获取公开牌价，避免在网络请求期间占用工作库写锁。
    quote = jp_exchange.fetch_quote() if action == "exchange-refresh" else None
    if not path.exists():
        init(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        if action == "sorftime-live":
            limits = rules(db)
        elif action == "preview":
            # 预览使用内存副本，绝不写入主库。
            with closing(sqlite3.connect(":memory:")) as copy:
                db.backup(copy)
                return apply_batch(copy, parts, day, True)
        else:
            db.execute("BEGIN" if action in ("workspace", "calculate") else "BEGIN IMMEDIATE")
            if action == "workspace":
                return snapshot(db, day)
            if action == "exchange-refresh":
                return jp_exchange.save(db, quote=quote)
            if action == "exchange":
                if "jpyPerCny" not in body:
                    raise ValueError("需要指定展示汇率或恢复使用中行折算价。")
                return jp_exchange.save(db, manual=body["jpyPerCny"])
            if action == "import":
                return apply_batch(db, parts, day, False)
            return change(db, action, body, day)
    if __package__:
        from .sorftime_live import query
    else:
        from sorftime_live import query
    return query(body, day, limits, market="JP")

