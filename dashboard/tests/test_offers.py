"""合成数据覆盖商品和趋势导入，不访问接口或 Excel。"""

import json
import unittest

from dashboard.offers import parse_offers, parse_trends


ITEM = dict(asin="B000000001", parent="B000000001", availableDate=1788912000000,
            price=12.87, units=80633, amzUnit=100, pkgWeight="0.45 pounds", variations=1,
            title="Hose &amp; Adapter", fba=5.17, pkgDimensions="9.2 x 7.3 x 1.5 inches")


class OfferTests(unittest.TestCase):
    def test_explicit_source_and_nested_wrappers(self):
        for label in ("Sorftime", "Ｓｏｒｆｔｉｍｅ US", "", None):
            row, = parse_offers(json.dumps(dict(ITEM, source=label)), source="Sorftime")
            self.assertEqual(row["source"], "Sorftime")
        for label in ("MJJL 实测", "卖家精灵", "SellerSprite"):
            raw = json.dumps({"data_source": label, "items": [ITEM]})
            self.assertEqual(parse_offers(raw)[0]["source"], "MJJL")
            with self.assertRaisesRegex(ValueError, "来源"):
                parse_offers(raw, source="Sorftime")
        with self.assertRaisesRegex(ValueError, "来源"):
            parse_offers("ASIN,数据来源\nB000000001,Sorftime")
        for payload in ({"source": "Sorftime", "data": [dict(ITEM, source="MJJL")]},
                        {"type": "text", "source": "MJJL", "text": json.dumps(ITEM)},
                        dict(ITEM, source="Sorftime + MJJL"), dict(ITEM, source="其他平台")):
            with self.subTest(payload=payload), self.assertRaisesRegex(ValueError, "来源"):
                parse_offers(json.dumps(payload), source="Sorftime")

    def test_amazon_offer_image_only(self):
        cdn = "https://m.media-amazon.com/images/I/41ILC9kl+SL._SS200_.jpg"
        for url in (cdn, "https://other.invalid/image.jpg", cdn + "?track=true", "http://127.0.0.1:8080/a"):
            record, = parse_offers(json.dumps([dict(ITEM, imageUrl=url)]))
            self.assertEqual(record.get("image"), cdn if url == cdn else None)

    def test_v2_image_and_representative_variant(self):
        host = "https://images-na.ssl-images-amazon.com"
        path = "/images/I/71w-8-c9upL._AC_US200_.jpg"
        product = {"asin": "B000000002", "parent": "B000000001", "imageUrl": host + path,
                   "monthlySales": 801, "monthlySalesScope": "representative_variant",
                   "pkgDimensions": "10 x 7 x 0.6 inches"}
        body = {"dataMode": "monthly", "dataMonth": "202611", "items": [product], "page": 1, "billing": {}}
        row, = parse_offers(json.dumps(body))
        self.assertEqual(row["image"], "https://m.media-amazon.com" + path)
        self.assertEqual((row["sales"], row["salesScope"]), (801, "asin"))
        self.assertEqual(row["dimensions"], [10 * 2.54, 7 * 2.54, 0.6 * 2.54])
        for image in (host + ".invalid" + path, host + "@example.org" + path, host.replace("https", "http") + path,
                      host + path + "?token=1", host + path + "#fragment", host + path + ".svg",
                      host + "/images/I/../file.jpg", host + "/images/I/x%2Ffile.jpg", host + "/other" + path):
            with self.subTest(image=image):
                item, = parse_offers(json.dumps([dict(product, imageUrl=image)]))
                self.assertNotIn("image", item)

    def test_api(self):
        body = {"code": "OK", "data": {"items": [ITEM], "marketplace": "US"}}
        record, = parse_offers(json.dumps(body))
        self.assertEqual(record["parent"], record["asin"])
        self.assertEqual(record["name"], "Hose & Adapter")
        self.assertEqual(record["status"], "待复核")
        self.assertEqual(record["sales"], 80633)
        self.assertEqual(record["variations"], 1)
        self.assertEqual(record["listed"], "2026-09-09")
        for key in ("date", "salesScope", "salesMonth", "keyword"):
            self.assertIsNone(record[key])
        self.assertAlmostEqual(record["weight"], 0.45 * 0.45359237)
        self.assertEqual(record["dimensions"], [9.2 * 2.54, 7.3 * 2.54, 1.5 * 2.54])
        self.assertEqual(record["url"], "https://www.amazon.com/dp/B000000001")

    def test_csv(self):
        csv = ("站点,ASIN,父ASIN,标题,核心词,售价USD,月销量,销量月份,销量归属,上架日期,"
               "包装长cm,包装宽cm,包装高cm,包装重量kg,FBA费用USD,核验日期\n"
               '美国站,b000000002,B000000001,测试,term,$12.50,"1,320",2026.11,单品,2026-8-3,'
               "23,15,4,0.8,4.2,2026-12-01T04:30:10+08:00")
        item, = parse_offers(csv)
        self.assertEqual(item["asin"], "B000000002")
        self.assertEqual(item["parent"], "B000000001")
        self.assertEqual(item["name"], "测试")
        self.assertEqual(item["sales"], 1320)
        self.assertEqual(item["salesMonth"], "2026-11")
        self.assertEqual(item["salesScope"], "asin")
        self.assertIsNone(item["variations"])
        self.assertEqual(item["listed"], "2026-08-03")
        self.assertEqual(item["date"], "2026-12-01")
        self.assertEqual(item["dimensions"], [23, 15, 4])
        self.assertEqual((item["price"], item["weight"], item["fba"]), (12.50, 0.8, 4.2))

    def test_v2_asin_list_sales_and_package(self):
        image = "https://m.media-amazon.com/images/I/41ILC9kl+SL._SS200_.jpg"
        example = dict(asin="B000000002", parent="B000000001", availableDate="2026-10-06",
                       variations=2, price=12.35, currency="USD", fba=4.12, pkgWeight="930g",
                       pkgDimensions="10 x 8 x 2 cm", imageUrl=image, monthlySales=820, monthlySalesScope="child")
        item, = parse_offers(json.dumps({"data": {"marketplace": "US", "items": [
            {"resultStatus": "no_data"}, example]}}))
        self.assertEqual((item["asin"], item["parent"], item["variations"], item["listed"]),
                         ("B000000002", "B000000001", 2, "2026-10-06"))
        self.assertEqual((item["price"], item["fba"], item["dimensions"], item["image"]),
                         (12.35, 4.12, [10, 8, 2], image))
        self.assertAlmostEqual(item["weight"], 0.93)
        self.assertEqual((item["sales"], item["salesScope"], item["salesMonth"]), (820, "asin", None))
        with_parent = dict(example, parentUnitSales=945, salesMonth="202611")
        verified, = parse_offers(json.dumps({"items": [with_parent]}))
        self.assertEqual((verified["sales"], verified["salesScope"], verified["salesMonth"]),
                         (945, "family", "2026-11"))
        legacy_outer = {"salesScope": "family", "items": [example]}
        self.assertEqual(parse_offers(json.dumps(legacy_outer))[0]["salesScope"], "asin")
        csv = ("asin,parent,monthlySales,monthlySalesScope,parentUnitSales,salesMonth\n"
               "B000000002,B000000001,820,child,,202611\nB000000003,B000000001,125,child,945,202611")
        rows = parse_offers(csv)
        self.assertEqual([(r["sales"], r["salesScope"]) for r in rows], [(820, "asin"), (945, "family")])

    def test_parent_csv_template(self):
        csv = ("站点,ASIN,父ASIN,变体数,标题,核心词,售价USD,父体月销量,销量月份,上架日期,"
               "包装长cm,包装宽cm,包装高cm,包装重量kg,FBA费用USD,核验日期,风险备注,排除原因\n"
               "US,B000000002,B000000001,5,示例,adapter,20,501,202611,2026-07-12,"
               "30,20,10,0.5,4.2,2026-12-01,核实适配,")
        row, = parse_offers(csv)
        self.assertEqual((row["parent"], row["variations"]), ("B000000001", 5))
        self.assertEqual((row["sales"], row["salesScope"], row["salesMonth"]), (501, "family", "2026-11"))
        self.assertEqual(row["riskNote"], "核实适配")
        row, = parse_offers('ASIN,父ASIN月销量,变体数量\nB000000002,"1,321",0')
        self.assertEqual((row["sales"], row["salesScope"], row["variations"]), (1321, "family", 0))
        self.assertIsNone(row["parent"])

    def test_variation_evidence(self):
        for value, expected in ((None, None), ("", None), (-1, None), (1.2, None),
                                (False, None), ("$0", None), ("N/A", None), ("0", 0), (0, 0),
                                (5.0, 5), ("6", 6)):
            with self.subTest(value=value):
                raw = dict(asin="B000000003", variationCount=value, units=501, variation="Y")
                row, = parse_offers(json.dumps({"data": {"items": [raw]}}))
                self.assertEqual(row["variations"], expected)
                self.assertIsNone(row["salesScope"])

    def test_parent_evidence(self):
        row, = parse_offers(json.dumps([dict(ITEM, parentUnitSales=518, childUnitSales=400)]))
        self.assertEqual((row["sales"], row["salesScope"]), (518, "family"))
        for sale in (0, 500, 501):
            with self.subTest(sale=sale):
                row, = parse_offers(json.dumps([dict(ITEM, parentSales=sale)]))
                self.assertEqual((row["sales"], row["salesScope"]), (sale, "family"))
        row, = parse_offers(json.dumps([dict(ITEM, parentSales="n/a")]))
        self.assertIsNone(row["sales"])
        row, = parse_offers(json.dumps([dict(ITEM, salesScope="父 ASIN")]))
        self.assertEqual((row["sales"], row["salesScope"]), (80633, "family"))
        row, = parse_offers(json.dumps([dict(ITEM, salesScope="child")]))
        self.assertEqual((row["sales"], row["salesScope"]), (80633, "asin"))

    def test_parent_date_and_reviews(self):
        sample = dict(ITEM, availableDate="2026-08-01", reviewCount=86)
        row, = parse_offers(json.dumps({"items": [sample]}))
        self.assertEqual(row["listed"], "2026-08-01")
        self.assertIsNone(row["parentListed"])
        self.assertIsNone(row["parentReviewCount"])
        parent = dict(sample, parentListed="2026-03-02", parentReviewCount=0)
        row, = parse_offers(json.dumps({"items": [parent]}))
        self.assertEqual((row["listed"], row["parentListed"], row["parentReviewCount"]),
                         ("2026-08-01", "2026-03-02", 0))
        for labels in ("父体上架日期,父体评论数", "父体上架日期,父体评分数", "parentListed,parentReviewCount"):
            row, = parse_offers(f'ASIN,父ASIN,{labels},子体上架日期\nB000000002,B000000001,2026/3/2,"1,000",2026-08-01')
            self.assertEqual((row["parentListed"], row["parentReviewCount"]), ("2026-03-02", 1000))
            self.assertEqual(row["listed"], "2026-08-01")
        for count in (-1, True, "abc", "1,0", "$1", 1.5):
            invalid = dict(sample, parentListed="2026-02-30", parentReviewCount=count)
            row, = parse_offers(json.dumps([invalid]))
            self.assertIsNone(row["parentListed"])
            self.assertIsNone(row["parentReviewCount"])
        with self.assertRaisesRegex(ValueError, "冲突"):
            parse_offers('ASIN,父体评论数,父体评分数\nB000000002,10,20')

    def test_scope_conflicts(self):
        for payload in ([dict(ITEM, parentSales=501, salesScope="asin")],
                        [dict(ITEM, parentSales=501, salesScope="family")],
                        {"salesScope": "单品", "items": [dict(ITEM, parentSales=501)]},
                        {"salesScope": "family", "items": [dict(ITEM, salesScope="child")]}):
            with self.subTest(payload=payload), self.assertRaisesRegex(ValueError, "冲突"):
                parse_offers(json.dumps(payload))

    def test_explicit_scope_and_package(self):
        first = dict(ITEM, pkgWeight="400 g", pkgDimensions="17×14×10厘米", salesScope="family")
        second = dict(ITEM, asin="B000000002", pkgWeight="12 oz", pkgDimensions="90mm * 8cm * 1 in")
        body = {"keyword": "item", "month": "202611", "items": [first, second]}
        a, b = parse_offers(json.dumps({"data": body}))
        self.assertEqual((a["keyword"], a["salesMonth"], a["salesScope"]), ("item", "2026-11", "family"))
        self.assertEqual((a["weight"], a["dimensions"]), (0.4, [17, 14, 10]))
        self.assertIsNone(b["salesScope"])
        self.assertEqual(b["dimensions"], [9, 8, 2.54])
        self.assertAlmostEqual(b["weight"], 12 * 0.028349523125)

    def test_manual_evidence(self):
        body = {"items": [dict(ITEM, riskNote=" 需核实 A&B ", excludeNote="用途待核")]}
        row, = parse_offers(json.dumps(body))
        self.assertEqual(row["riskNote"], " 需核实 A&B ")
        self.assertEqual(row["excludeNote"], "用途待核")
        row, = parse_offers('ASIN,风险备注,排除原因\nB000000002,"规格,尺码",定制产品')
        self.assertEqual((row["riskNote"], row["excludeNote"]), ("规格,尺码", "定制产品"))

    def test_batch_metadata(self):
        body = {"batch": "us-20261220-01", "data": {"items": [
            dict(ITEM, evidence="MJJL & 核验记录", note="排除原因需另列"),
        ]}}
        row, = parse_offers(json.dumps(body))
        self.assertEqual(row.pop("batch"), "us-20261220-01")
        self.assertEqual(row.pop("evidence"), "MJJL & 核验记录")
        self.assertEqual(row.pop("note"), "排除原因需另列")
        self.assertEqual([row], parse_offers(json.dumps([ITEM])))
        for labels in ("批次,核验记录,备注", "导入批次,核验证据,开发备注", "batch,evidence,note"):
            csv = f'ASIN,{labels}\nB000000002,US_1,"核对包装,父体销量",开发补证'
            row, = parse_offers(csv)
            self.assertEqual((row["batch"], row["evidence"], row["note"]),
                             ("US_1", "核对包装,父体销量", "开发补证"))

    def test_batch_validation(self):
        for value in (None, "", "   "):
            blank = dict(ITEM, batch=value, note=value, evidence=value)
            self.assertEqual(parse_offers(json.dumps([blank])), parse_offers(json.dumps([ITEM])))
        for value in ("0", "b" * 48):
            row, = parse_offers(json.dumps([dict(ITEM, batch=value)]))
            self.assertEqual(row["batch"], value)
        for value in ("a" * 49, "中文", "Ａ", "a b", "us/1", "us.1", [], False):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "批次"):
                parse_offers(json.dumps([dict(ITEM, batch=value)]))

    def test_no_inference(self):
        raw = dict(asin="B000000003", weight="1.2 lb", dimension="1 x 2 x 3 in", amzUnit=80,
                   pkgDimensions="1x2x3", pkgWeight=0.8, availableDate="2026-02-31", variation="Y",
                   price="NaN", fba=-2, date="2026-11-11", month="2026-13", totalUnits=99)
        item, = parse_offers(json.dumps([raw]))
        for key in ("sales", "salesScope", "weight", "fba", "listed", "price", "date", "salesMonth"):
            self.assertIsNone(item[key])
        self.assertEqual(item["dimensions"], [None] * 3)

    def test_product_conflicts(self):
        self.assertEqual(len(parse_offers(json.dumps([ITEM, ITEM]))), 1)
        for batch in ([ITEM, dict(ITEM, price=4.3)], {"marketplace": "DE", "items": [ITEM]},
                      [dict(ITEM, currency="EUR")], [dict(ITEM, asin="bad")], []):
            with self.assertRaises(ValueError):
                parse_offers(json.dumps(batch))


