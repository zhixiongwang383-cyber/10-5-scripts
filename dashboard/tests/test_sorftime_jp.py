"""日本站只读查询。从路由参数验证到 MCP 参数和预览记录，禁用实际网络。"""

import json
import unittest
from datetime import date
from unittest.mock import patch

from dashboard.offers import parse_offers, parse_trends
from dashboard.sorftime import parse_batch
from dashboard.sorftime_client import Client
from dashboard.sorftime_live import query


DAY = date(2027, 2, 1)
PROFILE = {"maxPrice": 3500, "maxVariations": 6}
WORD = "戸棚 収納"
PARENT = dict(amz_site="JP", asin="B000000001", parent_asin="B000000001", title="収納",
              listing_date="2026-09-01", review_count=35, variation_count=2, price=2000)
CHILD = dict(PARENT, asin="B000000002", listing_date="2026-12-01", review_count=4,
             category=["ホーム＆キッチン", "kitchen"],
             price="￥1,680", fba_fee="318円", package_size_cm=["21,14,2.8"], weight_g=230)
SALES = dict(amz_site="JP", asin=PARENT["asin"], type=1, period="Monthly",
             data=["202610", 75, "202611", 98, "202612", 0, "202701", 104, "202702", 999])
TREND = dict(keyword_support_site="JP", keyword=WORD,
             search_volume_trend=["202611", 384, "202701", 419, "202702", 520])


