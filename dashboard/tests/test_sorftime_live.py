"""Sorftime 在线查询的离线测试，不发送请求。"""

import unittest
from datetime import date
from unittest.mock import call, patch

from dashboard.selection import DEFAULT_PROFILE
from dashboard.sorftime_live import query


DAY = date(2026, 12, 20)
KEYWORD = "hinge repair"
PARENT = dict(asin="B000000001", parent_asin="B000000001", price=15.99,
              listing_date="2026-09-10", review_count=987, variation_count=3, star_rating=4.2)
CHILD = dict(PARENT, asin="B000000002", price=12.99, listing_date="2026-11-21", review_count=3)
SALES = dict(asin=PARENT["asin"], type=1, data=["202611", 627, "202612", 850])
SERIES = dict(keyword=KEYWORD, search_volume_trend=["202610", 1250, "202611", 1890, "202612", 2000])


class LiveTest(unittest.TestCase):
    def setUp(self):
        self.factory = self.enterContext(patch("dashboard.sorftime_live.Client"))
        self.client = self.factory.return_value

    def invoke(self, mode, *payloads, **params):
        self.client.call.side_effect = [{"data": value} for value in payloads]
        return query(dict(mode=mode, **params), DAY, DEFAULT_PROFILE)

    def test_invalid_input_skips_connection(self):
        for value in [None, [], {}, {"mode": "tools/call"}, {"mode": "search", "keyword": ["word"]},
                      {"mode": "keyword", "keyword": "one\ntwo"}, {"mode": "keyword", "keyword": " "},
                      {"mode": "verify", "keyword": KEYWORD, "asin": "123"}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                query(value, DAY, DEFAULT_PROFILE)
        self.factory.assert_not_called()

    def test_connection(self):
        self.client.tool_names.return_value = ["get_time", "common_usage_query"]
        stamp = "2026-12-20 12:00:00"
        data = self.invoke("test", {"current_time": stamp}, {"credit_left": 0})
        self.assertEqual(data, {"credits": 0, "tools": 2, "time": stamp})
        self.assertEqual(self.client.call.call_args_list, [call("get_time"), call("common_usage_query")])

    def test_keyword_stats_and_query_stamp(self):
        detail = dict(keyword="Hinge  Repair", monthly_search_volume=3250,
                      search_result_product_stats={"new_product_quantity_share": 16.2,
                                                   "new_product_sales_volume_share": 11.5})
        row, = self.invoke("keyword", detail, keyword=KEYWORD)["rows"]
        self.assertEqual((row["date"], row["month"], row["searches"]), ("2026-12-20", None, 3250))
        self.assertEqual((row["newShare"], row["newSalesShare"]), (16.2, 11.5))
        self.client.call.assert_called_once_with("keyword_detail", keyword=KEYWORD)
        with self.assertRaises(ValueError):
            self.invoke("keyword", detail, keyword="other")

    def test_search_sends_no_child_age_review_or_sales_filter(self):
        products = [dict(CHILD, asin=f"B{i:09d}", title="Kit", other="private") for i in range(25)]
        data = self.invoke("search", [{}, products[0], *products], keyword=KEYWORD)
        self.client.call.assert_called_once_with("product_search", keyword=KEYWORD, page=1,
                                                 price_range_min=6, price_range_max=20, variation_count_range_max=5, star_range_min=3.5)
        self.assertEqual(len(data["hits"]), 20)
        self.assertEqual(data["hits"][0], dict(asin="B000000000", title="Kit", price=12.99, parent=PARENT["asin"]))

    def test_search_rechecks_returned_us_prices(self):
        products = [dict(CHILD, asin=f"B{i:09d}", price=price)
                    for i, price in enumerate((None, 0, 5.99, "$6.00", 20, 20.01))]
        hits = self.invoke("search", products, keyword=KEYWORD)["hits"]
        self.assertEqual([row["price"] for row in hits], [6, 20])

    def test_verify_separate_parent_and_child(self):
        terms = [dict(keyword=KEYWORD, latest_organic_position="第1页，第4/16位",
                      latest_organic_exposure_time="2026-12-19 11:49")]
        data = self.invoke("verify", CHILD, PARENT, SALES, SERIES, terms, asin=CHILD["asin"], keyword=KEYWORD)
        self.assertEqual(self.client.call.call_args_list, [
            call("product_detail", asin=CHILD["asin"]), call("product_detail", asin=PARENT["asin"]),
            call("product_trend", asin=PARENT["asin"], type="SalesVolume", period="Monthly"),
            call("keyword_trend", keyword=KEYWORD, type=2),
            call("product_traffic_terms", asin=CHILD["asin"], page=1)])
        item, = data["offers"]
        self.assertEqual((item["starRating"], item["trafficKeyword"], item["trafficRank"],
                          item["trafficDate"], item["firstSearchMonth"]),
                         (4.2, KEYWORD, 4, "2026-12-19", "2026-10"))
        self.assertEqual(item["batch"], "sorftime-us-20261220")
        self.assertEqual((item["parentListed"], item["parentReviewCount"], item["price"], item["parentSales"]),
                         ("2026-09-10", 987, 12.99, 627))
        self.assertEqual([r["searchVolume"] for r in data["trends"]], [1250, 1890])

    def test_self_parent_and_mismatched_trend(self):
        data = self.invoke("verify", PARENT, SALES, dict(SERIES, keyword="another"), [],
                           keyword=KEYWORD, asin=PARENT["asin"].lower())
        self.assertEqual(self.client.call.call_count, 4)
        self.assertEqual(data["offers"][0]["parentSales"], 627)
        self.assertEqual(data["trends"], [])

    def test_reject_redirected_child_and_skip_unverified_parent(self):
        with self.assertRaises(ValueError):
            self.invoke("verify", CHILD, keyword=KEYWORD, asin=PARENT["asin"])
        self.assertEqual(self.client.call.call_count, 1)
        for payloads in ((CHILD, CHILD), (CHILD, dict(PARENT, parent_asin="B000000003")),
                         (dict(CHILD, parent_asin=None),)):
            self.client.call.reset_mock()
            data = self.invoke("verify", *payloads, SERIES, [], keyword=KEYWORD, asin=CHILD["asin"])
            item, = data["offers"]
            self.assertIsNone(item["parentListed"])
            self.assertIsNone(item["parentReviewCount"])
            self.assertIsNone(item["parentSales"])
            self.assertNotIn("product_trend", [c.args[0] for c in self.client.call.call_args_list])
