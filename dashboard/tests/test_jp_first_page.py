"""日本站同词首页统计和参考竞价。仅使用内存样本。"""

import json
import unittest
from datetime import date

from dashboard.sorftime import parse_batch, row_key
from dashboard.sorftime_live import _jp_keyword


DAY = date(2026, 12, 21)
FIRST = dict(organic_count=48, organic_low_review_100_share=58.33, ad_count=5)
ROW = dict(keyword="引き出し 仕切り", market="JP", date=DAY.isoformat(), monthly_search_volume=12012,
           share_click_rate=22.09, cpc=33, first_page_competition_stats=FIRST)
FIELDS = ("organicCount", "low100Share", "adCount", "top3ClickShare", "cpc")


def parse(data):
    row, = parse_batch(json.dumps(data), market="JP")
    return row


def metrics(row):
    return tuple(row[key] for key in FIELDS)


class FirstPageTests(unittest.TestCase):
    def test_live_and_import_keep_separate_indicators(self):
        source = dict(ROW, first_page_competition_stats=dict(FIRST, product_count=53, avg_ratings=1150),
                      share_conversion_rate=12.06, top3_asin=["B000000001,22.09%,12.06%"])
        preview = _jp_keyword(source, DAY)
        self.assertEqual(preview["first_page_competition_stats"], FIRST)
        self.assertNotIn("top3_asin", preview)
        row = parse(preview)
        self.assertEqual(row, parse(source))
        self.assertEqual(row, parse(row))
        self.assertEqual(metrics(row), (48, 58.33, 5, 22.09, 33))
        self.assertEqual((row["scope"], row["market"], row["currency"]), ("results", "JP", "JPY"))
        self.assertIsNone(row["newShare"])
        self.assertIsNone(row["newSalesShare"])
        self.assertIsNone(row["top3SalesShare"])
        extra = dict(new_product_quantity_share=6, new_product_sales_volume_share=3, top3_listing_sales_volume_share=42)
        both = parse(dict(ROW, search_result_product_stats=extra))
        self.assertEqual(metrics(both), metrics(row))
        self.assertEqual((both["newShare"], both["newSalesShare"], both["top3SalesShare"]), (6, 3, 42))

    def test_csv_and_direction_is_not_the_selected_term(self):
        csv = ("站点,关键词,查询日期,月搜索量,首页自然位数,自然位低评分数占比100档,首页广告位数,"
               "前三点击占比,参考CPC日元,原始方向\n"
               "JP,引き出し 仕切り,2026-12-21,12012,48,58.33％,5,22.09%,￥33,引き出し板")
        row, = parse_batch(csv, market="JP")
        self.assertEqual(row, parse(dict(ROW, directionKeyword="引き出し板")))
        self.assertEqual(row_key(row), ("引き出し 仕切り", "2026-12-21", "results"))
        self.assertEqual(row["directionKeyword"], "引き出し板")
        self.assertEqual(row, parse(dict(directionKeyword="引き出し板", data=ROW)))
        self.assertEqual(row, parse(row))
        with self.assertRaises(ValueError):
            parse(dict(ROW, directionKeyword="原始\n方向"))

    def test_missing_fields_remain_unknown(self):
        first = dict(organic_low_review_300_share=99, ad_low_review_100_share=100)
        sparse = dict(keyword=ROW["keyword"], market="JP", date=ROW["date"], monthly_search_volume=12012,
                      first_page_competition_stats=first, share_conversion_rate=22, pit_competition_of_fp=[],
                      cpc_range="16-32", organic_count=48, ad_count=5)
        for source in (sparse, dict(data=[sparse], share_click_rate=22, cpc=33), [sparse, ROW],
                       dict(sparse, search_result_product_stats=FIRST)):
            self.assertEqual(metrics(parse(source)), (None,) * 5)
        self.assertEqual(metrics(parse(dict(ROW, first_page_competition_stats={}, 首页自然位数=48))),
                         (None, None, None, 22.09, 33))

    def test_percent_precision_counts_yen_and_sentinels(self):
        for num, pct, price in ((-1, -1, -1), (1.5, "100.01%", -9999), (None, "欠測", 0)):
            stats = dict(organic_count=num, ad_count=num, organic_low_review_100_share=pct)
            data = dict(ROW, first_page_competition_stats=stats, share_click_rate=pct, cpc=price)
            self.assertEqual(metrics(parse(data)), (None,) * 5)
            self.assertEqual(metrics(parse(_jp_keyword(data, DAY))), (None,) * 5)
        first = dict(FIRST, ad_count=0, organic_low_review_100_share="24.99999999999999999%")
        data = dict(ROW, first_page_competition_stats=first, share_click_rate="35.00000000000000001", cpc="22.5円")
        row = parse(_jp_keyword(data, DAY))
        self.assertEqual(row["low100ShareExact"], "24.99999999999999999")
        self.assertEqual(row["top3ClickShareExact"], "35.00000000000000001")
        self.assertEqual((row["cpc"], row["adCount"]), (22.5, 0))
        self.assertEqual(row, parse(row))

    def test_reject_cross_site_sources_or_terms(self):
        for change in (dict(keyword="別の語"), dict(market="US"), dict(source="MJJL"), dict(currency="USD"),
                       dict(metric_scope="top100")):
            data = dict(ROW, first_page_competition_stats=dict(FIRST, **change))
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    parse(data)
                with self.assertRaises(ValueError):
                    _jp_keyword(data, DAY)
        for change in (dict(cpc="2 USD"), dict(cpc="$2.1"), dict(cpc="15人民币"), dict(source="Keepa")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse(dict(ROW, **change))
        with self.assertRaises(ValueError):
            parse_batch("站点,关键词,参考CPC美元\nJP,棚,20", market="JP")
        us, = parse_batch(json.dumps(dict(ROW, market="US")))
        for key in FIELDS:
            self.assertNotIn(key, us)
