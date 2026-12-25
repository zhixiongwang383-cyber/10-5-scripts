"""核查提示仅在本地生成，测试不联网。"""

import json
import unittest
from urllib.parse import urlsplit

from dashboard.jp_compliance import CHECKS, flags


def ids(*texts):
    return [c["id"] for c in flags(*texts)]


class JapanComplianceTest(unittest.TestCase):
    def test_catalog_is_serializable_with_official_references(self):
        self.assertEqual(CHECKS, json.loads(json.dumps(CHECKS)))
        self.assertEqual(len(CHECKS), len({c["id"] for c in CHECKS}))
        for check in CHECKS:
            self.assertEqual(set(check), {"id", "label", "hint", "url"})
            source = urlsplit(check["url"])
            self.assertEqual(source.scheme, "https")
            self.assertTrue(source.hostname.endswith(".go.jp"))

    def test_normalization_and_deduplication(self):
        self.assertEqual(ids("ﾓﾊﾞｲﾙ ﾊﾞｯﾃﾘｰ", "充电宝", "ＢｌｕｅＴｏｏｔｈ Ｗｉ－Ｆｉ"), ["pse", "radio", "psImport"])
        self.assertEqual(ids("蓝牙音箱"), ["radio"])
        self.assertEqual(ids("充", "電器", None, 42), [])

    def test_child_and_food_law_are_separate_checks(self):
        self.assertEqual(ids("0歳用おもちゃ 歯固め"), ["child", "psImport", "food"])
        self.assertEqual(ids("ベビーベッド"), ["child", "psImport"])
        self.assertEqual(ids("キッズ用タオル"), ["label"])
        self.assertEqual(ids("磁力球"), ["psc", "psImport"])
        self.assertEqual(ids("弁当箱", "便当盒"), ["food", "resin", "label"])
        self.assertEqual(ids("哺乳びん"), ["food", "resin"])

    def test_market_and_advertising_warnings(self):
        self.assertEqual(ids("美容液", "护肤"), ["pharma", "medicalAds"])
        self.assertEqual(ids("止痛"), ["medicalAds"])
        self.assertEqual(ids("抗菌 売上Ｎｏ．１"), ["claims"])

    def test_accessory_phrase_does_not_hide_other_products(self):
        for term in ("手机盒", "スマホケース", "收纳架", "キッチン収納", "食器ラック", "食器棚", "化妆品收纳盒",
                     "おもちゃ 収納棚", "毛巾挂架", "Bluetoothイヤホン専用ケース", "充電器用ポーチ"):
            with self.subTest(term):
                self.assertEqual(flags(term), [])
        self.assertEqual(ids("化粧品収納ケースとタオル"), ["label"])


if __name__ == "__main__":
    unittest.main()
