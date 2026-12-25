import unittest

from dashboard.jp_profit import calculate, checked_scenario


PRODUCT = {"price": 2000, "fba": 300}
SCENARIO = dict(cost=20, freight=5, fx=20, commission=10, tax=120, other=80, cpc=45, cvr=10)


class JPProfitTests(unittest.TestCase):
    def test_per_ad_order(self):
        result = calculate(PRODUCT, SCENARIO)
        self.assertEqual(result, dict(beforeAds=800, commissionFee=200, breakCpc=80, breakCvr=5.625,
                                      adCost=450, profit=350, margin=17.5, profitCny=17.5, missing=[]))

    def test_amount_overrides_rate_and_saved_price_uses_its_own_rate(self):
        changes = dict(SCENARIO, commissionFee=250, cpc=75)
        self.assertEqual(calculate(PRODUCT, changes)["profit"], 0)
        actual = calculate(PRODUCT, dict(SCENARIO, price=1500, fba=250))
        self.assertEqual(actual["commissionFee"], 150)
        self.assertEqual(actual["profit"], -50)
        self.assertAlmostEqual(actual["margin"], -10/3)

    def test_incomplete_inputs_never_fabricate_profit(self):
        for key in SCENARIO:
            with self.subTest(key=key):
                incomplete = dict(SCENARIO)
                del incomplete[key]
                actual = calculate(PRODUCT, incomplete)
                self.assertIsNone(actual["profit"])
                self.assertIsNone(actual["margin"])
                self.assertTrue(actual["missing"])
        for key in PRODUCT:
            with self.subTest(key=key):
                actual = calculate(PRODUCT, {**SCENARIO, key: None})
                self.assertIsNone(actual["beforeAds"])
                self.assertIsNone(actual["profit"])
                self.assertIsNone(actual["breakCpc"])
        self.assertIsNone(calculate({}, SCENARIO)["profit"])

    def test_no_click_quote_or_no_conversions(self):
        partial = calculate(PRODUCT, dict(SCENARIO, cpc=None))
        self.assertEqual(partial["breakCpc"], 80)
        self.assertIsNone(partial["adCost"])
        no_sales = calculate(PRODUCT, dict(SCENARIO, cvr=0))
        self.assertIsNone(no_sales["breakCpc"])
        self.assertEqual(no_sales["breakCvr"], 5.625)
        self.assertIsNone(no_sales["profit"])
        self.assertEqual(no_sales["beforeAds"], 800)

    def test_zero_cost_and_no_break_even(self):
        free = calculate(PRODUCT, dict(SCENARIO, commissionFee=0, cpc=0, tax=0, other=0))
        self.assertEqual(free["profit"], 1200)
        loss = calculate(PRODUCT, dict(SCENARIO, cost=100))
        self.assertLess(loss["profit"], 0)
        self.assertIsNone(loss["breakCpc"])

    def test_validation(self):
        self.assertEqual(checked_scenario({}), {})
        for fields in ([], None, {"unknown": 1}, {"price": 0}, {"fx": 0}, {"commission": 100.1},
                       {"cpc": -1}, {"cvr": 101}, {"cvr": 1e-300}, {"cvr": "10%"},
                       {"fba": True}, {"freight": float("nan")}, {"other": float("inf")}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                checked_scenario(fields)