class TrendTests(unittest.TestCase):
    def test_trend_source_is_checked_at_each_level(self):
        text = "关键词,月份,搜索量,来源\nholder,202611,101,Sorftime"
        self.assertEqual(parse_trends(text, source="Sorftime"), {"holder": {"2026-11": 101}})
        with self.assertRaisesRegex(ValueError, "来源"):
            parse_trends(text)
        with self.assertRaisesRegex(ValueError, "来源"):
            parse_trends(text, source="unknown")
        for wrong in ({"source": "MJJL"}, {"来源": "卖家精灵"}):
            point = {"date": "2026-11", "value": 101}
            for series in ({"searchVolume": [point], **wrong}, {"searchVolume": [{**point, **wrong}]}):
                raw = {"keyword": "holder", "series": series}
                with self.assertRaisesRegex(ValueError, "来源"):
                    parse_trends(json.dumps(raw), source="Sorftime")

    def test_v2_keyword_series(self):
        data = {"marketplace": "US", "keyword": "Desk  Holder", "series": {
            "searchVolume": [{"date": "2026-08", "value": None}, {"date": "2026-09", "value": 0},
                             {"date": "2026-10-01", "value": 160}, {"date": "2026-11", "value": 240}],
            "purchaseRate": [{"date": "2026-11", "value": 0.52}]}}
        expected = {"desk holder": {"2026-09": 0, "2026-10": 160, "2026-11": 240}}
        for body in (data, {"data": data}, {"content": [{"type": "text", "text": json.dumps({"data": data})}]}):
            self.assertEqual(parse_trends(json.dumps(body)), expected)
        self.assertEqual(parse_trends("keyword,date,value\nDesk Holder,2026-11-01,240"),
                         {"desk holder": {"2026-11": 240}})
        for invalid in ({"purchaseRate": [{"date": "2026-11", "value": 2}]},
                        {"searchVolume": [{"date": "2026-11-24", "value": 100}]},
                        {"searchVolume": [{"date": "2026-11", "value": 10},
                                          {"date": "2026-11-01", "value": 20}]}):
            with self.subTest(series=invalid), self.assertRaises(ValueError):
                parse_trends(json.dumps(dict(data, series=invalid)))

    def test_ignore_offer_metadata(self):
        data = "关键词,月份,搜索量,批次,核验记录,备注\npen,202611,10,无效批次,证据,说明"
        self.assertEqual(parse_trends(data), {"pen": {"2026-11": 10}})

    def test_mjjl(self):
        payload = {"code": "OK", "data": [
            {"time": "2022年02月", "keywrod": " Vacuum  Hose Adapter  ", "search": 5277},
            {"time": "2022年01月", "keywrod": "vacuum hose adapter", "search": 0},
        ]}
        wrapper = {"content": [{"type": "text", "text": json.dumps(payload)},
                               {"type": "text", "text": '{"notice":"..."}'}]}
        result = parse_trends(json.dumps(wrapper))
        self.assertEqual(result, {"vacuum hose adapter": {"2022-01": 0, "2022-02": 5277}})
        self.assertEqual(list(result["vacuum hose adapter"]), ["2022-01", "2022-02"])

    def test_csv_and_json(self):
        csv = '\ufeff站点,核心词,月份,搜索量\nUS,ＰＥＮ,2025/10,"1,100"\n美国,pen,202510,1100'
        expected = {"pen": {"2025-10": 1100}}
        self.assertEqual(parse_trends(csv), expected)
        nested = dict(keyword="pen", items=[dict(month="2025-10", searches=1100)])
        self.assertEqual(parse_trends(json.dumps(nested)), expected)

    def test_invalid(self):
        for text in ("", "{}", "[]", "keyword,month,searches\nitem,202511,2\nITEM,2025-11,4",
                     "站点,核心词,月份,搜索量\nCA,item,202511,8",
                     "核心词,月份,搜索量\nitem,202513,8", "核心词,月份,搜索量\nitem,202511,-2",
                     "核心词,月份,搜索量\nitem,202511,2.1", "月份,搜索量\n202511,3",
                     '{"data":[{"time":"2022年01月","keywrod":"pen","search":null}]}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_trends(text)


if __name__ == "__main__":
    unittest.main()
