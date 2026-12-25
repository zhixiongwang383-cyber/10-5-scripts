"""真实临时 SQLite 文件与同端口 HTTP 测试，不触发任何 Sorftime 调用。"""
import json
import sqlite3
import tempfile
from contextlib import closing
import threading
import unittest
from datetime import date
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from dashboard import jp_workspace as jp, server

DAY = date(2027, 1, 15)
WORD = "日文試験用"
ASIN = "B099990001"
MARK = dict(market="JP", keyword=WORD, chinese="调研词", date="2027-01-12",
            monthly_search_volume=250, search_result_product_stats=dict(
                new_product_quantity_share=10, new_product_sales_volume_share=4, top3_listing_sales_volume_share=50))
OFFER = dict(market="JP", asin=ASIN, parent="B099990000", title="引き出し板", keyword=WORD,
             parentListed="2026-09-01", parentReviewCount=130, variations=4, price=2000, fba=300,
             pkgDimensionsCm="25 x 12 x 3", parentSales=310, salesMonth="2026-12",
             verifiedAt="2027-01-15", parentSalesHistory={"2026-11": 90})
TRENDS = [dict(market="JP", keyword=WORD, month=m, searchVolume=n)
          for m, n in zip(("2026-12", "2026-11", "2026-10"), (210, 250, 220))]
PACK = dict(rows=[MARK], offers=[OFFER], trends=TRENDS)
FIELDS = dict(cost=20, freight=5, fx=20, commission=10, tax=100, other=0, cpc=60, cvr=10)


def batch(**items):
    return dict(kind="sfPack", text=jp.dump(items or PACK))


class JapanWorkspaceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / jp.FILE.name

    def call(self, action="workspace", body=None, day=DAY):
        return jp.request(action, body, path=self.path, day=day)

    def test_preview_isolated_and_update(self):
        state = self.call()
        self.assertEqual((state["rows"], state["products"], state["trends"]), ([], [], {}))
        self.assertEqual(len(state["directions"]), len(jp.STARTERS))
        before = self.path.read_bytes()
        pre = self.call("preview", batch())
        self.assertEqual([r["state"] for r in pre["preview"]], ["长尾机会", "待测算", "搜索趋势"])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.call("import", batch()), self.call())
        self.assertEqual(self.call("preview", batch())["updates"], 5)
        self.assertEqual(self.call("import", batch())["products"][0]["state"], "待测算")
        self.assertEqual(self.call("calculate", dict(asin=ASIN, fields=FIELDS))["profit"], 300)
        self.assertEqual(self.call()["products"][0]["fields"], {})

    def test_import_errors_rollback_and_dates(self):
        self.call("import", batch())
        initial = self.call()
        for invalid in (dict(offers=[dict(OFFER, market="US")]), dict(offers=[dict(OFFER, currency="USD")]),
                        dict(offers=[dict(OFFER, verifiedAt="2026-12-28")]), dict(rows=[dict(MARK, date=None)]),
                        dict(rows=[dict(MARK, month="2026-12", date="2026-09-30")]),
                        dict(trends=[dict(TRENDS[0], month="2027-01")]),
                        dict(trends=[dict(TRENDS[0], market=None)]),
                        dict(offers=[dict(OFFER, verifiedAt="2027-01-01")])):
            pack = dict(PACK, rows=[dict(MARK, date="2027-01-13")])
            pack.update(invalid)
            with self.subTest(part=invalid), self.assertRaises(ValueError):
                self.call("import", batch(**pack))
            self.assertEqual(initial, self.call())

    def test_review_and_manual_plan_survive_updates(self):
        self.call("import", batch())
        self.call("scenario", dict(asin=ASIN, fields=FIELDS))
        review = dict(asin=ASIN, status="checked", evidence="核过实物", plan="拆分规格")
        with self.assertRaises(ValueError):
            self.call("review", dict(review, evidence=""))
        self.call("review", review)
        self.assertEqual(self.call()["products"][0]["state"], "可小批试投")
        self.call("import", batch(rows=[dict(MARK, date="2027-01-13")]))
        self.assertEqual(self.call()["products"][0]["state"], "可小批试投")
        self.call("import", batch(rows=[dict(MARK, risk_note="疑似商标", date="2027-01-14")]))
        p = self.call()["products"][0]
        self.assertEqual(p["state"], "待复核")
        self.assertEqual(p["review"]["plan"], review["plan"])
        self.assertEqual(p["review"]["status"], "pending")
        self.call("review", review)
        self.call("import", batch(offers=[dict(OFFER, title="別の仕様")]))
        self.assertEqual(self.call()["products"][0]["state"], "待复核")
        self.assertEqual(self.call(day=date(2027, 2, 1))["products"][0]["state"], "待补数据")

    def test_direction_favorite_rules(self):
        self.call("direction", dict(keyword="ＡＢＣ　小物"))
        with self.assertRaises(ValueError):
            self.call("direction", dict(keyword="abc 小物"))
        self.call("favorite", dict(key="k:abc 小物", add=True))
        self.assertIn("k:abc 小物", self.call()["favorites"])
        self.call("rules", dict(rules=dict(self.call()["defaults"], minSales=310)))
        self.assertEqual(self.call("import", batch())["products"][0]["state"], "未达门槛")
        with self.assertRaises(ValueError):
            self.call("rules", dict(rules={"maxPrice": 2}))

    def test_legacy_thresholds_replaced_and_new_rules_roundtrip(self):
        self.call()
        with closing(sqlite3.connect(self.path)) as db, db:
            old = dict(maxPrice=3980, months=18, minSales=80, maxParentReviews=400)
            db.execute("INSERT INTO settings VALUES('rules',?)", (jp.dump(old),))
        before = self.call()
        self.assertEqual(before["rules"], dict(months=6, minSales=300))
        self.assertEqual(before["since"], "2026-07-15")
        item = dict(OFFER, price=69800, variations=30, parentReviewCount=6000, pickReason="核对使用场景")
        selected, = self.call("import", batch(offers=[item]))["products"]
        self.assertTrue(selected["qualified"])
        changed = self.call("rules", dict(rules=dict(months=3, minSales=300)))
        self.assertFalse(changed["products"][0]["qualified"])
        self.assertEqual(self.call()["rules"], dict(months=3, minSales=300))
        self.call("rules", dict(rules=before["defaults"]))
        self.assertTrue(self.call()["products"][0]["qualified"])
        self.call("review", dict(asin=ASIN, status="blocked", evidence="人工弃选", plan=""))
        result, = self.call()["products"]
        self.assertFalse(result["qualified"])
        self.assertEqual((result["state"], result["pickReason"]), ("已排除", "核对使用场景"))

    def test_selection_batch_and_style_survive_reverification(self):
        original = dict(OFFER, batch="jp-20270115-12", brand="Brand", styleName="抽屉隔板", pickReason="看尺寸",
                        imageUrl="https://images-fe.ssl-images-amazon.com/images/I/61+ID._AC_UL300_SR300,200_.jpg")
        self.call("import", batch(offers=[original]))
        later = batch(offers=[dict(OFFER, batch="sorftime-jp-20270115")])
        self.call("preview", later)
        self.assertNotIn("lastBatch", self.call()["products"][0])
        self.call("import", later)
        p, = self.call("import", batch(offers=[OFFER]))["products"]
        self.assertEqual((p["batch"], p["lastBatch"]), ("jp-20270115-12", "sorftime-jp-20270115"))
        self.assertEqual((p["styleName"], p["brand"]), ("抽屉隔板", "Brand"))
        self.assertEqual(p["pickReason"], "看尺寸")
        self.assertEqual(p["image"], "https://m.media-amazon.com/images/I/61+ID.jpg")
        new = dict(OFFER, title="別の形", batch="jp-20270115-extra",
                   imageUrl="https://m.media-amazon.com/images/I/NewID.jpg")
        p, = self.call("import", batch(offers=[new]))["products"]
        self.assertNotIn("styleName", p)
        self.assertEqual((p["batch"], p["lastBatch"], p["image"]), (original["batch"], new["batch"], new["imageUrl"]))

    def test_http_jp_not_dependent_on_us_book(self):
        state = self.path.parent / "workspace.json"
        state.write_text('{"favorites":["p:B099990001"]}', encoding="utf8")
        http = server.LocalServer(("127.0.0.1", 0), server.Handler)
        self.addCleanup(http.server_close)
        http.workspace = server.Workspace(state)
        thread = threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(http.shutdown)

        def send(path, method="GET", body=None, expected=200):
            conn = HTTPConnection(*http.server_address, timeout=5)
            try:
                conn.request(method, path, None if body is None else jp.dump(body).encode(),
                             headers={"Content-Type": "application/json"})
                res = conn.getresponse()
                self.assertEqual(res.status, expected)
                return res.read()
            finally:
                conn.close()

        with patch.object(server.Handler, "log_message"), patch.object(http.workspace, "refresh",
                                                                       side_effect=AssertionError("读取 US")):
            self.assertIn(b"market=JP", send("/"))
            for asset in ("/market.js", "/jp.js", "/jp.css", "/jp-profit.js", "/jp-profit.css",
                          "/jp-data.css", "/jp-data.js", "/jp-products.css", "/jp-products.js",
                          "/jp-money.js", "/jp-money.css"):
                self.assertTrue(send(asset))
            self.assertEqual(json.loads(send("/api/jp/workspace"))["favorites"], [])
            send("/api/jp/favorite", "POST", {"key": "k:test", "add": True})
            self.assertEqual(json.loads(send("/api/jp/workspace"))["favorites"], ["k:test"])
            send("/api/jp/workspace", "POST", {}, expected=405)
            send("/api/jp/import", expected=405)
            with patch("dashboard.sorftime_live.query", return_value={"hits": []}) as call:
                send("/api/jp/sorftime-live", "POST", {"mode": "search", "keyword": "テスト"})
                self.assertEqual(call.call_args.kwargs["market"], "JP")
                self.assertEqual(call.call_args.args[2], dict(months=6, minSales=300))
        self.assertEqual(state.read_text("utf8"), '{"favorites":["p:B099990001"]}')

