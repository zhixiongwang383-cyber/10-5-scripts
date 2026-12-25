"""日本站导入来源、嵌套声明及导出模板兼容性。"""

import json
import unittest

from dashboard.offers import parse_offers, parse_trends
from dashboard.sorftime import parse_batch


STATS = dict(new_product_quantity_share=8, new_product_sales_volume_share=3,
             top3_listing_sales_volume_share=60, avg_price=1800)
DETAIL = dict(keyword="棚 仕切り", market="JP", date="2026-12-20",
              monthly_search_volume=300, search_result_product_stats=STATS)
POINT = dict(date="2026-11-01", value=300)
SERIES = dict(keyword=DETAIL["keyword"], market="JP", series={"searchVolume": [POINT]})
OFFER = dict(market="JP", asin="B000000001", price=1800)


def keywords(obj):
    return parse_batch(json.dumps(obj), market="JP")


def trends(obj):
    return parse_trends(json.dumps(obj), "Sorftime", market="JP")


class JapanSourceTests(unittest.TestCase):
    def test_images_and_optional_display_columns(self):
        raw = ("站点,ASIN,中文款式名,品牌,商品星级,参考佣金JPY,商品图链接,来源,币种\n"
               'JP,B000000001,磁吸挂钩,収納,4.3,203.1,"https://images-fe.ssl-images-amazon.com/'
               'images/I/Test%2BID._AC_UL300_SR300,200_.jpg",Sorftime,JPY')
        p, = parse_offers(raw, "Sorftime", market="JP")
        self.assertEqual((p["styleName"], p["brand"], p["starRating"], p["commissionRef"]),
                         ("磁吸挂钩", "収納", 4.3, 203.1))
        self.assertEqual(p["image"], "https://m.media-amazon.com/images/I/Test%2BID.jpg")
        legacy = "https://images-fe.ssl-images-amazon.com/images/I/"
        for url in (legacy + "A.jpg?query", legacy + "A.jpg#frag", legacy + "%2F.jpg",
                    legacy + "../A.jpg", legacy + "A.svg", legacy.replace(".com", ".com.example") + "A.jpg",
                    legacy.replace("https:", "http:") + "A.jpg"):
            with self.subTest(url=url):
                item = dict(OFFER, imageUrl=url, starRating=6, commissionRef=-5)
                p, = parse_offers(json.dumps(item), "Sorftime", market="JP")
                self.assertFalse({"image", "starRating", "commissionRef"} & p.keys())

    def test_conflicting_market_currency_or_source_at_each_level(self):
        for changes in (dict(amz_site="US"), dict(keyword_support_site="GB"), dict(国家站点="美国站"),
                        dict(currencyCode="USD"), dict(货币="CNY"), dict(source="MJJL"),
                        dict(来源平台="SellerSprite"), dict(data_source="Keepa"), dict(source="Sorftime US"),
                        dict(source="Sorftime + Keepa")):
            with self.subTest(changes=changes):
                for obj in (dict(DETAIL, **changes), dict(rows=[DETAIL], **changes),
                            dict(DETAIL, search_result_product_stats=dict(STATS, **changes)),
                            dict(type="text", text=json.dumps(DETAIL), **changes)):
                    with self.assertRaises(ValueError):
                        keywords(obj)
                for obj in (dict(SERIES, **changes), dict(SERIES, series=dict(SERIES["series"], **changes)),
                            dict(SERIES, series={"searchVolume": [dict(POINT, **changes)]})):
                    with self.assertRaises(ValueError):
                        trends(obj)
                with self.assertRaises(ValueError):
                    parse_offers(json.dumps(dict(items=[OFFER], **changes)), "Sorftime", market="JP")

    def test_reject_unsupported_scope_or_misaligned_stats(self):
        for scope in ("same_keyword_search_result_top3_pages_within_3_months", "top3_3m", "top100"):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                keywords(dict(scope=scope, data=[dict(DETAIL, scope="results")]))
        for stats in (dict(STATS, keyword="別の語"), dict(STATS, avg_price="20 USD"),
                      dict(STATS, metric_scope="top100"), [STATS]):
            with self.subTest(stats=stats), self.assertRaises(ValueError):
                keywords(dict(DETAIL, search_result_product_stats=stats))
        with self.assertRaises(ValueError):
            keywords({"category_keywords": [DETAIL]})
        row = DETAIL.copy()
        row.pop("monthly_search_volume")
        for alias in ("search_volume", "searchVolume", "SEARCH-VOLUME"):
            with self.subTest(alias=alias), self.assertRaises(ValueError):
                keywords(dict(row, **{alias: 9000}))

    def test_consistent_wrappers_and_workspace_json(self):
        data = DETAIL.copy()
        del data["market"]
        wrapper = dict(type="text", market="日本站", source="Sorftime MCP", text=json.dumps(data))
        row, = keywords({"currency": "JPY", "data": [wrapper]})
        self.assertEqual((row["searches"], row["newShare"], row["avgPrice"]), (300, 8, 1800))
        self.assertEqual(keywords([row]), [row])
        self.assertEqual(trends(SERIES), {DETAIL["keyword"]: {"2026-11": 300}})

    def test_monthly_series_cannot_use_rolling_counts_or_other_terms(self):
        for record in (dict(market="JP", keyword=DETAIL["keyword"], month="2026-11", monthly_search_volume=500),
                       dict(SERIES, series=dict(SERIES["series"], keyword="別の語")),
                       dict(SERIES, series={"searchVolume": [dict(POINT, keyword="別の語")]}),
                       dict(SERIES, series={"searchVolume": [POINT, dict(POINT, value=None, market="US")]}),
                       dict(SERIES, isError=True)):
            with self.subTest(record=record), self.assertRaises(ValueError):
                trends(record)
        sparse = dict(SERIES, series={"searchVolume": [POINT, {"date": "2026-10-01", "value": None}]})
        self.assertEqual(trends(sparse), trends(SERIES))

    def test_workbench_csv_columns(self):
        converted = ("站点,关键词,查询日期,月搜索量,参考CPC日元,参考点击费折算人民币,来源,币种,统计口径\n"
                     "JP,棚 仕切り,2026-12-20,300,36,1.49,Sorftime,JPY,results")
        item, = parse_batch(converted, market="JP")
        self.assertEqual(item["cpc"], 36)
        with self.assertRaises(ValueError):
            parse_batch(converted.replace("参考点击费折算人民币", "CPC人民币"), market="JP")
        raw = ("站点,关键词,中文翻译,统计月份,查询日期,月搜索量,搜索结果新品数占比,搜索结果新品销量占比,"
               "前三商品销量占比,均价,类目,节点ID,页码,风险备注,排除原因,来源,币种,统计口径\n"
               "JP,棚 仕切り,隔板,,2026-12-20,300,8,3,60,1800,收纳,,,,,Sorftime,JPY,results")
        row, = parse_batch(raw, market="JP")
        self.assertEqual((row["newShare"], row["newSalesShare"], row["top3SalesShare"]), (8, 3, 60))
        offer = ("站点,ASIN,售价JPY,FBA费用JPY,父体销量序列,来源,币种\n"
                 'JP,B000000001,1800,0,"{""2026-11"":81}",Sorftime,JPY')
        product, = parse_offers(offer, "Sorftime", market="JP")
        self.assertEqual((product["price"], product["fba"], product["parentSalesHistory"]), (1800, 0, {"2026-11": 81}))
        self.assertEqual(parse_trends("站点,核心词,月份,搜索量\nJP,棚 仕切り,2026-11,300", "Sorftime", market="JP"),
                         trends(SERIES))


if __name__ == "__main__":
    unittest.main()
