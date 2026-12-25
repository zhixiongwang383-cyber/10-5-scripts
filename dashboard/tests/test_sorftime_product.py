"""构造 Sorftime US 接口样本，检查从转换到商品判定的完整路径。"""

import json
import unittest
from datetime import date

from dashboard.offers import parse_offers, parse_trends
from dashboard.selection import screen
from dashboard.sorftime_product import make_offer, trend_rows


DAY = date(2026, 12, 20)
PARENT = dict(asin="B000000001", parent_asin="B000000001", title="Repair Set",
              listing_date="2026-10-02", online_date="2026-10-02", review_count=1000,
              variation_count=5, star_rating=4.1, price=16.89, fba_fee=4.22, monthly_sales_volume=3693,
              package_size_cm=["18.21,13.31,1.91"], weight_g=440)
CHILD = dict(PARENT, asin="B000000002", listing_date="2026-11-01", review_count=9,
             variation_count=1, price=11, package_size_cm=[18, 11, 3], weight_g=-1)
TREND = dict(asin=PARENT["asin"], type=1, data=["202610", 136, "202611", 501, "202612", 3690])


def offer(detail=CHILD, parent=PARENT, trend=TREND, verified=DAY):
    row = make_offer(detail, parent, trend, keyword="repair set", verified=verified, batch="sf-us-1")
    row.update(trafficKeyword="repair set", trafficPage=1, trafficRank=3, trafficDate="2026-12-15",
               firstSearchMonth="2026-09")
    parsed, = parse_offers(json.dumps([row]), source="Sorftime")
    return screen([parsed], {}, verified, sorftime_trends={
        "repair set": {"2026-09": 900, "2026-10": 1200, "2026-11": 1100}})[0]


class SorftimeOfferTests(unittest.TestCase):
    def test_parent_and_child(self):
        row = offer()
        self.assertEqual((row["source"], row["date"], row["batch"]), ("Sorftime", DAY.isoformat(), "sf-us-1"))
        self.assertEqual((row["parentListed"], row["parentReviewCount"], row["variations"]), ("2026-10-02", 1000, 5))
        self.assertEqual((row["listed"], row["dimensions"], row["price"]), ("2026-11-01", [18, 11, 3], 11))
        self.assertIsNone(row["weight"])
        self.assertEqual((row["salesMonth"], row["salesScope"], row["sales"]), ("2026-11", "family", 501))
        self.assertIn("product_trend", row["evidence"])
        self.assertEqual(row["selection"]["state"], "优先复核")
        self.assertEqual(offer(parent=dict(PARENT, review_count=1001))["selection"]["state"], "未达门槛")
        self.assertEqual(offer(parent=dict(PARENT, variation_count=6))["selection"]["state"], "未达门槛")

    def test_explicit_self_parent(self):
        row = offer(detail=PARENT, parent=None)
        self.assertEqual(row["dimensions"], [18.21, 13.31, 1.91])
        self.assertEqual((row["weight"], row["fba"]), (0.44, 4.22))
        self.assertEqual(row["selection"]["state"], "优先复核")
        row = offer(parent=dict(PARENT, review_count=0, variation_count=0))
        self.assertEqual((row["parentReviewCount"], row["variations"]), (0, 0))

    def test_unverified_parent_and_redirected_asin(self):
        for details, parent in ((CHILD, None), (CHILD, CHILD), (CHILD, dict(PARENT, parent_asin="B000000003")),
                                (dict(PARENT, parent_asin=None), PARENT)):
            row = offer(detail=details, parent=parent)
            for field in ("parentListed", "parentReviewCount", "variations"):
                self.assertIsNone(row[field])
            self.assertEqual(row["selection"]["state"], "待补数据")

    def test_no_substitution(self):
        row = offer(detail=dict(CHILD, fba_fee=-1, package_size_cm=["2,2,2", "1,1,1"]),
                    parent=dict(PARENT, review_count=-1, variation_count=-1, listing_date=None))
        self.assertEqual(row["dimensions"], [None, None, None])
        for field in ("parentListed", "parentReviewCount", "variations", "fba"):
            self.assertIsNone(row[field])
        for trend in (None, dict(TREND, asin=CHILD["asin"]), dict(TREND, type=2),
                      dict(TREND, period="Daily"), dict(TREND, data=["20261103", 999]),
                      dict(TREND, data=["202611", -1]), dict(TREND, data=["202610", 1050])):
            row = offer(trend=trend)
            self.assertIsNone(row["sales"])
            self.assertEqual(row["selection"]["state"], "待补数据")

    def test_old_or_contradictory_parent(self):
        row = offer(parent=dict(PARENT, online_date="2024-01-20"))
        self.assertEqual(row["parentListed"], "2024-01-20")
        self.assertEqual(row["selection"]["state"], "未达门槛")
        row = offer(trend=dict(TREND, data=[202401, 999, 202611, 501]))
        self.assertEqual(row["selection"]["state"], "待补数据")
        self.assertIn("之前已有销量", row["riskNote"])

    def test_previous_month_across_years(self):
        row = offer(verified=date(2027, 1, 1))
        self.assertEqual((row["salesMonth"], row["sales"]), ("2026-12", 3690))
        self.assertEqual(offer(trend=dict(TREND, data=[202611, 500]))["selection"]["state"], "未达门槛")
        with self.assertRaises(ValueError):
            offer(trend=dict(TREND, data=[202611, 500, 202611, 501]))

    def test_source_validation(self):
        with self.assertRaises(ValueError):
            offer(detail=dict(CHILD, amz_site="GB"))
        with self.assertRaises(ValueError):
            parse_offers(json.dumps([CHILD]), source="unknown")
        with self.assertRaises(ValueError):
            parse_offers(json.dumps([dict(CHILD, amz_site="JP")]), source="Sorftime")
        self.assertEqual(parse_offers(json.dumps([CHILD]))[0]["source"], "MJJL")


class SorftimeKeywordTests(unittest.TestCase):
    def test_window_and_invalid_counts(self):
        data = dict(keyword="Repair Set", search_volume_trend=[
            "202411", 10, "202412", "0", 202610, "222", 202609, -1,
            "202611", "333", "202612", 444, "20261101", 987], rank_trend=["202609", "123"])
        rows = trend_rows(data, DAY.isoformat())
        self.assertEqual(parse_trends(json.dumps(rows)), {"repair set": {"2024-12": 0, "2026-10": 222, "2026-11": 333}})
        self.assertEqual(trend_rows(None, DAY), [])
        self.assertEqual(trend_rows(dict(keyword="tooth", search_volume_trend=["20261101", 99]), DAY), [])
        with self.assertRaises(ValueError):
            trend_rows(dict(data, keyword_support_site="CA"), DAY)
        with self.assertRaises(ValueError):
            trend_rows(data, "bad date")


if __name__ == "__main__":
    unittest.main()
