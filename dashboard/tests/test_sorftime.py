"""离线验证 Sorftime 新旧接口口径、严格边界与关键词排雷。"""

import json
import unittest

from dashboard.sorftime import DEFAULTS, checked_rules, combine, evaluate, parse_batch, row_key


STATS = dict(new_product_quantity_share=48.84, new_product_sales_volume_share=32.82,
             top3_listing_sales_volume_share=43.65, avg_price=21.44)
DETAIL = dict(keyword="door hinge repair kit", keyword_cn_name="门铰链维修套件", monthly_search_volume=24757,
              keyword_category="场景词", search_result_product_stats=STATS)
OLD = dict(keyword="door hinge repair kit", monthly_search_volume=23000,
           search_result_top3_pages_new_product_3m_count_share="21.33",
           search_result_top3_pages_new_product_3m_sales_share="2.60")


def parse(document):
    return parse_batch(json.dumps(document))


def state(document, history=None, rules=None):
    return evaluate(parse(document), history or set(), rules)[0]["state"]


class SorftimeTest(unittest.TestCase):
    def test_detail_and_mcp_wrappers(self):
        response = {"doc": {"keyword": "不读取文档", "monthly_search_volume": 1}, "data": DETAIL}
        mcp = {"content": [{"type": "text", "text": json.dumps(response)},
                           {"type": "text", "text": '{"notice":"other"}'}]}
        for item in (DETAIL, [DETAIL], response, {"result": mcp}, mcp["content"], {"keywords": [DETAIL]},
                     {"structuredContent": response}, {"data": {"items": [DETAIL]}}):
            row, = parse(item)
            self.assertEqual((row["source"], row["scope"], row["name"], row["searches"]),
                             ("Sorftime", "results", "门铰链维修套件", 24757))
            self.assertEqual((row["newShare"], row["newSalesShare"], row["top3SalesShare"], row["avgPrice"]),
                             (48.84, 32.82, 43.65, 21.44))
            result, = evaluate([row], set())
            self.assertEqual(result["state"], "优先复核")
            self.assertNotIn("前三页", result["reason"])
            self.assertNotIn("state", row)
            self.assertNotIn("doc", row)
            self.assertIsNone(row["date"])
            self.assertIsNone(row["month"])

    def test_category_keyword_only_is_not_share_evidence(self):
        listing = {"keyword": DETAIL["keyword"], "keyword_cn": "修复套件", "search_volume": 28432}
        for extra in ({}, {"new_product_count_share": "18.8", "page": 1},
                      {"new_product_sales_share": 90, "newproduct_sales_share": 50},
                      {"new_product_quantity_share": 36, "new_product_sales_volume_share": 61},
                      {"top100": STATS, "first_page_report": STATS},
                      {"new_product_count_share": 37, "page_range": "1–3", "metric_scope": "top100"}):
            row, = parse({"data": [dict(listing, **extra)]})
            self.assertEqual((row["searches"], row["name"]), (28432, "修复套件"))
            self.assertIsNone(row["newShare"])
            self.assertEqual(evaluate([row], set())[0]["state"], "数据待补")

    def test_date_is_separate_from_month(self):
        raw = {"query_time": "2026-12-20T20:45:32+08:00", "node_id": 1234, "page": 2, "path": "Hardware",
               "data": [DETAIL]}
        row, = parse(raw)
        self.assertEqual((row["date"], row["nodeId"], row["page"], row["category"]),
                         ("2026-12-20", "1234", 2, "Hardware"))
        self.assertIsNone(row["month"])
        self.assertEqual(row_key(row), (DETAIL["keyword"], "2026-12-20", "results"))
        row, = parse(dict(raw, month="202611"))
        self.assertEqual(row_key(row), (DETAIL["keyword"], "2026-11", "results"))
        row, = parse(dict(raw, query_time="2026-02-31", month="202613"))
        self.assertIsNone(row["date"])
        self.assertIsNone(row["month"])

    def test_csv(self):
        text = ('\ufeff站点,关键词,中文翻译,统计月份,查询日期,月搜索量,搜索结果新品数占比（%）,搜索结果新品销量占比,'
                '前三商品销量占比,均价,类目,节点ID,页码,风险备注,排除原因\n'
                '美国,pen holder,笔筒,2026-11,2026-12-20,"1,001",15.001％,0%,52%,$45,Office,123,3,,')
        row, = parse_batch(text)
        self.assertEqual((row["name"], row["searches"], row["month"], row["date"], row["page"]),
                         ("笔筒", 1001, "2026-11", "2026-12-20", 3))
        self.assertEqual((row["newShare"], row["newSalesShare"], row["top3SalesShare"], row["avgPrice"]),
                         (15.001, 0, 52, 45))
        self.assertEqual(evaluate([row], set())[0]["state"], "优先复核")

    def test_export_roundtrip(self):
        rows = parse({"node_id": "110", "query_date": "2026-12-20",
                      "data": [OLD, dict(DETAIL, keyword_category="品牌词")]})
        self.assertEqual(parse(rows), rows)
        for scope in ("results", "top3_3m"):
            for share in ("搜索结果新品数占比", "新品数占比"):
                csv = (f"关键词,统计口径,月搜索量,{share},新品销量占比,前三商品销量占比,均价\n"
                       f"pen holder,{scope},1200,19,30,48,12.5")
                row, = parse_batch(csv)
                self.assertEqual((row["scope"], row["newShare"], row["newSalesShare"],
                                  row["top3SalesShare"], row["avgPrice"]), (scope, 19, 30, 48, 12.5))
        with self.assertRaises(ValueError):
            parse(dict(OLD, scope="results"))
        with self.assertRaises(ValueError):
            parse(dict(DETAIL, scope="top3_3m"))
        self.assertEqual(state(dict(keyword="pen holder", searches=1500, newShare=16)), "数据待补")

    def test_legacy_scopes_are_never_mixed(self):
        old, = parse(OLD)
        self.assertEqual((old["scope"], old["newShare"], old["newSalesShare"]), ("top3_3m", 21.33, 2.60))
        self.assertIn("前三页", evaluate([old], set())[0]["reason"])
        row, = parse(dict(keyword="sample", new_product_count_share="0.53", page_range="1–3"))
        self.assertEqual((row["scope"], row["newShare"]), ("top3_3m", 0.53))
        row, = parse(dict(OLD, search_result_product_stats={"new_product_sales_volume_share": 90}))
        self.assertEqual((row["scope"], row["newShare"], row["newSalesShare"]), ("results", None, 90))
        self.assertEqual(len(parse([OLD, DETAIL])), 2)
        self.assertEqual(len(combine([old], parse(DETAIL))), 2)

    def test_strict_limits_and_missing_values(self):
        self.assertEqual(DEFAULTS, {"minSearch": 1000, "minShare": 15})
        for volume, share, expected in (
                (1000, 100, "未达门槛"), (1001, 15, "未达门槛"), ("1,001", "15.000000000000000001", "优先复核"),
                (1001, "15.0000", "未达门槛"), (1001, "0.99", "未达门槛"), (1001, "100%", "优先复核"),
                (1001, "100.0001%", "数据待补"), (1001, -1, "数据待补"), (1001, 0, "未达门槛"),
                (1001, "NaN", "数据待补"), (1001, "15,1", "数据待补"), (1001, None, "数据待补"),
                (1001.1, 20, "数据待补"), (None, 27, "数据待补"), (None, 1, "未达门槛")):
            with self.subTest(volume=volume, share=share):
                stats = dict(STATS, new_product_quantity_share=share)
                self.assertEqual(state(dict(DETAIL, monthly_search_volume=volume,
                                            search_result_product_stats=stats)), expected)
        self.assertEqual(state(DETAIL, rules={"minShare": 48.84}), "未达门槛")
        self.assertEqual(state(DETAIL, rules={"minSearch": 24757}), "未达门槛")
        self.assertEqual(state(DETAIL, rules={"minShare": 48.83999}), "优先复核")

    def test_no_other_gates(self):
        stats = {"new_product_quantity_share": 16}
        for extra in ({}, dict(avg_price=70, new_product_sales_volume_share=0, top3_listing_sales_volume_share=100)):
            self.assertEqual(state(dict(DETAIL, purchaseRate=0, search_result_product_stats={**stats, **extra})),
                             "优先复核")

    def test_precheck_before_gate(self):
        self.assertEqual(state(DETAIL, {"door hinge repair kit"}), "历史重复")
        self.assertEqual(state(DETAIL, {"门铰链维修套件"}), "历史重复")
        self.assertEqual(state(dict(DETAIL, keyword="iphone case")), "已排除")
        self.assertEqual(state(dict(DETAIL, excludeNote="避免")), "已排除")
        self.assertEqual(state(dict(DETAIL, riskNote="待复核")), "风险待核")
        self.assertEqual(state(dict(DETAIL, keyword="jeep cover")), "风险待核")
        self.assertEqual(state(dict(DETAIL, keyword_category="场景词、品牌词")), "风险待核")
        self.assertEqual(state(dict(DETAIL, keyword_category=["品牌词", "场景词"])), "风险待核")

    def test_no_cross_row_metrics_and_persist_notes(self):
        partial = dict(DETAIL, monthly_search_volume=None, keyword="  Door Hinge  Repair Kit ")
        wrapper = {"monthly_search_volume": 9999, "data": [partial, dict(DETAIL, excludeNote="避雷")]}
        row, = parse(wrapper)
        self.assertIsNone(row["searches"])
        self.assertEqual(row["excludeNote"], "避雷")
        replacement = dict(DETAIL, search_result_product_stats=None)
        new, = combine([row], parse(replacement))
        self.assertIsNone(new["newShare"])
        self.assertIsNone(new["avgPrice"])
        self.assertEqual((new["searches"], new["excludeNote"]), (24757, "避雷"))
        self.assertEqual(len(parse([dict(DETAIL, query_date="2026-12-20"),
                                    dict(DETAIL, query_date="2026-12-21")])), 2)

    def test_invalid_payloads_and_rules(self):
        for raw in ("", "{", "[]", "a,b\nx,y", "keyword,keyword\na,b", "站点,关键词\nCA,holder",
                    '{"data":[{"keyword":"item"}],"amz_site":"GB"}',
                    '{"isError":true,"data":[{"keyword":"item"}]}',
                    '{"source":"MJJL","keyword":"item"}', 'keyword\n' + 'word\n' * 2001):
            with self.subTest(text=raw[:50]), self.assertRaises(ValueError):
                parse_batch(raw)
        for fields in (None, {}, {"minShare": 1}, dict(DEFAULTS, minShare=100.01), dict(DEFAULTS, minShare=-1),
                       dict(DEFAULTS, minSearch=1.2), dict(DEFAULTS, minSearch=float("nan")),
                       dict(DEFAULTS, minSearch=True), dict(DEFAULTS, minRatio=1)):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                checked_rules(fields)
        self.assertEqual(checked_rules(dict(minSearch=0, minShare=0)), dict(minSearch=0, minShare=0))


if __name__ == "__main__":
    unittest.main()
