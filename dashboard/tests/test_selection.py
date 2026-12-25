import unittest
from datetime import date

from dashboard.selection import DEFAULT_PROFILE, screen, trend_metrics, validate_profile


TODAY = date(2026, 12, 20)
PRODUCT = dict(asin="B012345678", name="钢笔架", keyword="Pen Holder", starRating=3.5, trafficKeyword="pen holder",
               trafficPage=1, trafficRank=3, trafficDate="2026-12-18", price=20, sales=501,
               parent="B000000001", salesScope="family", variations=5, salesMonth="2026-11", listed="2026-09-01",
               parentListed="2026-06-20", parentReviewCount=1000,
               dimensions=[10, 30, 20], weight=0.5, status="待复核")


HISTORY = {**{f"2026-{m:02}": 10 * m for m in range(6, 12)},
           **{f"2025-{m:02}": 55 for m in range(9, 12)}}
TRENDS = {"pen holder": HISTORY, "watch band spring bars": HISTORY}


def select(**changes):
    return screen([{**PRODUCT, "trafficKeyword": changes.get("keyword", PRODUCT["keyword"]), **changes}], TRENDS, TODAY)[0]["selection"]


class SelectionTests(unittest.TestCase):
    def test_calendar_boundaries(self):
        self.assertTrue(select()["recent"])
        self.assertFalse(select(parentListed="2026-06-19")["recent"])
        self.assertEqual(select(parentListed="2025-12-20")["ageMonths"], 12)
        self.assertEqual(select(parentListed="2025-12-20")["state"], "符合条件")
        self.assertEqual(select(parentListed="2025-12-19")["state"], "未达门槛")
        leap_day = dict(PRODUCT, parentListed="2024-02-29", salesMonth="2024-07")
        result = screen([leap_day], {}, date(2024, 8, 31))[0]["selection"]
        self.assertTrue(result["recent"])
        self.assertEqual(result["ageMonths"], 6)

    def test_only_explicit_parent_evidence_qualifies(self):
        for listed in (None, "2000-01-01", "2026-11-30", "bad"):
            self.assertEqual(select(listed=listed, reviewCount=5000), select())
        for parent_date in (None, "2026-02-30", "20261201", "2026-12-21"):
            result = select(parentListed=parent_date)
            self.assertIsNone(result["ageMonths"])
            self.assertIsNone(result["recent"])
            self.assertEqual(result["state"], "待补数据")
            self.assertIn("父体上架", result["reason"])
        for value in (None, True, -1, 2.5, "100", float("nan")):
            result = select(parentReviewCount=value, reviewCount=50)
            self.assertEqual(result["state"], "待补数据")
            self.assertIn("父体评论数", result["reason"])
        self.assertEqual(DEFAULT_PROFILE["maxParentReviews"], 1000)
        for value in (0, 1000):
            self.assertEqual(select(parentReviewCount=value)["state"], "优先复核")
        self.assertEqual(select(parentReviewCount=1001)["state"], "未达门槛")
        strict, = screen([PRODUCT], TRENDS, TODAY, {"maxParentReviews": 999})
        self.assertEqual(strict["selection"]["state"], "未达门槛")
        sibling = dict(PRODUCT, asin="B012345679", parentListed=None, parentReviewCount=None)
        good, bad = screen([PRODUCT, sibling], TRENDS, TODAY)
        self.assertEqual(good["selection"]["state"], "优先复核")
        self.assertEqual(bad["selection"]["state"], "待补数据")
        self.assertIn("父体评论数", bad["selection"]["reason"])
        self.assertIn("父体上架", bad["selection"]["reason"])

    def test_sales_price_and_package_thresholds(self):
        self.assertEqual(select()["state"], "优先复核")
        self.assertEqual(select(price=6)["state"], "优先复核")
        for changes in (dict(sales=500), dict(price=20.01), dict(price=5.99), dict(price=0),
                        dict(dimensions=[30.1, 10, 20]), dict(dimensions=[20.1, 10, 30]),
                        dict(dimensions=[11, 12, 13])):
            with self.subTest(**changes):
                self.assertEqual(select(**changes)["state"], "未达门槛")
        for changes in (dict(salesScope="asin"), dict(salesScope=None), dict(salesMonth="2026-10"),
                        dict(salesMonth="2026-12"), dict(sales=None), dict(dimensions=[10, 15, None]),
                        dict(price=None), dict(parentListed="2026-12-21"), dict(riskNote="上架日期存在冲突")):
            with self.subTest(**changes):
                self.assertEqual(select(**changes)["state"], "待补数据")

    def test_price_floor_is_us_only(self):
        row = dict(PRODUCT, price=5)
        self.assertIn("6 至 20 美元", select(price=5)["reason"])
        jp, = screen([row], TRENDS, TODAY, market="JP")
        self.assertEqual(jp["selection"]["state"], "符合条件")

    def test_weight_does_not_affect_selection(self):
        self.assertNotIn("maxKg", DEFAULT_PROFILE)
        expected = select()
        product = {key: value for key, value in PRODUCT.items() if key != "weight"}
        legacy = dict(DEFAULT_PROFILE, maxKg=0.1)
        self.assertEqual(validate_profile(legacy), DEFAULT_PROFILE)
        self.assertEqual(legacy["maxKg"], 0.1)
        for values in ({}, {"weight": None}, {"weight": 0}, {"weight": float("nan")}, {"weight": 5}):
            with self.subTest(**values):
                row, = screen([{**product, **values}], TRENDS, TODAY, legacy)
                self.assertEqual(row["selection"], expected)
                self.assertIs(row.get("weight"), values.get("weight"))

    def test_parent_volume_and_variation_boundaries(self):
        self.assertEqual(DEFAULT_PROFILE["maxVariations"], 5)
        for n in (0, 1, 5):
            self.assertEqual(select(variations=n, sales=501)["state"], "优先复核")
        for fields in (dict(parent=None), dict(parent="B0123"), dict(parent="B-12345678"),
                       dict(parent=1234567890), dict(salesScope="asin", sales=9000),
                       dict(variations=None), dict(variations=-1), dict(variations=1.5),
                       dict(variations=False), dict(sales=500.1)):
            with self.subTest(**fields):
                self.assertEqual(select(**fields)["state"], "待补数据")
        self.assertEqual(select(sales=500)["state"], "未达门槛")
        self.assertEqual(select(variations=6)["state"], "未达门槛")
        capped = screen([PRODUCT, dict(PRODUCT, parent="B000000002", variations=0)],
                        TRENDS, TODAY, {"maxVariations": 0})
        self.assertEqual([r["selection"]["state"] for r in capped], ["未达门槛", "优先复核"])

    def test_conflicting_parent_reports_do_not_pass(self):
        sibling = dict(PRODUCT, asin="B012345679", parent=PRODUCT["parent"].lower())
        for fields, expected in ((dict(sales=600), "待补数据"),
                                 (dict(parentListed="2026-06-21"), "待补数据"),
                                 (dict(parentListed="2025-01-01"), "未达门槛"),
                                 (dict(parentReviewCount=900), "待补数据"),
                                 (dict(parentReviewCount=1001), "未达门槛"),
                                 (dict(parentListed="2026-07-01", salesMonth="2026-10"), "待补数据"),
                                 (dict(variations=4), "待补数据"),
                                 (dict(variations=6), "未达门槛")):
            with self.subTest(**fields):
                a, b = screen([PRODUCT, dict(sibling, **fields)], TRENDS, TODAY)
                self.assertIn("冲突", a["selection"]["reason"])
                self.assertEqual(a["selection"]["state"], "待补数据")
                self.assertEqual(b["selection"]["state"], expected)

    def test_incomplete_variation_count_cannot_qualify_a_large_family(self):
        children = [dict(PRODUCT, asin=f"B12345678{i}", variations=5) for i in range(6)]
        results = screen(children, TRENDS, TODAY)
        self.assertTrue(all(r["selection"]["state"] == "待补数据" for r in results))
        self.assertTrue(all("变体数有冲突" in r["selection"]["reason"] for r in results))

    def test_parent_reports_are_never_summed_or_borrowed(self):
        sibling = dict(PRODUCT, asin="B012345679")
        reports = [PRODUCT, sibling, dict(sibling, sales=10000, salesScope="asin"),
                   dict(sibling, sales=499, variations=4, salesMonth="2026-10"),
                   dict(sibling, variations=None), dict(sibling, sales=None)]
        results = screen(reports, TRENDS, TODAY)
        self.assertEqual([r["selection"]["state"] for r in results],
                         ["优先复核", "优先复核"] + ["待补数据"] * 4)
        below = screen([dict(r, sales=300) for r in reports[:2]], TRENDS, TODAY)
        self.assertTrue(all(r["selection"]["state"] == "未达门槛" for r in below))

    def test_no_age_or_sales_inferred_from_legacy_rows(self):
        result = select(parentListed=None, age=1.5, date="2026-11-30", salesMonth=None, salesScope=None)
        self.assertEqual(result["state"], "待补数据")
        self.assertIsNone(result["ageMonths"])
        self.assertIsNone(result["recent"])
        self.assertIn("历史", result["reason"])

    def test_prior_exclusions_and_required_review(self):
        for changes in (dict(historyStatus="不通过"), dict(status="避雷"), dict(excludeNote="冲突"),
                        dict(name="2027年台历"), dict(keyword="christmas tree topper"),
                        dict(keyword="fall needlepoint kit"), dict(name="秋季公告栏装饰套装"),
                        dict(name="智能手表收纳套"), dict(keyword="iPhone 16 accessory")):
            with self.subTest(**changes):
                self.assertEqual(select(**changes)["state"], "已排除")
        self.assertEqual(select(name="DJI Mini 5 Pro 硬壳收纳包")["state"], "优先复核")
        self.assertEqual(select(keyword="watch band spring bars")["state"], "优先复核")

    def test_month_alignment_and_zero_denominators(self):
        # 只比较完整月份，1 月筛选用上年 12 月，忽略本月及更早的无关数据。
        anchor = date(2026, 1, 1)
        series = {f"{y}-{m:02d}": n for y, n in [(2024, 100), (2025, 200)] for m in range(1, 13)}
        series.update({"2025-12": 320, "2026-01": 9999, "2023-12": 0})
        self.assertEqual(trend_metrics(series, anchor), {"mom": 60, "yoy": 220, "annual": 110})
        del series["2025-06"]
        self.assertEqual(trend_metrics(series, anchor), {"mom": 60, "yoy": 220, "annual": None})
        series.update({"2025-11": 0, "2024-12": 0})
        self.assertEqual(trend_metrics(series, anchor), {"mom": None, "yoy": None, "annual": None})
        self.assertEqual(trend_metrics({"2025-12": 0, "2025-11": 10}, anchor)["mom"], -100)

    def test_exact_core_keyword_and_stable_priority(self):
        trends = {"pen holder": HISTORY,
                  "pen": {"2026-11": 1000, "2026-10": 10}}
        items = [dict(PRODUCT, keyword="pen holders", key="pen", sales=900, parent="B000000002"),
                 dict(PRODUCT, parentListed="2026-06-01", sales=800, parent="B000000003"),
                 dict(PRODUCT, keyword=" ＰＥＮ   holder "),
                 dict(PRODUCT, sales=700, parent="B000000004"), dict(PRODUCT, salesScope="asin", sales=10000)]
        results = [r["selection"] for r in screen(items, trends, TODAY)]
        self.assertEqual([r["rank"] for r in results], [4, 3, 2, 1, 5])
        self.assertIsNone(results[0]["mom"])
        self.assertEqual(results[2]["mom"], 10)
        self.assertEqual(results[2]["trendCount"], 2)
        self.assertEqual(results[2]["state"], "优先复核")
        self.assertNotIn("selection", items[0])

    def test_profile_validation_and_overrides(self):
        self.assertEqual(validate_profile(DEFAULT_PROFILE), DEFAULT_PROFILE)
        legacy = {k: v for k, v in DEFAULT_PROFILE.items() if k != "maxParentReviews"}
        self.assertEqual(validate_profile(legacy), DEFAULT_PROFILE)
        self.assertEqual(validate_profile(dict(legacy, maxParentReviews=0))["maxParentReviews"], 0)
        for changes in (dict(minSales=-1), dict(maxPrice=True), dict(maxShort=0),
                        dict(maxParentReviews=True), dict(maxParentReviews=-1), dict(maxParentReviews=2.5),
                        dict(maxVariations=True), dict(maxVariations=2.5), dict(maxVariations=-1),
                        dict(maxLong=15), dict(maxShort=25), dict(preferred=13), dict(months=10.5),
                        dict(minSales=1.1), dict(maxLong=float("inf")), dict(unknown=0)):
            with self.subTest(**changes), self.assertRaises(ValueError):
                validate_profile({**DEFAULT_PROFILE, **changes})
        result = screen([PRODUCT], TRENDS, TODAY, {"minSales": 501})
        self.assertEqual(result[0]["selection"]["state"], "未达门槛")
