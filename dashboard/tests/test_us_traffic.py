"""美国站主词的长期搜索趋势与反查证据。样例均为合成数据。"""

from datetime import date
import json
import unittest

from dashboard.offers import parse_offers
from dashboard.selection import screen
from dashboard.sorftime_product import traffic_evidence

DAY = date(2026, 12, 23)
ASIN = "B000000001"
WORD = "sample press"
OFFER = dict(asin=ASIN, parent=ASIN, name="小压板", keyword=WORD, price=12,
             parentListed="2026-09-01", parentReviewCount=35, variations=0, salesScope="family",
             dimensions=[8, 6, 2], sales=501, salesMonth="2026-11", source="Sorftime",
             starRating=3.5, trafficKeyword=WORD, trafficPage=1, trafficRank=5,
             trafficDate="2026-12-20")
UP = {**{f"2026-{m:02}": n for m, n in enumerate([100, 110, 125, 155, 200, 177], 6)},
      "2025-09": 120, "2025-10": 110, "2025-11": 200}


def assess(history=UP, **overrides):
    row, = screen([dict(OFFER, **overrides)], {}, DAY, sorftime_trends={WORD: history})
    return row["selection"]


class TrafficTests(unittest.TestCase):
    def test_last_month_dip_is_allowed_even_if_both_point_comparisons_decline(self):
        s = assess({**UP, "2026-12": 0})
        self.assertEqual((s["trafficState"], s["state"]), ("持续增长", "优先复核"))
        self.assertEqual((s["quarterSearches"], s["prevQuarterSearches"], s["yearAgoSearches"]),
                         (532, 335, 430))
        self.assertAlmostEqual(s["quarterGrowth"], 100 * 197 / 335)
        self.assertAlmostEqual(s["quarterYoY"], 100 * 102 / 430)
        self.assertLess(s["mom"], 0)
        self.assertLess(s["yoy"], 0)
        self.assertIsNone(s["annual"])

    def test_spike_at_end_does_not_override_decline(self):
        s = assess({**UP, "2026-06": 700, "2026-10": 23})
        self.assertGreater(s["mom"], 0)
        self.assertEqual(s["state"], "未达门槛")
        self.assertEqual(assess({**UP, "2025-10": 400})["state"], "未达门槛")

    def test_three_consecutive_decreases_and_annual_decline(self):
        falling = {**UP, "2026-08": 275, "2026-09": 265, "2026-10": 249, "2026-11": 245}
        s = assess(falling)
        self.assertGreater(s["slope"], 0)
        self.assertTrue(s["sustainedDrop"])
        self.assertEqual(s["state"], "未达门槛")
        annual = {"2024-12": 900, **{f"2025-{m:02}": 550 for m in range(1, 12)},
                  "2025-12": 75, **{f"2026-{m:02}": 85 for m in range(1, 6)}, **UP}
        s = assess(annual)
        self.assertGreater(s["quarterYoY"], 0)
        self.assertLess(s["annual"], 0)
        self.assertEqual(s["state"], "未达门槛")

    def test_emerging_requires_real_contiguous_history(self):
        data = {"2026-09": 320, "2026-10": 1600, "2026-11": 1230}
        self.assertEqual(assess(data, firstSearchMonth="2026-09")["trafficState"], "新词增长")
        self.assertEqual(assess(data)["state"], "待补数据")
        self.assertEqual(assess({**data, "2024-07": 5}, firstSearchMonth="2026-09")["state"], "待补数据")
        self.assertEqual(assess({**data, "2026-10": None}, firstSearchMonth="2026-09")["state"], "待补数据")
        del data["2026-09"]
        self.assertEqual(assess(data, firstSearchMonth="2026-10")["state"], "待补数据")
        self.assertEqual(assess({**UP, "2025-10": None})["state"], "待补数据")
        self.assertIsNone(assess({**UP, "2026-06": 0, "2026-07": 0, "2026-08": 0})["quarterGrowth"])

    def test_emerging_window_stops_at_first_gap_and_cannot_skip_latest_month(self):
        values = {"2026-05": 21, "2026-06": 100, "2026-08": 50, "2026-09": 100,
                  "2026-10": 225, "2026-11": 197}
        s = assess(values, firstSearchMonth="2026-05")
        self.assertEqual((s["trafficState"], s["windowMonths"]), ("新词增长", 4))
        self.assertIsNone(s["quarterGrowth"])
        for gap in ("2026-09", "2026-10", "2026-11"):
            self.assertEqual(assess({**values, gap: None}, firstSearchMonth="2026-05")["state"], "待补数据")
        self.assertEqual(assess(values)["state"], "待补数据")

    def test_star_floor_and_traffic_proof(self):
        self.assertEqual(assess(starRating=3.5)["state"], "优先复核")
        self.assertEqual(assess(starRating=3.49)["state"], "未达门槛")
        for override in [dict(starRating=None), dict(starRating=0), dict(starRating=True),
                         dict(starRating=6), dict(trafficKeyword="another"), dict(trafficPage=0),
                         dict(trafficRank=None), dict(trafficDate="2026-12-25")]:
            with self.subTest(override=override):
                self.assertEqual(assess(**override)["state"], "待补数据")

    def test_origin_comes_from_untrimmed_series_and_only_matching_organic_asin(self):
        organic = dict(keyword=WORD, asin=ASIN, latest_organic_position="第1页，第5/32位",
                       latest_organic_exposure_time="2026-12-19 23:00")
        series = dict(keyword=WORD, search_volume_trend=[202103, 3, 202609, 322, 202610, 401])
        evidence = traffic_evidence(ASIN, WORD, [organic], series, DAY)
        self.assertEqual((evidence["firstSearchMonth"], evidence["trafficRank"]), ("2021-03", 5))
        for change in [dict(asin="B000000009"), dict(keyword="different"), dict(latest_organic_position=None),
                       dict(latest_organic_position="第2页，第66/48位"), dict(latest_organic_exposure_time=None)]:
            self.assertNotIn("trafficKeyword", traffic_evidence(ASIN, WORD, [dict(organic, **change)], series, DAY))
        self.assertNotIn("firstSearchMonth", traffic_evidence(ASIN, WORD, [organic], dict(series, keyword="other"), DAY))

    def test_csv_and_json_round_trip_and_priority(self):
        records = ["ASIN,商品星级,核实主引流词,自然排名页,页内自然位,自然曝光日,首次正搜索月\n"
                   f"{ASIN},3.5,{WORD},1,5,2026-12-20,2026-09",
                   json.dumps([{**OFFER, "firstSearchMonth": "2026-09"}])]
        for src in records:
            item, = parse_offers(src, source="Sorftime")
            self.assertEqual((item["starRating"], item["trafficKeyword"], item["trafficRank"],
                              item["trafficDate"], item["firstSearchMonth"]), (3.5, WORD, 5, "2026-12-20", "2026-09"))
        items = [dict(OFFER, sfMarket=dict(newShare=q, newSalesShare=s), sales=2000-i, parent=f"B{i:09}")
                 for i, (q, s) in enumerate([(50, None), (50, 10), (25, 30), (25, 35)])]
        rows = screen(items, {}, DAY, sorftime_trends={WORD: UP})
        self.assertEqual([r["selection"]["rank"] for r in rows], [4, 3, 2, 1])
