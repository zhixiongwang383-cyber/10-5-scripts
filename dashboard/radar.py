"""卖家精灵 US 关键词快照。独立评估线索，不改方向库或产品库。"""

import csv
import io
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path


DEFAULTS = dict(minSearch=1000, minRatio=3, maxClick=35, minPrice=0, maxPrice=20)
_COLUMNS = {
    "keyword": "keywords keyword 关键词 搜索词 关键词原词 关键词英文",
    "name": "keywordCn name 关键词翻译 关键词中文 中文翻译 翻译 中文名",
    "month": "month 月份 数据月份 统计月份 年月",
    "market": "market site amz_site keyword_support_site marketplace marketplaceCode 站点 市场 国家 国家站点",
    "searches": "searches searchVolume 月搜索量 搜索量 月搜",
    "purchases": "purchases 月购买量 购买量",
    "purchaseRate": "purchaseRate 购买率 月购买率",
    "products": "products 商品数 商品数量 产品数 产品数量",
    "supplyDemandRatio": "supplyDemandRatio 供需比",
    "avgPrice": "avgPrice 均价 平均价 平均价格 平均售价",
    "avgRatings": "avgRatings avgReviews 平均评分数 平均评论数 平均评价数",
    "bid": "bid PPC竞价 PPC广告竞价 PPC 建议竞价",
    "araClickRate": "araClickRate monopolyClickRate 点击集中度",
    "growth": "searchNearlyCr 近3个月增长率 近3个月搜索增长率 月搜索量近3个月增长率",
    "category": "category 类目 所属类目 主要类目",
    "brand": "hasBrandWord brand 是否品牌词 品牌词",
    "riskNote": "riskNote 风险备注",
    "excludeNote": "excludeNote 排除原因",
}
_FIELDS = {a.lower(): k for k, aliases in _COLUMNS.items() for a in aliases.split()}


def normalize(s) -> str:
    return " ".join(unicodedata.normalize("NFKC", "" if s is None else str(s)).lower().split())


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _check_market(market, target="US"):
    if target == "JP":
        if normalize(market) not in ("jp", "日本", "日本站", "amazon.co.jp", "amazon jp", "japan"):
            raise ValueError("日本站导入须明确标注 JP，请勿混入其他站点。")
        return
    if normalize(market) not in ("", "us", "usa", "美国", "美国站", "amazon.com", "amazon us", "united states"):
        raise ValueError("含有非美国站或无法识别的站点，请仅导入 Amazon US 数据。")


def _json_rows(value, month=None, depth=0):
    """只读记录数组，不遍历商品、广告或接口提醒字段。"""
    if depth > 6:
        raise ValueError("JSON 层级过深，请直接导入关键词数组。")
    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and item.get("type") == "text":
                text = _text(item.get("text"))
                if text.startswith(("{", "[")):
                    yield from _json_rows(json.loads(text), month, depth + 1)
            elif isinstance(item, dict) and any(isinstance(item.get(k), (dict, list))
                                                for k in ("data", "items", "content", "result")):
                yield from _json_rows(item, month, depth + 1)
            else:
                yield item, month
    elif isinstance(value, dict):
        for key in ("market", "site", "amz_site", "keyword_support_site", "marketplace", "marketplaceCode", "站点"):
            _check_market(value.get(key))
        for field in ("data", "items", "content", "result", "list", "records"):
            if field in value:
                yield from _json_rows(value[field], value.get("month", month), depth + 1)
                break


def _number(value, key, fraction=False):
    text = normalize(value).removeprefix("$").strip()
    if text.endswith("%") and key in ("purchaseRate", "araClickRate", "growth"):
        fraction = False
        text = text[:-1].strip()
    if "," in text and not re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", text):
        return None
    try:
        number = Decimal(text.replace(",", ""))
        if not number.is_finite() or number.copy_abs() > 1e15 or (number < 0 and key != "growth"):
            return None
        if fraction:
            number *= 100
    except InvalidOperation:
        return None
    if key in ("purchaseRate", "araClickRate") and number > 100:
        return None
    if key in ("searches", "products", "purchases") and number % 1:
        return None
    if key == "avgPrice" and not number:
        return None
    return int(number) if number == int(number) else float(number)


