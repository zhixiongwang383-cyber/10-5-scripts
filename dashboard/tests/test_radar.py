"""使用合成的关键词验证解析、去重及规则边界，不需连接卖家精灵。"""

import json
import tempfile
import unittest
from pathlib import Path

from dashboard.radar import build_history, evaluate, parse_batch


RAW = dict(marketplace="US", keywords="pen holder", month="2026.11", searches=1001,
           supplyDemandRatio=3, purchaseRate=0.03, araClickRate=0.35, avgPrice=5)


def parse(*rows):
    return parse_batch(json.dumps(rows))


class RadarTest(unittest.TestCase):
    def test_v2_batch_info(self):
        item = dict(keyword="pen holder", searchVolume=1200, supplyDemandRatio=4.2, monopolyClickRate=0.23,
                    products=286, avgPrice=12.99, avgReviews=99, bid=0.6)
        data = {"month": "202611", "items": [{"resultStatus": "no_data", "keyword": "pen holder"}, item]}
        for payload in (data, {"data": data}, [data], {"month": "202611", "data": {"items": [item]}},
                        {"content": [{"type": "text", "text": json.dumps(data)}]}):
            rec, = parse_batch(json.dumps(payload))
            self.assertEqual((rec["keyword"], rec["month"], rec["searches"], rec["araClickRate"]),
                             ("pen holder", "2026-11", 1200, 23))
            self.assertEqual((rec["supplyDemandRatio"], rec["avgPrice"], rec["products"],
                              rec["avgRatings"], rec["bid"]), (4.2, 12.99, 286, 99, 0.6))
            self.assertEqual(evaluate([rec], set())[0]["state"], "优先复核")
        csv = ("keyword,month,searchVolume,monopolyClickRate,avgReviews,resultStatus\n"
               "unlisted,202611,,,,no_data\npen holder,202611,1200,0.359,99,ok")
        rec, = parse_batch(csv)
        self.assertEqual((rec["searches"], rec["araClickRate"], rec["avgRatings"]), (1200, 35.9, 99))
        self.assertEqual(evaluate([rec], set())[0]["state"], "未达门槛")

    def test_wrappers(self):
        item = dict(RAW, searchNearlyCr=-1.5, hasBrandWord=False,
                    searchDepartments=[{"label": "Other"}, {"label": "Office", "ratio": 0.8}])
        reply = {"data": {"items": [item]}}
        wrapper = {"content": [{"type": "text", "text": json.dumps(reply)},
                               {"type": "text", "text": '{"notice":"..."}'}]}
        for payload in (reply, wrapper, reply["data"], wrapper["content"]):
            r, = parse_batch(json.dumps(payload))
            self.assertEqual((r["purchaseRate"], r["araClickRate"], r["growth"]), (3, 35, -1.5))
            self.assertEqual((r["month"], r["brand"], r["category"]), ("2026-11", False, "Office"))
            self.assertIsNone(r["products"])

    def test_csv(self):
        text = ('\ufeff站点,关键词,月份,月搜索量,购买率(%),点击集中度,供需比,均价（$）,近3个月增长率\n'
                '美国,pen holder,202611,"1,001",3%,35％,3,$5,-3.6%')
        r, = parse_batch(text)
        self.assertEqual((r["searches"], r["growth"]), (1001, -3.6))
        self.assertEqual(evaluate([r], set())[0]["state"], "优先复核")
        r, = parse_batch("keywords,purchaseRate,araClickRate\npen holder,0.031,32%")
        self.assertEqual((r["purchaseRate"], r["araClickRate"]), (3.1, 32))
        self.assertIsNone(r["month"])

    def test_bad_payloads(self):
        for text in ("", "{", "[]", "a,b\nx,y", '[{"keywords":"x","marketplace":"CA"}]',
                     '{"marketplace":"UK","data":[{"keywords":"x"}]}',
                     "站点,关键词\n日本,ペン", "keywords\n" + "x\n" * 2001):
            with self.subTest(text=text[:60]), self.assertRaises(ValueError):
                parse_batch(text)

    def test_missing(self):
        r, = parse(dict(RAW, avgPrice="NaN", month="202613", products=-1, purchaseRate=1.01,
                        araClickRate=None, avgRatings=0))
        for key in ("avgPrice", "month", "products", "purchaseRate", "araClickRate"):
            self.assertIsNone(r[key])
        self.assertEqual(r["avgRatings"], 0)
        self.assertEqual(evaluate([r], set())[0]["state"], "数据待补")

    def test_identity(self):
        rows = parse(RAW, dict(RAW, keywords="  ＰＥＮ   holder  "), dict(RAW, month="2026-10"))
        self.assertEqual(len(rows), 2)
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "output" / "batch"
            folder.mkdir(parents=True)
            (folder / "history-index.json").write_text('{"normalized_terms":["Pen  Holder"]}')
            history = build_history(Path(root), [dict(key="FOO｜bar", name="词", aliases=["baz"])])
            self.assertTrue({"pen holder", "foo", "bar", "词", "baz"} <= history)
            self.assertEqual(evaluate(rows, history)[0]["state"], "历史重复")

    def test_rules(self):
        rows = parse(RAW)
        self.assertEqual(evaluate(rows, set())[0]["state"], "优先复核")
        self.assertNotIn("state", rows[0])
        for rule in (dict(minSearch=1001), dict(minRatio=4), dict(minPrice=6),
                     dict(maxClick=34.99), dict(maxPrice=4)):
            limits = {"minPrice": 1, **rule}
            self.assertEqual(evaluate(rows, set(), limits)[0]["state"], "未达门槛")
        for invalid in ({"minPrice": 45}, {"maxClick": 100.01}, {"minRatio": -1},
                        {"minSearch": float("nan")}, {"unknown": 1}, {"maxPrice": None}):
            with self.assertRaises(ValueError):
                evaluate(rows, set(), invalid)

    def test_purchase_rate_is_not_a_condition(self):
        baseline = {k: v for k, v in RAW.items() if k != "purchaseRate"}
        for extra in ({}, {"purchaseRate": None}, {"purchaseRate": 0}, {"purchaseRate": 0.0057},
                      {"purchaseRate": "未知"}, {"purchaseRate": 1}):
            item, = evaluate(parse({**baseline, **extra}), set())
            self.assertEqual(item["state"], "优先复核")
            self.assertNotIn("购买率", item["reason"])
        item, = evaluate(parse(dict(baseline, araClickRate=0.4925)), set())
        self.assertEqual(item["state"], "未达门槛")
        self.assertIn("点击集中度", item["reason"])

    def test_exclusions_and_risks(self):
        for keyword in ("smart watch cover", "personalized box", "iPhone 16", "2027 wall calendar",
                        "做旧圣诞挂饰", "shirt", "toy for kids", "summer decorations"):
            rows = parse(dict(RAW, keywords=keyword))
            self.assertEqual(evaluate(rows, set())[0]["state"], "已排除", keyword)
        for extra in (dict(hasBrandWord=True), dict(riskNote="复查"), dict(keywords="jeep duck holder")):
            self.assertEqual(evaluate(parse(dict(RAW, **extra)), set())[0]["state"], "风险待核")
        for keyword in ("shoe rack", "wedding guest book", "model 2027", "microphone stand"):
            rows = parse(dict(RAW, keywords=keyword))
            self.assertEqual(evaluate(rows, set())[0]["state"], "优先复核", keyword)


if __name__ == "__main__":
    unittest.main()
