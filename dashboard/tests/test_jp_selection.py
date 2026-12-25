"""日本站选品决策。所有数值均为离线边界样本。"""

import json
import unittest
from datetime import date

from dashboard.jp_selection import DEFAULTS, checked_rules, evaluate
from dashboard.offers import parse_offers
from dashboard.sorftime import parse_batch


DAY = date(2027, 1, 15)
WORD = "棚 仕切り"
MONTHS = ["2026-12", "2026-11", "2026-10", "2026-09", "2026-08", "2026-07"]
ASIN, SIBLING, PARENT = "B000000001", "B000000002", "B000000000"
CHECKED = {"status": "checked", "evidence": "日文标注、规格、差异点和适用要求均已核查",
           "plan": "按板厚拆分规格，用日文长尾词小预算验证", "date": DAY.isoformat()}
# 每件 2,000 日元，广告前余 900，广告费 600，贡献率恰好 15%。
COSTS = dict(cost=20, freight=5, fx=20, tax=100, other=0, commission=10, cpc=60, cvr=10)


def radar(**changes):
    row = dict(market="JP", source="Sorftime", scope="results", keyword="棚　仕切り", date=DAY.isoformat(),
               searches=300, newShare=8, newSalesShare=3, top3SalesShare=60)
    return parse_batch(json.dumps([dict(row, **changes)]), market="JP")[0]


def offer(**changes):
    row = dict(market="JP", currency="JPY", asin=ASIN, parent=PARENT, title="棚用仕切り板", keyword=WORD,
               parentListed="2026-09-01", parentReviewCount=400, variations=8, price=2000, fba=300,
               pkgDimensionsCm="10 x 35 x 30", parentSales=301, salesMonth="2026-12",
               parentSalesHistory={"2026-11": 81, "2026-10": 0})
    return parse_offers(json.dumps([dict(row, **changes)]), source="Sorftime", market="JP")[0]


def run_selection(*, rows=None, offers=None, volumes=(300, 300, 300), reviews=None,
                  scenarios=None, rules=None, day=DAY):
    series = {m: n for m, n in zip(MONTHS, volumes) if n is not None}
    return evaluate([radar()] if rows is None else rows, [offer()] if offers is None else offers,
                    {WORD: series}, {ASIN: CHECKED} if reviews is None else reviews,
                    {ASIN: COSTS} if scenarios is None else scenarios, rules or DEFAULTS, day)


def product(**kwargs):
    return run_selection(**kwargs)["products"][0]