def _record(raw, month):
    fields = {}
    for label, value in raw.items():
        header = re.sub(r"\s+|[(](?:%|\$|usd)[)]", "", normalize(label))
        key = _FIELDS.get(header)
        if not key:
            continue
        if key in ("keyword", "name", "category", "excludeNote", "riskNote"):
            fields[key] = _text(value) or None
        elif key == "market":
            _check_market(value)
        elif key == "month":
            month = value or month
        elif key == "brand":
            fields[key] = {"true": True, "y": True, "是": True, "1": True,
                           "false": False, "n": False, "否": False, "0": False}.get(
                               str(value).lower().strip())
        else:
            # V1 araClickRate 和 V2 monopolyClickRate 均为小数，中文列按百分点读取。
            fields[key] = _number(value, key, header in ("purchaserate", "araclickrate", "monopolyclickrate"))
    match = re.fullmatch(r"(\d{4})[-./年]?(0?[1-9]|1[0-2])月?", normalize(month))
    fields["month"] = f"{match[1]}-{int(match[2]):02d}" if match else None
    categories = raw.get("searchDepartments")
    if not fields.get("category") and isinstance(categories, list):
        choices = (c for c in categories if isinstance(c, dict) and _text(c.get("label")))
        primary = max(choices, key=lambda c: _number(c.get("ratio"), "ratio") or 0, default={})
        fields["category"] = _text(primary.get("label")) or None
    return {k: fields.get(k) for k in _COLUMNS if k != "market"}


def parse_batch(text: str) -> list[dict]:
    """按规范化关键词和统计月去重，保留同批第一条，避免跨记录拼接指标。"""
    text = _text(text).lstrip("\ufeff").strip()
    if not text:
        raise ValueError("请先选择文件或粘贴关键词数据。")
    result = {}
    try:
        if text.startswith(("{", "[")):
            rows = _json_rows(json.loads(text))
        else:
            sep = "\t" if "\t" in text.partition("\n")[0] else ","
            rows = ((r, None) for r in csv.DictReader(io.StringIO(text), delimiter=sep, strict=True))
        for i, (raw, month) in enumerate(rows, 1):
            if i > 2000:
                raise ValueError("每批最多 2,000 条关键词，请分批导入。")
            if not isinstance(raw, dict) or None in raw:
                raise ValueError(f"第 {i} 条记录结构有误，请检查 JSON 对象或 CSV 列数。")
            if normalize(raw.get("resultStatus")) == "no_data":
                continue
            row = _record(raw, month)
            if not row["keyword"]:
                raise ValueError(f"第 {i} 条缺少关键词，请检查 keywords 或「关键词」列。")
            result.setdefault((normalize(row["keyword"]), row["month"]), row)
    except (json.JSONDecodeError, csv.Error, RecursionError) as exc:
        raise ValueError("数据格式有误，请检查 JSON 或 CSV。") from exc
    if not result:
        raise ValueError("没有可读的关键词记录，请检查 data.items 或 CSV 表头和数据行。")
    return list(result.values())


def build_history(root: Path, directions: list[dict]) -> set[str]:
    """合并最近的历史检索索引与当前工作库的关键词、方向键、中文名及显式别名。"""
    terms = set()

    def add(s):
        term = normalize(s)
        if term:
            terms.add(term)
            terms.update(p.strip() for p in term.split("|") if p.strip())

    index = max((root / "output").glob("*/history-index.json"),
                key=lambda p: (p.stat().st_mtime_ns, str(p)), default=None)
    if index:
        values = json.loads(index.read_text(encoding="utf-8-sig")).get("normalized_terms")
        if not isinstance(values, list):
            raise ValueError("最近的历史查重索引缺少 normalized_terms 词表。")
        for term in values:
            add(term)
    for d in directions:
        for value in (d.get("key"), d.get("keyword"), d.get("name"), *(d.get("aliases") or [])):
            add(value)
    return terms