class JapanLiveTest(unittest.TestCase):
    def setUp(self):
        self.config = self.enterContext(patch("dashboard.sorftime_client._configured_url", return_value=""))
        self.rpc = self.enterContext(patch.object(Client, "_rpc", side_effect=self.reply))
        self.documents = []
        self.requests = []

    def reply(self, method, params, **kwargs):
        if method == "initialize":
            return {"protocolVersion": "2025-03-26"}
        if method == "notifications/initialized":
            return
        self.assertEqual(method, "tools/call")
        self.requests.append((params["name"], params["arguments"]))
        return {"content": [{"text": json.dumps(self.documents.pop(0))}]}

    def live(self, mode, *payloads):
        self.documents.extend({"data": item} for item in payloads)
        return query(dict(mode=mode, keyword="戸棚　収納", asin=CHILD["asin"]), DAY, PROFILE, market="JP")

    def test_site_is_bound_to_request(self):
        for market, fields in [("CA", {}), ("JP", {"amz_site": "US"}), ("US", {"market": "JP"})]:
            with self.subTest(market=market, fields=fields), self.assertRaises(ValueError):
                query(dict(mode="keyword", keyword=WORD, **fields), DAY, PROFILE, market=market)
        self.config.assert_not_called()
        japan, us = Client("JP"), Client()
        with self.assertRaises(ValueError):
            japan.call("product_detail", amz_site="US")
        self.documents.extend([{"data": []}] * 2)
        japan.call("product_search")
        us.call("product_search")
        self.assertEqual(self.requests, [("product_search", {"amz_site": "JP"}),
                                         ("product_search", {"amz_site": "US"})])

    def test_keyword_same_response_and_rolling_window(self):
        stats = dict(new_product_quantity_share=12.3, new_product_sales_volume_share=8,
                     top3_listing_sales_volume_share=42, avg_price="1,840円")
        row, = self.live("keyword", dict(keyword_support_site="JP", keyword=WORD, monthly_search_volume=456,
                                         search_result_product_stats=stats, unrelated="internal"))["rows"]
        self.assertEqual(self.requests, [("keyword_detail", dict(keyword=WORD, keyword_support_site="JP"))])
        self.assertEqual(row["search_result_product_stats"], dict(stats, avg_price=1840))
        self.assertEqual((row["date"], row["market"], row["currency"], row["monthly_search_volume"]),
                         ("2027-02-01", "JP", "JPY", 456))
        self.assertNotIn("month", row)
        self.assertNotIn("unrelated", row)
        empty, = self.live("keyword", dict(keyword=WORD, search_volume=1000))["rows"]
        self.assertIsNone(empty["monthly_search_volume"])

    def test_search_in_yen(self):
        hit, = self.live("search", [CHILD, CHILD])["hits"]
        self.assertEqual(self.requests, [("product_search", dict(amz_site="JP", keyword=WORD, page=1,
                                                                 online_date_range_min="2026-08-01",
                                                                 online_date_range_max="2027-01-31"))])
        self.assertEqual((hit["market"], hit["currency"], hit["price"]), ("JP", "JPY", 1680))

    def test_main_image_and_details_are_from_the_selected_child(self):
        url = "https://images-fe.ssl-images-amazon.com/images/I/61uIogtCt3L._AC_UL600_SR600,400_.jpg"
        original = "https://m.media-amazon.com/images/I/61uIogtCt3L.jpg"
        child = dict(CHILD, main_image=url, platform_fee="￥201.6", star_rating=4.4, brand="収納用品")
        hit, = self.live("search", [child])["hits"]
        self.assertEqual(hit["image"], original)
        parent = dict(PARENT, main_image="https://m.media-amazon.com/images/I/Other.jpg", brand="他")
        document = self.live("verify", child, parent, SALES)
        item, = parse_offers(json.dumps(document["offers"]), "Sorftime", market="JP")
        self.assertEqual((item["image"], item["brand"], item["commissionRef"], item["starRating"]),
                         (original, "収納用品", 201.6, 4.4))
        hit, = self.live("search", [dict(CHILD, main_image="https://example.com/image.jpg")])["hits"]
        self.assertNotIn("image", hit)

    def test_trend_without_product(self):
        self.assertEqual(len(self.live("trend", TREND)["trends"]), 2)
        self.assertEqual(self.requests, [("keyword_trend", dict(keyword_support_site="JP", keyword=WORD, type=2))])
        with self.assertRaises(ValueError):
            self.live("trend", dict(TREND, keyword="別の語"))
        with self.assertRaises(ValueError):
            self.live("trend", dict(TREND, search_volume_trend=[]))

    def test_verify_parent_months_does_not_charge_for_optional_keyword_trends(self):
        result = self.live("verify", CHILD, PARENT, SALES)
        self.assertEqual(self.requests, [
            ("product_detail", dict(amz_site="JP", asin=CHILD["asin"])),
            ("product_detail", dict(amz_site="JP", asin=PARENT["asin"])),
            ("product_trend", dict(amz_site="JP", asin=PARENT["asin"], type="SalesVolume", period="Monthly")),
        ])
        item, = result["offers"]
        self.assertEqual((item["market"], item["currency"], item["batch"]), ("JP", "JPY", "sorftime-jp-20270201"))
        self.assertEqual((item["price"], item["fba"], item["pkgDimensionsCm"], item["pkgWeightG"]),
                         (1680, 318, "21 x 14 x 2.8", 230))
        self.assertEqual((item["parentListed"], item["parentReviewCount"], item["parentSales"]),
                         ("2026-09-01", 35, 104))
        self.assertEqual(item["parentSalesHistory"], {"2026-11": 98, "2026-12": 0, "2027-01": 104})
        self.assertIn("Sorftime JP", item["evidence"])
        self.assertEqual(result["trends"], [])
        self.assertEqual(self.live("trend", TREND)["trends"], [dict(market="JP", keyword=WORD, month="2026-11", searchVolume=384),
                                            dict(market="JP", keyword=WORD, month="2027-01", searchVolume=419)])

    def test_no_substitution(self):
        redirected = self.live("verify", CHILD, CHILD)
        self.assertFalse(redirected["trends"])
        self.assertEqual(redirected["offers"][0]["parentSalesHistory"], {})
        self.assertNotIn("product_trend", [name for name, args in self.requests])
        for trend in [dict(SALES, asin=CHILD["asin"]), dict(SALES, type="AsinSalesVolume"),
                      dict(SALES, period="Daily"), None]:
            row, = self.live("verify", CHILD, PARENT, trend)["offers"]
            self.assertIsNone(row["parentSales"])
            self.assertEqual(row["parentSalesHistory"], {})
        partial, = self.live("verify", CHILD, PARENT, dict(SALES, data=["202611", 100, "202701", -1]), TREND)["offers"]
        self.assertEqual(partial["parentSalesHistory"], {"2026-11": 100})
        self.assertIsNone(partial["salesMonth"])

    def test_round_trip_through_workbench_import(self):
        stats = dict(new_product_quantity_share=9.1, top3_listing_sales_volume_share=26)
        detail = dict(keyword=WORD, monthly_search_volume=512, search_result_product_stats=stats)
        rows = json.dumps(self.live("keyword", detail)["rows"])
        result = self.live("verify", CHILD, PARENT, SALES)
        offers, trends = json.dumps(result["offers"]), json.dumps(result["trends"])
        keyword, = parse_batch(rows, market="JP")
        product, = parse_offers(offers, source="Sorftime", market="JP")
        self.assertEqual(result["trends"], [])
        explicit = self.live("trend", TREND)
        trends = json.dumps(explicit["trends"])
        series = parse_trends(trends, source="Sorftime", market="JP")
        self.assertEqual((keyword["newShare"], keyword["searches"], keyword["top3SalesShare"]), (9.1, 512, 26))
        self.assertEqual((product["price"], product["fba"], product["dimensions"]), (1680, 318, [21, 14, 2.8]))
        self.assertEqual(product["productCategory"], "家居厨卫")
        self.assertEqual(product["url"], "https://www.amazon.co.jp/dp/" + CHILD["asin"])
        self.assertEqual(product["parentSalesHistory"], result["offers"][0]["parentSalesHistory"])
        self.assertEqual(series, {WORD: {"2026-11": 384, "2027-01": 419}})
        with self.assertRaises(ValueError):
            parse_batch(rows)
        with self.assertRaises(ValueError):
            parse_offers(offers, source="Sorftime")
        with self.assertRaises(ValueError):
            parse_trends(trends, source="Sorftime")

    def test_reject_cross_site_and_currency_mismatch(self):
        for mode, payloads in [
            ("keyword", [dict(keyword=WORD, keyword_support_site="US")]),
            ("keyword", [dict(keyword=WORD, search_result_product_stats={"currency": "USD"})]),
            ("keyword", [dict(keyword="別の語")]),
            ("search", [[dict(CHILD, price="$18.90")]]),
            ("verify", [dict(CHILD, currency_code="USD")]),
            ("verify", [CHILD, dict(PARENT, amz_site="US")]),
            ("verify", [CHILD, PARENT, dict(SALES, amz_site="US")]),
            ("trend", [dict(TREND, keyword_support_site="US")]),
            ("verify", [CHILD, PARENT, dict(SALES, amz_site="US")]),
        ]:
            with self.subTest(mode=mode, payloads=payloads), self.assertRaises(ValueError):
                self.live(mode, *payloads)