class JapanRuleTests(unittest.TestCase):
    def test_validate_complete_rules_and_bounds(self):
        self.assertEqual(checked_rules(DEFAULTS.copy()), DEFAULTS)
        self.assertEqual(DEFAULTS, {"months": 6, "minSales": 300})
        self.assertEqual(checked_rules(dict(months=6.0, minSales=0)), dict(months=6, minSales=0))
        for changes in ({"months": 0}, {"months": 1.2}, {"months": True}, {"maxPrice": 3980},
                        {"minSales": 100.1}, {"minSales": -1}, {"minSales": float("inf")},
                        {"minSales": float("nan")}, {"minSales": "300"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                checked_rules(dict(DEFAULTS, **changes))
        with self.assertRaises(ValueError):
            checked_rules({"minSales": 300})

    def test_exact_cutoffs_and_no_metric_substitution(self):
        for changes, expected in [
            ({}, "常规机会"), ({"searches": None}, "待补数据"), ({"newSalesShare": None}, "待补数据"),
            ({"top3SalesShare": None}, "待补数据"), ({"newShare": None, "newSalesShare": 80}, "待补数据"),
            ({"newShare": "7.9999999999999999", "newSalesShare": 80}, "继续观察"),
            ({"newSalesShare": 2.99}, "继续观察"), ({"top3SalesShare": "60.0000000000000001"}, "继续观察"),
            ({"searches": 119}, "继续观察"), ({"searches": 119, "newShare": None}, "继续观察"),
        ]:
            with self.subTest(changes=changes):
                row, = run_selection(rows=[radar(**changes)])["rows"]
                self.assertEqual(row["state"], expected)
                self.assertEqual(row["eligible"], expected == "常规机会")

    def test_tail_requires_three_complete_months_and_robust_median(self):
        for volumes, med, expected in [
            ((120, 9999, 0), 120, "长尾机会"), ((119, 9999, 0), 119, "继续观察"),
            ((120, None, 9999, 1000), None, "待补数据"),
        ]:
            with self.subTest(volumes=volumes):
                row, = run_selection(rows=[radar(searches=120)], volumes=volumes)["rows"]
                self.assertEqual((row["state"], row["median"]), (expected, med))
        self.assertTrue(product(rows=[radar(searches=10)])["qualified"])

    def test_year_rollover_freshness_and_latest_same_keyword(self):
        rows = [radar(date="2026-12-31"), radar(date="2027-01-16"),
                radar(date=None, month="2026-12"), radar(date="2027-01-14", searches=100)]
        data = run_selection(rows=rows)
        self.assertEqual(data["months"], MONTHS)
        self.assertEqual([r["current"] for r in data["rows"]], [True, True, False, False])
        self.assertEqual([r["date"] for r in data["rows"] if r["latest"]], ["2027-01-14"])
        self.assertTrue(data["products"][0]["qualified"])
        self.assertTrue(product(rows=rows[:2])["qualified"])
        self.assertEqual(product(rows=rows[2:3])["state"], "可小批试投")
        self.assertTrue(product(rows=[radar(keyword="棚仕切り")])["qualified"])
        later = run_selection(day=date(2027, 2, 1))
        self.assertEqual(later["rows"][0]["state"], "历史快照")
        self.assertIn("2027-01", later["products"][0]["reason"])


class JapanProductTests(unittest.TestCase):
    def test_inclusive_six_calendar_months_exclusive_volume_and_no_other_gates(self):
        for changes in (dict(parentListed="2026-07-15"), dict(price=39999), dict(price=None),
                        dict(parentReviewCount=10000, variations=900, pkgDimensionsCm="101 x 56 x 50"),
                        dict(parentReviewCount=None, variations=None, pkgDimensionsCm=None),
                        dict(title="名入れ プレート", keyword=None, price=None)):
            with self.subTest(changes=changes):
                item = product(offers=[offer(**changes)], rows=[], scenarios={}, volumes=())
                self.assertTrue(item["qualified"])
                self.assertEqual(item["selection"]["state"], "符合条件")
        for changes in (dict(parentListed="2026-07-14"), dict(parentSales=300), dict(parentSales=0)):
            with self.subTest(changes=changes):
                item = product(offers=[offer(**changes)])
                self.assertEqual(item["state"], "未达门槛")
                self.assertFalse(item["qualified"])
        for changes in (dict(parent=None), dict(parentListed=None, listed="2026-10-01"),
                        dict(parentListed="1970-01-01"), dict(parentListed="2027-01-16"),
                        dict(parentSales=None, monthlySales=999), dict(parentListed="2026-12-01")):
            with self.subTest(changes=changes):
                item = product(offers=[offer(**changes)])
                self.assertEqual(item["state"], "待补数据")
                self.assertFalse(item["qualified"])

    def test_other_months_and_keyword_signals_are_optional(self):
        for history in ({}, {"2026-10": 0}, {"2026-11": 80, "2026-10": 0}):
            for volumes in ((), (300, None, None), (0, 1, 2, 900, 900, 900)):
                with self.subTest(history=history, volumes=volumes):
                    item = product(offers=[offer(parentSalesHistory=history)], volumes=volumes)
                    self.assertTrue(item["qualified"])
        self.assertTrue(product(rows=[], volumes=())["qualified"])
        self.assertIsNone(run_selection(volumes=(150, 150, 150, 0, 0, 0))["rows"][0]["growth"])

    def test_cutoff_short_month_and_recalculation(self):
        last_day = date(2027, 8, 31)
        for listed, expected in [("2027-02-28", True), ("2027-02-27", False)]:
            data = run_selection(offers=[offer(parentListed=listed, salesMonth="2027-07",
                                               parentSalesHistory={})], day=last_day)
            self.assertEqual(data["since"], "2027-02-28")
            self.assertEqual(data["products"][0]["qualified"], expected)
        self.assertFalse(product(rules=dict(DEFAULTS, minSales=301))["qualified"])
        self.assertTrue(product(rules=dict(DEFAULTS, minSales=300))["qualified"])

    def test_manual_review_regulatory_flags_and_exclusions(self):
        self.assertEqual(product(reviews={})["state"], "待复核")
        rows = [radar(name="无线蓝牙音箱")]
        item = product(rows=rows, scenarios={}, reviews={})
        self.assertIn("radio", [check["id"] for check in item["checks"]])
        self.assertEqual(item["state"], "待复核")
        self.assertEqual(product(rows=rows)["state"], "可小批试投")
        self.assertEqual(product(rows=[radar(riskNote="品牌授权待核")], reviews={})["state"], "待复核")
        self.assertTrue(product(rows=[radar(excludeNote="已排雷")])["qualified"])
        self.assertTrue(product(offers=[offer(title="名入れ プレート")])["qualified"])
        rejected = product(reviews={ASIN: dict(status="blocked", evidence="包装不符")})
        self.assertEqual((rejected["state"], rejected["reason"]), ("已排除", "包装不符"))

    def test_post_ad_margin_and_unconfirmed_costs(self):
        item = product()
        self.assertEqual(item["state"], "可小批试投")
        self.assertEqual((item["calc"]["profit"], item["calc"]["margin"]), (300, 15))
        for changes, state in [({"cost": None}, "待测算"), ({"cvr": 0}, "待测算"),
                               ({"cpc": 60.01}, "利润不足"), ({"cpc": 100}, "利润不足")]:
            with self.subTest(changes=changes):
                self.assertEqual(product(scenarios={ASIN: dict(COSTS, **changes)})["state"], state)
        zero = product(scenarios={ASIN: dict(COSTS, cpc=90)})
        self.assertTrue(zero["qualified"])
        self.assertEqual(zero["state"], "利润不足")

    def test_one_candidate_per_parent_and_conflicting_evidence(self):
        data = run_selection(offers=[offer(), offer(asin=SIBLING)], reviews={ASIN: CHECKED, SIBLING: CHECKED},
                             scenarios={ASIN: COSTS, SIBLING: dict(COSTS, cpc=50)})
        best, other = data["products"]
        self.assertEqual((best["asin"], best["state"]), (SIBLING, "可小批试投"))
        self.assertEqual(other["state"], "同父规格")
        self.assertTrue(best["qualified"])
        self.assertFalse(other["qualified"])
        self.assertIn(SIBLING, other["reason"])
        for other in (offer(asin=SIBLING, parentSales=82),
                      offer(asin=SIBLING, parentSales=None, salesMonth=None, parentSalesHistory={"2026-12": 2}),
                      offer(asin=SIBLING, parentListed="2026-10-01")):
            with self.subTest(history=other["parentSalesHistory"]):
                for item in run_selection(offers=[offer(), other])["products"]:
                    self.assertEqual(item["state"], "待补数据")
                    self.assertIn("冲突", item["reason"])

    def test_preview_exclusion_does_not_change_source_product(self):
        items = [offer()]
        original = json.dumps(items)
        self.assertTrue(product(offers=items, rows=[radar(excludeNote="预览排除")])["qualified"])
        self.assertEqual(json.dumps(items), original)
        self.assertEqual(product(offers=items)["state"], "可小批试投")
