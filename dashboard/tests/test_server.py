"""使用临时端口和独立数据目录验证本地 HTTP 服务。"""

import gzip
import json
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from dashboard import radar, workbook

# server.py 支持从脚本目录直接启动。测试从项目根目录运行。
with patch.dict(sys.modules, radar=radar, workbook=workbook):
    from dashboard import server


class ServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.state = root / "workspace.json"
        snapshot = root / "keywords.json"
        snapshot.write_text('{"rows":[{"keyword":"existing term","month":"2026-10"}]}', encoding="utf-8")

        def read_book(path):
            return {"meta": {}, "directions": [{"keyword": "Existing Term"}], "products": []}

        isolated = patch.multiple(
            server, ROOT=root, BOOK=root / "sample.xlsx", SNAPSHOT=snapshot,
            load_workbook_data=read_book, embedded_images=lambda path: {},
        )
        isolated.start()
        self.addCleanup(isolated.stop)
        quiet = patch.object(server.Handler, "log_message", lambda *args: None)
        quiet.start()
        self.addCleanup(quiet.stop)
        self.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.httpd.workspace = server.Workspace(self.state)
        self.addCleanup(self.httpd.server_close)
        thread = threading.Thread(target=self.httpd.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(self.httpd.shutdown)

    def request(self, path, data=None, status=200, **headers):
        conn = HTTPConnection(*self.httpd.server_address, timeout=3)
        try:
            body = None if data is None else json.dumps(data).encode()
            conn.request("GET" if body is None else "POST", path, body,
                         {"Content-Type": "application/json", **headers})
            reply = conn.getresponse()
            raw = reply.read()
            self.assertEqual(reply.status, status, raw[:200])
            if reply.getheader("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return json.loads(raw) if reply.headers.get_content_type() == "application/json" else raw
        finally:
            conn.close()

    def test_local_workspace(self):
        self.assertIn(b"/app.js", self.request("/"))
        self.assertEqual(self.request("/api/health")["app"], "blueocean")
        state = self.request("/api/workspace", **{"Accept-Encoding": "gzip"})
        self.assertEqual(state["radar"][0]["state"], "历史重复")
        self.assertTrue(self.request("/api/health")["ready"])
        self.assertEqual(self.request("/api/workspace"), state)

    def test_preview_then_import_and_rescreen(self):
        payload = {"text": "关键词,月份,月搜索量,供需比,购买率,点击集中度,均价\n"
                           "pen holder,2026-11,2000,5,6%,25%,20"}
        preview = self.request("/api/preview", payload)
        self.assertEqual(preview["preview"][0]["state"], "优先复核")
        self.assertEqual(self.request("/api/workspace")["importCount"], 0)
        self.assertFalse(self.state.exists())
        imported = self.request("/api/import", payload)
        self.assertEqual(imported["importCount"], 1)
        self.assertEqual(self.request("/api/preview", payload)["updates"], 1)
        self.request("/api/rules", {"rules": {**imported["rules"], "minSearch": 2000}})
        reloaded = self.request("/api/refresh", {})
        results = {r["keyword"]: r["state"] for r in reloaded["radar"]}
        self.assertEqual(results["pen holder"], "未达门槛")

    @staticmethod
    def sf_pack():
        """2026-12-20 采集，销量和搜索趋势的基准月为 2026-11。"""
        term = "brass hooks"
        market = dict(keyword=term, query_date="2026-12-20", monthly_search_volume=1001,
                      search_result_product_stats=dict(new_product_quantity_share=15.01,
                                                       new_product_sales_volume_share=0))
        offer = dict(asin="B000000001", parent="P000000001", keyword=" Brass  Hooks ", title="黄铜挂钩",
                     variations=2, parentSales=501, salesMonth="2026-11", parentListed="2026-07-01",
                     parentReviewCount=1000, price=20, pkgDimensionsCm="30x20x10",
                     starRating=3.5, trafficKeyword=term, trafficDate="2026-12-19", trafficPage=1, trafficRank=2)
        trends = [dict(keyword=term, month=month, searchVolume=count)
                  for month, count in (("2026-11", 1200), ("2026-10", 1000), ("2026-09", 975),
                                       ("2026-08", 750), ("2026-07", 600), ("2026-06", 500),
                                       ("2025-09", 700), ("2025-10", 620), ("2025-11", 800))]
        return dict(rows=[market], offers=[offer], trends=trends)

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_pack_preview_import_and_reload(self, _clock):
        body = {"kind": "sfPack", "text": json.dumps(self.sf_pack())}
        result = self.request("/api/preview", body)
        self.assertEqual(result["updates"], 0)
        market, trend, offer = result["preview"]
        self.assertEqual((market["scope"], market["newShare"], market["state"]), ("results", 15.01, "优先复核"))
        self.assertEqual((trend["state"], trend["month"]), ("趋势", "9 个月"))
        self.assertTrue(offer["blueOcean"])
        self.assertEqual((offer["mom"], offer["yoy"], offer["annual"]), (20, 50, None))
        initial = self.request("/api/workspace")
        self.assertEqual((initial["sorftime"], initial["products"], initial["trendTerms"]), ([], [], 0))
        self.assertFalse(self.state.exists())
        imported = self.request("/api/import", body)
        row, = imported["products"]
        self.assertEqual(row["source"], "Sorftime")
        self.assertEqual(row["sfMarket"], market)
        for key, value in row["selection"].items():
            self.assertEqual(offer[key], value)
        self.assertEqual(self.request("/api/preview", body)["updates"], 11)
        self.httpd.workspace = server.Workspace(self.state)
        loaded = self.request("/api/workspace")
        for field in ("products", "sorftime", "sfRules", "trendTerms"):
            self.assertEqual(loaded[field], imported[field])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_price_floor_is_applied_on_reload_without_removing_low_price_history(self, _clock):
        pack = self.sf_pack()
        first = pack["offers"][0]
        first["price"] = 5.99
        pack["offers"].append(dict(first, asin="B000000002", price=6))
        self.request("/api/import", {"kind": "sfPack", "text": json.dumps(pack)})
        self.request("/api/profile", {"profile": dict(server.DEFAULT_PROFILE, maxPrice=5.99)}, 400)
        self.request("/api/profile", {"profile": dict(server.DEFAULT_PROFILE, maxPrice=6)})
        rows = {r["asin"]: r for r in self.request("/api/refresh", {})["products"]}
        low = rows[first["asin"]]
        self.assertEqual((low["price"], low["selection"]["state"]), (5.99, "未达门槛"))
        self.assertFalse(low["selection"]["blueOcean"])
        self.assertTrue(rows["B000000002"]["selection"]["blueOcean"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_pack_preserves_unrounded_share(self, _clock):
        pack = self.sf_pack()
        exact = "15.000000000000000001"
        # 数字字面量直接写入 JSON，避免测试数据本身已被转成 15.0。
        raw = json.dumps(pack).replace('"new_product_quantity_share": 15.01',
                                       '"new_product_quantity_share": ' + exact)
        body = {"kind": "sfPack", "text": raw}
        self.assertTrue(self.request("/api/preview", body)["preview"][-1]["blueOcean"])
        self.request("/api/import", body)
        row, = self.request("/api/refresh", {})["products"]
        self.assertEqual(row["sfMarket"]["newShareExact"], exact)
        self.assertTrue(row["selection"]["blueOcean"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_pack_is_atomic(self, _clock):
        self.request("/api/favorite", {"key": "direction:1", "add": True})
        original = self.state.read_bytes()
        before = self.request("/api/workspace")
        pack = self.sf_pack()
        for change in ({"rows": [{"amz_site": "GB", "keyword": "hook"}]},
                       {"trends": [{"keyword": "hook", "month": "202613", "searchVolume": 100}]},
                       {"trends": [dict(pack["trends"][0], source="MJJL")]},
                       {"offers": [dict(pack["offers"][0], source="MJJL")]},
                       {"offers": [{"asin": "bad"}]}, {"unknown": []}):
            with self.subTest(change=change):
                payload = {"kind": "sfPack", "text": json.dumps({**pack, **change})}
                self.request("/api/preview", payload, 400)
                self.request("/api/import", payload, 400)
                self.assertEqual(self.state.read_bytes(), original)
        with patch.object(server.os, "replace", side_effect=OSError):
            self.request("/api/import", {"kind": "sfPack", "text": json.dumps(pack)}, 503)
        self.assertEqual(self.state.read_bytes(), original)
        self.assertEqual(self.request("/api/workspace"), before)

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_rules_recalculate_blue_ocean_without_changing_product_gates(self, _clock):
        data = self.request("/api/import", {"kind": "sfPack", "text": json.dumps(self.sf_pack())})
        self.assertEqual(data["sfRules"], {"minSearch": 1000, "minShare": 15})
        for changes, passes in (({"minSearch": 1001}, False), ({"minShare": 15.01}, False),
                                ({"minShare": 15.009}, True)):
            rules = {**data["sfRules"], **changes}
            result = self.request("/api/sorftime-rules", {"rules": rules})
            row, = result["products"]
            self.assertEqual(row["selection"]["state"], "优先复核")
            self.assertIs(row["selection"]["blueOcean"], passes)
            self.assertEqual(row["sfMarket"]["state"], "优先复核" if passes else "未达门槛")
            self.assertEqual(result["rules"], data["rules"])
        self.request("/api/sorftime-rules", {"rules": dict(rules, minShare=101)}, 400)
        self.assertEqual(self.request("/api/refresh", {})["sfRules"], rules)
        strict = dict(data["profile"], maxParentReviews=999)
        blocked, = self.request("/api/profile", {"profile": strict})["products"]
        self.assertEqual(blocked["selection"]["state"], "未达门槛")
        self.assertFalse(blocked["selection"]["blueOcean"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_trends_never_filled_from_mjjl(self, _clock):
        pack = self.sf_pack()
        old = dict(pack["offers"][0], asin="B000000002", parent="P000000002")
        self.request("/api/import", {"kind": "offers", "text": json.dumps([old])})
        self.request("/api/import", {"kind": "trends", "text": json.dumps(pack["trends"])})
        missing = pack["trends"].pop()
        data = self.request("/api/import", {"kind": "sfPack", "text": json.dumps(pack)})
        rows = {row["source"]: row for row in data["products"]}
        self.assertEqual(rows["MJJL"]["selection"]["yoy"], 50)
        self.assertFalse(rows["MJJL"]["selection"]["blueOcean"])
        sf = rows["Sorftime"]
        self.assertNotIn("2025-11", sf["searchHistory"])
        self.assertIsNone(sf["selection"]["yoy"])
        self.assertFalse(sf["selection"]["blueOcean"])
        update = {"kind": "sfTrends", "text": json.dumps([dict(missing, searchVolume=600)])}
        self.assertEqual(self.request("/api/preview", update)["updates"], 0)
        rows = {r["source"]: r for r in self.request("/api/import", update)["products"]}
        self.assertEqual(rows["MJJL"]["selection"]["yoy"], 50)
        self.assertEqual(rows["Sorftime"]["selection"]["yoy"], 100)
        self.assertTrue(rows["Sorftime"]["selection"]["blueOcean"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_market_requires_current_results_scope(self, clock):
        pack = self.sf_pack()
        market = pack["rows"][0]
        old = dict(keyword=market["keyword"], monthly_search_volume=3000, query_date="2026-12-20",
                   search_result_top3_pages_new_product_3m_count_share=75)
        pack["rows"] = [old, dict(market, month="2026-10"), dict(market, query_date="2026-11-30"),
                        dict(market, query_date="2026-12-21"), dict(market, query_date=None)]
        initial = self.request("/api/import", {"kind": "sfPack", "text": json.dumps(pack)})
        self.assertEqual(len(initial["sorftime"]), 5)
        self.assertTrue(all(r["state"] == "优先复核" for r in initial["sorftime"]))
        row, = initial["products"]
        self.assertIsNone(row["sfMarket"])
        self.assertFalse(row["selection"]["blueOcean"])
        current = dict(market, month="2026-11", query_date=None)
        row, = self.request("/api/import", {"kind": "sorftime", "text": json.dumps([current])})["products"]
        self.assertEqual(row["sfMarket"]["month"], "2026-11")
        self.assertTrue(row["selection"]["blueOcean"])
        clock.return_value = "2027-01-01T00:01:00+08:00"
        row, = self.request("/api/workspace")["products"]
        self.assertIsNone(row["sfMarket"])
        self.assertFalse(row["selection"]["blueOcean"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_sf_offers_save_profit_scenario(self, _clock):
        offers = self.sf_pack()["offers"]
        self.request("/api/import", {"kind": "sfOffers", "text": json.dumps(offers)})
        asin = offers[0]["asin"]
        values = {"cost": 12.5, "ads": 5}
        self.request("/api/scenario", {"asin": asin, "overrides": values})
        self.httpd.workspace = server.Workspace(self.state)
        loaded = self.request("/api/workspace")
        self.assertEqual(loaded["scenarios"], {asin: values})
        self.assertEqual(loaded["products"][0]["source"], "Sorftime")

    def test_retired_purchase_setting(self):
        old = {**radar.DEFAULTS, "minPurchase": 3, "minRatio": 4}
        self.state.write_text(json.dumps({"rules": old}), "utf-8")
        data = self.request("/api/workspace")
        self.assertEqual(data["rules"], {**radar.DEFAULTS, "minRatio": 4})
        self.assertNotIn("minPurchase", data["meta"]["defaults"])
        preview = self.request("/api/preview", {"text": "关键词,月份,月搜索量,供需比,点击集中度,均价\n"
                                                         "pen holder,2026-11,2000,4,22%,12"})
        self.assertEqual(preview["preview"][0]["state"], "优先复核")
        self.request("/api/rules", {"rules": old})
        self.assertEqual(json.loads(self.state.read_text("utf-8"))["rules"], data["rules"])

    def test_favorites_survive_workspace_restart(self):
        key = "direction:1"
        for _ in range(2):
            result = self.request("/api/favorite", {"key": key, "add": True})
            self.assertEqual(result["favorites"], [key])
        self.httpd.workspace = server.Workspace(self.state)
        self.assertEqual(self.request("/api/workspace")["favorites"], [key])
        self.request("/api/favorite", {"key": key, "add": False})
        self.assertEqual(self.request("/api/workspace")["favorites"], [])

    def test_development_persists_without_changing_existing_data(self):
        first, second = "B000000001", "B000000002"
        legacy = {"favorites": ["products:" + first], "offers": [{"asin": first, "price": 10}],
                  "sfOffers": [{"asin": second, "price": 12, "source": "Sorftime"}],
                  "scenarios": {first: {"cost": 5}}}
        self.state.write_text(json.dumps(legacy), encoding="utf-8")
        initial = self.request("/api/workspace")
        self.assertEqual(initial["development"], {})
        self.assertEqual(json.loads(self.state.read_text("utf-8")), legacy)
        path = "/api/development"
        self.request(path, {"asin": first, "suppliers": [{"name": "旧信息"}], "expectedSuppliers": []}, 400)
        added = self.request(path, {"asin": first.lower(), "suppliers": [], "expectedSuppliers": None})
        self.assertEqual(added, {"development": {first: []}})
        self.request(path, {"asin": second, "suppliers": []})
        rows = [{"name": " 工厂甲 ", "url": " https://example.org/item?id=1 ", "contact": " 张工\n客服甲 "},
                {"contact": " 客服乙 "}, {"url": "http://example.org:8080/产品"}]
        expected = [{"name": "工厂甲", "url": "https://example.org/item?id=1", "contact": "张工\n客服甲"},
                    {"name": "", "url": "", "contact": "客服乙"},
                    {"name": "", "url": "http://example.org:8080/产品", "contact": ""}]
        saved = self.request(path, {"asin": first, "suppliers": rows, "expectedSuppliers": []})
        self.assertEqual(saved, {"development": {first: expected, second: []}})
        self.httpd.workspace = server.Workspace(self.state)
        loaded = self.request("/api/workspace", **{"Accept-Encoding": "gzip"})
        self.assertEqual(loaded["development"], saved["development"])
        for key in ("favorites", "scenarios", "products", "profile", "rules"):
            self.assertEqual(loaded[key], initial[key])
        self.request(path, {"asin": first, "suppliers": expected[1:], "expectedSuppliers": expected})
        self.assertEqual(self.request("/api/refresh", {})["development"], {first: expected[1:], second: []})
        removed = self.request(path, {"asin": first, "suppliers": None, "expectedSuppliers": expected[1:]})
        self.assertEqual(removed, {"development": {second: []}})
        self.assertEqual(self.request("/api/refresh", {})["development"], {second: []})
        persisted = json.loads(self.state.read_text("utf-8"))
        for key, value in legacy.items():
            self.assertEqual(persisted[key], value)

    def test_development_validation_stale_edits_and_failed_save_are_atomic(self):
        asin = "B000000001"
        self.request("/api/import", {"kind": "offers", "text": "站点,ASIN\nUS," + asin})
        url = "https://example.org/"
        supplier = {"name": "厂" * 80, "url": url + "a" * (2048 - len(url)), "contact": "甲" * 300}
        path = "/api/development"
        valid = {"asin": asin, "suppliers": [supplier]}
        self.request(path, valid)
        original = self.state.read_bytes()
        before = self.request("/api/workspace")
        for body in ({"asin": asin}, dict(valid, asin="B000000002"), dict(valid, asin="B1"),
                     dict(valid, asin=1234567890), dict(valid, extra=True), dict(valid, expectedSuppliers={})):
            self.request(path, body, 400)
        for rows in ("", {}, [1], [{}], [{"name": None}], [{"contact": 5}], [{"name": " \t"}],
                     [{"name": "甲", "extra": ""}], [supplier] * 4,
                     *([{**supplier, k: v + "a"}] for k, v in supplier.items())):
            self.request(path, {"asin": asin, "suppliers": rows}, 400)
        for bad_url in ("javascript:alert(1)", "file:///test", "https:", "example.org", "http:///example.org",
                        "http://@example.org", "https://example.org/ab cd", "https://exam\tple.org",
                        "http://example.org:invalid", "https://example.org:65536", "https://[broken",
                        "https://example.org\\bad", "https://example.org/\x00"):
            with self.subTest(url=bad_url):
                self.request(path, {"asin": asin, "suppliers": [{"url": bad_url}]}, 400)
        for stale in (None, [], [{"name": "旧信息"}]):
            result = self.request(path, {"asin": asin, "suppliers": None, "expectedSuppliers": stale}, 400)
            self.assertIn("刷新", result["error"])
        with patch.object(server.os, "replace", side_effect=OSError):
            self.request(path, {"asin": asin, "suppliers": []}, 503)
        self.assertEqual(self.state.read_bytes(), original)
        self.assertEqual(self.request("/api/workspace"), before)

    def test_development_assets(self):
        with patch.object(server, "PUBLIC", self.state.parent):
            for filename, mime in (("development.js", "text/javascript"), ("development.css", "text/css")):
                (server.PUBLIC / filename).write_bytes(b"test")
                self.assertEqual(server.ASSETS["/" + filename], mime)
                self.assertEqual(self.request("/" + filename + "?v=1"), b"test")

    def test_profit_assets(self):
        with patch.object(server, "PUBLIC", self.state.parent):
            for filename, mime in (("profit.js", "text/javascript"), ("profit-ui.js", "text/javascript"),
                                   ("profit.css", "text/css")):
                (server.PUBLIC / filename).write_bytes(b"test")
                self.assertEqual(server.ASSETS["/" + filename], mime)
                self.assertEqual(self.request("/" + filename), b"test")

    def test_scenarios_by_asin_persist_and_reset(self):
        first, second = "B000000001", "B000000002"
        book = {"meta": {}, "directions": [], "products": [
            {"asin": first, "price": 12, "image": None, "status": "待复核"}]}
        legacy = {"favorites": ["direction:1"], "offers": [{"asin": second, "price": 10}]}
        self.state.write_text(json.dumps(legacy), encoding="utf-8")
        with patch.object(server, "load_workbook_data", lambda _: {**book, "products": [dict(book["products"][0])]}):
            initial = self.request("/api/workspace")
            self.assertEqual(initial["scenarios"], {})
            self.assertEqual(json.loads(self.state.read_text("utf-8")), legacy)
            values = {"price": "15.99", "shipping": 0, "cost": "", "freight": " 3.66 ", "other": 0,
                      "commission": 15, "fba": 4.36, "ads": 1, "promo": 2, "offsite": 0,
                      "returns": "5.5", "storage": None, "qty": "2"}
            normalized = dict(values, price=15.99, cost=None, freight=3.66, returns=5.5, qty=2)
            saved = self.request("/api/scenario", {"asin": first.lower(), "overrides": values})
            self.assertEqual(saved, {"scenarios": {first: normalized}})
            self.assertEqual(self.request("/api/workspace")["scenarios"], saved["scenarios"])
            other = {"cost": 0, "ads": 100}
            self.request("/api/scenario", {"asin": second, "overrides": other})
            self.httpd.workspace = server.Workspace(self.state)
            current = self.request("/api/workspace")
            self.assertEqual(current["scenarios"], {first: normalized, second: other})
            for key in ("favorites", "products", "profile", "rules"):
                self.assertEqual(current[key], initial[key])
            changed = self.request("/api/scenario", {"asin": first, "overrides": {"cost": 8}})
            self.assertEqual(changed["scenarios"], {first: {"cost": 8}, second: other})
            self.assertEqual(self.request("/api/profile", {"profile": initial["profile"]})["scenarios"],
                             changed["scenarios"])
            self.request("/api/scenario", {"asin": first, "overrides": {}})
            self.assertEqual(self.request("/api/refresh", {})["scenarios"], {second: other})
            saved_state = json.loads(self.state.read_text("utf-8"))
            for key in legacy:
                self.assertEqual(saved_state[key], legacy[key])

    def test_scenario_validation_and_failed_save(self):
        self.request("/api/import", {"kind": "offers", "text": "站点,ASIN\nUS,B000000001"})
        original = self.state.read_bytes()
        valid = {"asin": "B000000001", "overrides": {"cost": 15}}
        for body in ({"asin": valid["asin"]}, dict(valid, asin="B000000002"),
                     dict(valid, asin="B1"), dict(valid, asin=1234567890), dict(valid, price=50)):
            with self.subTest(body=body):
                self.request("/api/scenario", body, 400)
        for values in (None, [], {"fx": 7}, {"cost": -1}, {"qty": 0}, {"qty": 1.5}, {"price": 0},
                       {"qty": ""}, {"price": None}, {"storage": True}, {"other": {}}, {"fba": "12元"},
                       {"freight": float("nan")}, {"shipping": "1e999"}, {"cost": 10 ** 400},
                       *({key: 100.1} for key in server.SCENARIO_RATES)):
            with self.subTest(values=values):
                self.request("/api/scenario", dict(valid, overrides=values), 400)
        with patch.object(server.os, "replace", side_effect=OSError):
            self.request("/api/scenario", valid, 503)
        self.assertEqual(self.state.read_bytes(), original)
        self.assertEqual(self.request("/api/workspace")["scenarios"], {})

    def test_rejected_requests_do_not_write(self):
        self.request("/api/workspace", status=403, **{"Sec-Fetch-Site": "cross-site"})
        self.request("/api/favorite", {"key": "x"}, 400)
        self.request("/api/workspace", status=403, Host="example.com")
        self.request("/api/favorite", {"key": "x", "add": True}, 403, Origin="https://example.com")
        self.request("/.local/workspace.json", status=404)
        self.request("/api/rules", {"rules": {**radar.DEFAULTS, "maxClick": 101}}, 400)
        self.request("/api/import", {"text": "关键词,站点\nholder,UK"}, 400)
        self.assertFalse(self.state.exists())

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_product_profile_import_and_rollover(self, clock):
        body = {"kind": "offers", "text": (
            "站点,ASIN,父ASIN,核心词,标题,上架日期,变体数,销量月份,父体月销量,售价,包装尺寸,包装重量,父体上架日期,父体评论数,商品星级,核实主引流词,自然排名页,页内自然位,自然曝光日,首次正搜索月\n"
            "US,B000000001,B000000000,brass hooks,黄铜挂钩,2026-03-01,2,2026-11,510,20,20x30x10 cm,500g,2026-07-01,852,4.2,brass hooks,1,5,2026-12-20,2026-09\n"
            "US,B000000002,B000000000,brass hooks,黄铜挂钩,2026-08-31,2,2026-11,510,19,20x30x10 cm,500g,2026-07-01,852,4.2,brass hooks,1,6,2026-12-20,2026-09")}
        preview = self.request("/api/preview", body)
        self.assertEqual([r["state"] for r in preview["preview"]], ["待补数据", "待补数据"])
        self.assertFalse(self.state.exists())
        self.request("/api/import", body)
        data = self.request("/api/import", {"kind": "trends", "text": (
            "核心词,月份,搜索量\nBRASS HOOKS,2026-11,120\nbrass hooks,2026-10,100\nbrass hooks,2026-09,90")})
        self.assertEqual(data["products"][1]["selection"]["state"], "已排除")
        best = data["products"][0]["selection"]
        self.assertEqual((best["state"], best["mom"], best["annual"]), ("优先复核", 20, None))
        narrower = {**data["profile"], "maxVariations": 1}
        blocked = self.request("/api/profile", {"profile": narrower})
        self.assertTrue(all(r["selection"]["state"] == "未达门槛" for r in blocked["products"]))
        custom = {**data["profile"], "minSales": 510}
        self.request("/api/profile", {"profile": custom})
        self.httpd.workspace = server.Workspace(self.state)
        loaded = self.request("/api/workspace")
        self.assertEqual(loaded["profile"], custom)
        self.assertTrue(all(r["selection"]["state"] == "未达门槛" for r in loaded["products"]))
        clock.return_value = "2027-01-01T00:01:00+08:00"
        reloaded = self.request("/api/workspace")
        self.assertEqual(reloaded["salesPeriod"], "2026-12")
        self.assertTrue(all(r["selection"]["state"] == "待补数据" for r in reloaded["products"]))

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_legacy_profile_and_child_sales(self, _clock):
        profile = {**server.DEFAULT_PROFILE, "maxPrice": 15}
        del profile["maxVariations"]
        del profile["maxParentReviews"]
        row = dict(asin="B000000001", parent="B000000000", salesScope="asin", sales=2000,
                   price=10, listed="2026-10-01", salesMonth="2026-11", dimensions=[10, 5, 2], weight=0.1)
        self.state.write_text(json.dumps({"profile": profile, "offers": [row]}), "utf-8")
        data = self.request("/api/workspace")
        self.assertEqual(data["profile"], {**profile, "maxVariations": 5, "maxParentReviews": 1000})
        self.assertEqual(data["products"][0]["salesScope"], "asin")
        self.assertEqual(data["products"][0]["selection"]["state"], "待补数据")
        self.assertNotIn("maxVariations", json.loads(self.state.read_text("utf-8"))["profile"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_retired_weight_setting_and_legacy_form(self, _clock):
        profile = dict(server.DEFAULT_PROFILE, maxPrice=15, maxVariations=2)
        legacy = dict(profile, maxKg=0.1)
        offer = dict(asin="B000000001", parent="B000000002", salesScope="family", sales=501,
                     variations=2, price=14, listed="2026-11-02", salesMonth="2026-11",
                     parentListed="2026-09-01", parentReviewCount=240,
                     dimensions=[30, 20, 10], weight=2.4, note="保留备注", keyword="brass hooks",
                     starRating=4, trafficKeyword="brass hooks", trafficPage=1, trafficRank=4,
                     trafficDate="2026-12-17", firstSearchMonth="2026-09")
        snapshot = {"profile": legacy, "offers": [offer], "favorites": ["direction:1"],
                    "trends": {"brass hooks": {"2026-09": 135, "2026-10": 242, "2026-11": 209}}}
        self.state.write_text(json.dumps(snapshot), "utf-8")
        data = self.request("/api/workspace")
        self.assertEqual(data["profile"], profile)
        self.assertNotIn("maxKg", data["meta"]["profileDefaults"])
        self.assertEqual(data["products"][0]["selection"]["state"], "优先复核")
        self.assertEqual(json.loads(self.state.read_text("utf-8")), snapshot)
        for form in (legacy, {k: v for k, v in legacy.items() if k != "maxVariations"}):
            response = self.request("/api/profile", {"profile": form})
            self.assertEqual(response["profile"], profile)
            self.assertEqual(response["products"][0]["selection"]["state"], "优先复核")
        saved = json.loads(self.state.read_text("utf-8"))
        self.assertEqual(saved["profile"], profile)
        for key in ("offers", "favorites"):
            self.assertEqual(saved[key], snapshot[key])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_parent_boundaries_and_missing_evidence(self, _clock):
        fields = "ASIN,父ASIN,变体数,父体月销量,销量月份,父体上架日期,售价,包装尺寸,父体评分数,核心词,商品星级,核实主引流词,自然排名页,页内自然位,自然曝光日\n"
        self.request("/api/import", {"kind": "trends", "text": json.dumps(self.sf_pack()["trends"])})
        cases = [(5, 501, "优先复核"), (6, 501, "未达门槛"), (1, 500, "未达门槛"),
                 ("", 1000, "待补数据"), (1, "", "待补数据")]
        rows = [f"B00000000{i},P00000000{i},{count},{sales},2026-11,2026-08-01,19,10x5x2cm,1000,brass hooks,4.5,brass hooks,1,1,2026-12-15"
                for i, (count, sales, _) in enumerate(cases)]
        body = {"kind": "offers", "text": fields + "\n".join(rows)}
        preview = self.request("/api/preview", body)
        expected = [state for _, _, state in cases]
        self.assertEqual([r["state"] for r in preview["preview"]], expected)
        self.request("/api/import", body)
        rows = self.request("/api/refresh", {})["products"]
        self.assertEqual([r["selection"]["state"] for r in rows], expected)

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_parent_snapshot_replaces_old_evidence_and_respects_profile(self, _clock):
        example = dict(asin="B000000001", parent="B000000002", parentUnitSales=501, variations=2,
                       availableDate="2026-11-02", reviewCount=3, price=14, salesMonth="2026-11",
                       pkgDimensions="30 x 20 x 10 cm", batch="initial", keyword="brass hooks",
                       starRating=4.5, trafficKeyword="brass hooks", trafficPage=1, trafficRank=2,
                       trafficDate="2026-12-14")
        self.request("/api/import", {"kind": "trends", "text": json.dumps(self.sf_pack()["trends"])})
        payload = {"kind": "offers", "text": json.dumps(example)}
        saved = self.request("/api/import", payload)
        original = self.state.read_bytes()
        row, = saved["products"]
        self.assertEqual(row["selection"]["state"], "待补数据")
        self.assertIsNone(row["selection"]["ageMonths"])
        confirmed = dict(example, parentListed="2026-02-01", parentReviewCount=1000, batch="verified")
        update = {"kind": "offers", "text": json.dumps(confirmed)}
        preview = self.request("/api/preview", update)
        self.assertEqual(preview["updates"], 1)
        self.assertEqual(preview["preview"][0]["state"], "符合条件")
        self.assertEqual(self.state.read_bytes(), original)
        self.request("/api/import", update)
        row, = self.request("/api/refresh", {})["products"]
        self.assertEqual((row["batch"], row["listed"], row["parentListed"], row["parentReviewCount"]),
                         ("verified", "2026-11-02", "2026-02-01", 1000))
        self.assertFalse(row["selection"]["recent"])
        strict = dict(saved["profile"], maxParentReviews=999)
        self.request("/api/profile", {"profile": strict})
        legacy = {k: v for k, v in strict.items() if k != "maxParentReviews"}
        current = self.request("/api/profile", {"profile": legacy})
        self.assertEqual(current["profile"], strict)
        self.assertEqual(current["products"][0]["selection"]["state"], "未达门槛")
        # 后续快照缺证据时，不沿用此前的父体上架日或评论数。
        later, = self.request("/api/import", payload)["products"]
        self.assertEqual(later["selection"]["state"], "待补数据")
        self.assertIsNone(later["parentListed"])
        self.assertIsNone(later["parentReviewCount"])

    @patch.object(server, "now", return_value="2026-12-20T08:30:00+08:00")
    def test_product_batch_preserves_evidence_after_refresh(self, _clock):
        body = {"kind": "offers", "text": json.dumps({"batch": "beauty-us-20261220", "items": [
            {"asin": "B000000001", "parent": "B000000002", "variations": 2, "parentUnitSales": 640,
             "salesMonth": "202611", "note": "示例", "evidence": "核实月份和包装"}]})}
        self.request("/api/preview", body)
        self.assertFalse(self.state.exists())
        self.request("/api/import", body)
        row, = self.request("/api/refresh", {})["products"]
        self.assertEqual((row["batch"], row["importedAt"]), ("beauty-us-20261220", server.now()))
        self.assertEqual((row["note"], row["evidence"]), ("示例", "核实月份和包装"))

    def test_invalid_product_parameters(self):
        self.request("/api/profile", {"profile": {"months": 12}}, 400)
        self.request("/api/import", {"kind": "offers", "text": "站点,ASIN\nUK,B000000002"}, 400)
        self.assertFalse(self.state.exists())
