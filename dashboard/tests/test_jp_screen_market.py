"""日本站实测后的竞争口径、方向归档及父体占位日期。"""
from datetime import date
import json
import unittest
from dashboard.jp_selection import DEFAULTS, checked_rules, evaluate
from dashboard.sorftime import parse_batch
from dashboard.offers import parse_trends
from dashboard.jp_compliance import flags
from dashboard.sorftime_product import make_offer

DAY = date(2026, 12, 21)


def signal(**fields):
    row = dict(market="JP", keyword="傘 目印", directionKeyword="傘 マーカー", date="2026-12-21",
               monthly_search_volume=500, share_click_rate=40, cpc=27,
               first_page_competition_stats=dict(organic_count=20, organic_low_review_100_share=25))
    parsed = parse_batch(json.dumps(dict(row, **fields)), market="JP")
    return evaluate(parsed, [], {}, {}, {}, DEFAULTS, DAY)["rows"][0]


class JPMarketSignals(unittest.TestCase):
    def test_claims_flagged_for_manual_evidence(self):
        for text in ("国際線CA監修", "専門誌掲載", "スキミング防止", "ＲＦＩＤ ブロック", "消臭"):
            self.assertIn("claims", [item["id"] for item in flags(text)])
        self.assertNotIn("claims", [item["id"] for item in flags("パスポートケース")])

    def test_new_channel_never_creates_new_listing_statistics(self):
        mark = signal()
        self.assertEqual((mark["word"], mark["directionKeyword"]), ("傘 目印", "傘 マーカー"))
        self.assertEqual((mark["state"], mark["channel"], mark["eligible"]), ("常规机会", "firstPage", True))
        self.assertEqual([mark[k] for k in ("newShare", "newSalesShare", "top3SalesShare")], [None] * 3)
        for args in (dict(share_click_rate="40.000000000000001"),
                     dict(first_page_competition_stats=dict(organic_count=19, organic_low_review_100_share=75)),
                     dict(first_page_competition_stats=dict(organic_count=48, organic_low_review_100_share=24))):
            self.assertEqual(signal(**args)["state"], "继续观察")
        self.assertEqual(signal(share_click_rate=-1)["state"], "待补数据")
        self.assertEqual(signal(share_click_rate=None, first_page_competition_stats=None)["channel"], "unavailable")

    def test_no_cross_channel_substitution(self):
        mark = signal(search_result_product_stats=dict(new_product_quantity_share=5))
        self.assertEqual((mark["channel"], mark["state"]), ("results", "继续观察"))
        both = signal(search_result_product_stats=dict(new_product_quantity_share=9, new_product_sales_volume_share=4,
                                                      top3_listing_sales_volume_share=40), share_click_rate=80)
        self.assertEqual(both["state"], "继续观察")
        with self.assertRaises(ValueError):
            checked_rules(dict(DEFAULTS, maxTopClicks=101))
        with self.assertRaises(ValueError):
            checked_rules(dict(DEFAULTS, minOrganic=0))

    def test_monthly_searches_cannot_come_from_a_radar_export(self):
        for text in ("核心词,统计月份,月搜索量,统计口径\n傘,2026-11,600,results",
                     json.dumps(dict(keyword="傘", scope="results", date="2026-11-01", searches=600)),
                     json.dumps(dict(keyword="傘", month="2026-11", searches=600, organicCount=48))):
            with self.assertRaisesRegex(ValueError, "竞争快照"):
                parse_trends(text, "Sorftime", market="JP")
        self.assertEqual(parse_trends("站点,核心词,月份,搜索量\nJP,傘,2026-11,600", "Sorftime", market="JP"),
                         {"傘": {"2026-11": 600}})

    def test_parent_placeholder_is_not_a_real_launch_date(self):
        data = dict(asin="B000000001", parent_asin="B000000001", listing_date="1970-01-01",
                    online_date="2026-10-01", review_count=0)
        r = make_offer(data, data, {}, keyword="ラベル", verified=DAY, market="JP", batch="regression")
        self.assertIsNone(r["parentListed"])
        self.assertIsNone(r["parentReviewCount"])
        data.update(listing_date="2026-09-01", online_date="1970-01-01")
        r = make_offer(data, data, {}, keyword="ラベル", verified=DAY, market="JP", batch="regression")
        self.assertEqual(r["parentListed"], "2026-09-01")