_EXCLUSIONS = (
    ("手机、智能手表及配件", r"\b(?:smart ?phones?|(?:cell )?phones?|iphones?\d*|cellphones?|"
     r"(?:smart|apple|galaxy|pixel) ?watch(?:es)?|galaxy [sa]\d+|pixel \d+|oneplus \d+)\b|手机|智能手表"),
    ("节日或季节限定", r"\b(?:christmas|xmas|halloween|thanksgiving|easter|yule|valentine'?s day|"
     r"advent calendar|tree toppers?|summer|winter(?! white))\b|圣诞|万圣节|感恩节|复活节|夏季|冬季"),
    ("指定年份", r"\b20\d\d\b.*\b(?:planner|calendar)s?\b|\b(?:planner|calendar)s?\b.*\b20\d\d\b|20\d\d年.*(?:日历|台历|挂历)"),
    ("私人定制", r"\b(?:customi[sz]ed|personali[sz]ed|monogrammed|custom (?:name|photo|text|size|signs?|necklaces?)|made to (?:order|measure))\b|定制|订制"),
    ("传统服装", r"\b(?:t-?shirts?|shirts?|pants|jeans|dress(?:es)?|jackets?|coats?|pajamas?|underwear|"
     r"sweaters?|hoodies?|sneakers?|shoes?|boots?)\b(?! (?:rack|hanger|bag|organizer|cover|hook|stand|storage|box|tree|polish|brush|lace|repair|clip|holder|dryer|cleaner|mat))"
     r"|(?:睡衣|衬衫|夹克|连衣裙|内衣)(?!架|袋|盒|收纳)"),
    ("儿童用品或玩具，需核实适龄和资质", r"\b(?:kids?|babies|baby(?! (?:blue|shower))|toddlers?|children|toys?|dolls?)\b|儿童|婴儿|幼儿|玩具"),
    ("带电、危险品或特殊用途", r"\b(?:battery powered|wireless|bluetooth|aerosol|pesticide|fire starter|disinfectant|insecticide|supplements?)\b|无线充电|杀虫剂|喷雾剂|消毒剂"),
)
_RISK = (
    ("需确认是否为按单定制产品", r"\bcustom\b"),
    ("品牌、角色或专有词，需核对授权和兼容性", r"\b(?:disney|mickey mouse|snoopy|grinch|spongebob|jeep|ryobi|milwaukee|winix|nike|lego|apple|samsung|xiaomi|merch)\b"),
    ("用途或规格涉及安全、运输或适配问题", r"\b(?:electric|battery|detector|humidifier|liquid|spray|powder|cream|gel|medical|knife|replacement filter)\b"),
    ("用途较宽，需明确产品形态和差异点", r"^(?:gifts?(?: for .+)?|storage bins?|organizers?|rugs?|yoga mats?|charging cables?|decor|toys?)$"),
)


def precheck(row, history):
    """在按各平台口径比较数值前，共用历史查重、排除及风险提示。"""
    keyword, name = normalize(row.get("keyword")), normalize(row.get("name"))
    for term in (keyword, name):
        if term and term in history:
            return "历史重复", f"命中工作库或历史检索词「{term}」"
    if row.get("excludeNote"):
        return "已排除", row["excludeNote"]
    for reason, pattern in _EXCLUSIONS:
        hit = re.search(pattern, keyword) or re.search(pattern, name)
        if hit:
            return "已排除", f"{reason}（{hit[0]}）"
    if row.get("riskNote") or row.get("brand"):
        return "风险待核", row.get("riskNote") or "接口标注品牌词，需核对授权和兼容性"
    for reason, pattern in _RISK:
        if re.search(pattern, keyword):
            return "风险待核", reason


def _decision(row, history, rules):
    if preliminary := precheck(row, history):
        return preliminary
    checks = [
        ("searches", "月搜索量", ">", "minSearch"),
        ("supplyDemandRatio", "供需比", "≥", "minRatio"),
        ("araClickRate", "点击集中度", "≤", "maxClick"),
        ("avgPrice", "均价", "≥", "minPrice"),
        ("avgPrice", "均价", "≤", "maxPrice"),
    ]
    missing = [title for key, title in (("keyword", "关键词"), ("month", "统计月")) if not row.get(key)]
    failed = []
    for key, title, op, param in checks:
        value, limit = row.get(key), rules[param]
        if value is None:
            if title not in missing:
                missing.append(title)
        elif not {">": value > limit, "≥": value >= limit, "≤": value <= limit}[op]:
            suffix = "%" if key == "araClickRate" else " USD" if key == "avgPrice" else ""
            failed.append(f"{title} {value}{suffix}，要求 {op} {limit}{suffix}")
    if failed:
        return "未达门槛", "；".join(failed)
    if missing:
        return "数据待补", "缺少" + "、".join(missing)
    return "优先复核", "月搜索量、供需比、点击集中度和关键词均价达标，需核对产品形态、合规和采购空间"


def evaluate(rows: list[dict], history: set, rules: dict | None = None) -> list[dict]:
    if rules is not None and (not isinstance(rules, dict) or rules.keys() - DEFAULTS.keys()):
        raise ValueError("无法识别筛选条件，请检查参数。")
    limits = {**DEFAULTS, **(rules or {})}
    for key, value in limits.items():
        if type(value) not in (int, float) or not 0 <= value <= 1e15:
            raise ValueError("筛选条件需填写非负数字。")
    if limits["maxClick"] > 100:
        raise ValueError("百分比应为 0 至 100。")
    if limits["minPrice"] > limits["maxPrice"]:
        raise ValueError("最低均价不能高于最高均价。")
    result = []
    for row in rows:
        state, reason = _decision(row, history, limits)
        result.append({**row, "state": state, "reason": reason})
    return result
