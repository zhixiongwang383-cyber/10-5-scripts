"""日本站展示汇率。中行按 100 日元报价，商品测算按每元人民币可兑换的日元计。"""
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.request import urlopen


URL = "https://www.bankofchina.com/sourcedb/whpj/"
CN = timezone(timedelta(hours=8))
# 本机未缓存时可离线使用的已核对牌价，必须连同发布日一起展示。
INITIAL = {"date": "2026-12-21", "cnyPer100": 4.1475}
LIMIT = 1024 * 1024


class _Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = self.text = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.text = ""

    def handle_data(self, value):
        if self.text is not None:
            self.text += value

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.text is not None and self.row is not None:
            self.row.append(self.text.strip())
            self.text = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = self.text = None


def parse_quote(document, today):
    table = _Table()
    table.feed(document)
    names = ("货币名称", "中行折算价", "发布日期")
    columns = None
    for row in table.rows:
        if all(key in row for key in names):
            columns = [row.index(key) for key in names]
        elif columns and len(row) > max(columns) and row[columns[0]] == "日元":
            value, posted = row[columns[1]], row[columns[2]]
            match = re.fullmatch(r"(\d{4}[-/]\d{2}[-/]\d{2})(?:\s+\d{2}:\d{2}:\d{2})?", posted)
            if match and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
                stamp = date.fromisoformat(match[1].replace("/", "-"))
                price = float(value)
                if 0 < price < math.inf and stamp <= today:
                    return {"date": stamp.isoformat(), "cnyPer100": price}
    raise ValueError("未找到有效的日元中行折算价。")


def fetch_quote():
    """只请求固定的公开牌价页，不发送工作库或用户数据。"""
    try:
        with urlopen(URL, timeout=5) as response:
            content = response.read(LIMIT + 1)
        if len(content) <= LIMIT:
            return parse_quote(content.decode("utf-8-sig"), datetime.now(CN).date())
    except (OSError, HTTPException, ValueError):
        pass
    raise ValueError("中行牌价暂时不可用，已保留原汇率。可稍后更新或手动设置。")


def current(db):
    row = db.execute("SELECT payload FROM settings WHERE key='exchange'").fetchone()
    return json.loads(row[0]) if row else {"quote": dict(INITIAL), "manual": None}


def save(db, *, quote=None, manual=None):
    state = current(db)
    if quote is not None:
        if quote["date"] < state["quote"]["date"]:
            raise ValueError("返回的牌价早于现有记录，已保留较新的汇率。")
        state["quote"] = quote
    else:
        if manual is not None and (type(manual) not in (int, float) or not 1e-8 <= manual <= 1e12):
            raise ValueError("请输入 1 元人民币对应的日元数，汇率必须为正。")
        state["manual"] = manual
    db.execute("INSERT OR REPLACE INTO settings VALUES('exchange',?)", (json.dumps(state, allow_nan=False),))
    return state
