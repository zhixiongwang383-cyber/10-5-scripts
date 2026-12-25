"""日本站牌价解析及显示偏好，测试时不访问银行或实际工作库。"""
import tempfile
import unittest
from datetime import date
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from dashboard import jp_exchange, jp_workspace

DAY = date(2026, 12, 21)
PAGE = """<table>
<tr><th>货币名称</th><th>现汇买入价</th><th>现汇卖出价</th>
  <th>中行折算价</th><th>发布日期</th></tr>
<tr><td>日元</td><td>4.11</td><td>4.17</td><td>4.1475</td>
  <td class="date"> 2026/12/21 20:40:38 </td></tr>
<tr><td>美元</td><td>689</td><td>692</td><td>691</td><td>2026/12/21</td></tr>
</table>"""


class ExchangeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "jp-test.sqlite3"

    def call(self, action="workspace", body=None):
        return jp_workspace.request(action, body, path=self.file, day=DAY)

    def test_parse_uses_bank_mid_not_buy_sell_or_other_currencies(self):
        self.assertEqual(jp_exchange.parse_quote(PAGE, DAY), {"date": "2026-12-21", "cnyPer100": 4.1475})
        for old, bad in [("日元", "美元"), ("中行折算价", "现钞买入价"), ("2026/12/21", "2026/12/22"),
                         ("4.1475", "NaN"), ("4.1475", "0"), ("4.1475", ""), ("4.1475", "-4")]:
            with self.subTest(old=old, bad=bad), self.assertRaises(ValueError):
                jp_exchange.parse_quote(PAGE.replace(old, bad), DAY)

    def test_manual_display_is_separate_from_rules_and_scenarios(self):
        before = self.call()
        for value in [0, -5, True, "24", {}, float("nan"), float("inf")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.call("exchange", {"jpyPerCny": value})
        with self.assertRaises(ValueError):
            self.call("exchange", {})
        with self.assertRaises(ValueError):
            self.call("exchange", {"market": "US", "jpyPerCny": 25})
        state = self.call("exchange", {"jpyPerCny": 24.5})
        self.assertEqual(state["manual"], 24.5)
        self.assertEqual(self.call(), {**before, "exchange": state})
        self.call("exchange", {"jpyPerCny": None})
        self.assertEqual(self.call(), before)

    def test_explicit_update_retains_manual_choice_and_keeps_good_cache_on_failure(self):
        self.call("exchange", {"jpyPerCny": 25})
        new = {"date": "2026-12-22", "cnyPer100": 4.34}
        with patch.object(jp_exchange, "fetch_quote", return_value=new):
            state = self.call("exchange-refresh", {})
        self.assertEqual(state, {"quote": new, "manual": 25})
        with patch.object(jp_exchange, "fetch_quote", return_value=jp_exchange.INITIAL), self.assertRaises(ValueError):
            self.call("exchange-refresh", {})
        for failure in [TimeoutError(), BytesIO(b"<html>No data</html>")]:
            with patch.object(jp_exchange, "urlopen", side_effect=[failure]), self.assertRaises(ValueError):
                self.call("exchange-refresh", {})
        self.assertEqual(self.call()["exchange"], state)
        self.assertEqual(self.call("exchange", {"jpyPerCny": None}), {"quote": new, "manual": None})


if __name__ == "__main__":
    unittest.main()
