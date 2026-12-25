"""使用临时工作簿验证解析，不依赖当前选品库中的商品、行数或日期。"""

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

from dashboard.workbook import load_workbook_data


class WorkbookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sample.xlsx"
        self.book = Workbook()
        self.directions = self.book.active
        self.directions.title = "共享查重数据库"
        self.products = self.book.create_sheet("产品库_ASIN模板")
        self.products["A3"], self.products["B3"] = "佣金率", 0.15
        self.directions["A5"] = self.products["A5"] = "数据区"
        self.directions.append([
            "序号", "标准方向键", "方向原词", "中文翻译", "最近结果", "复查状态",
            "最近查询日期", "备注", "来源脚本", "首次查询日期", "淘汰/结论摘要",
        ])
        # 故意调换列序，确保按当前表头读数据。
        self.products.append([
            "产品编号", "ASIN", "采购价", "月销量", "筛选毛利率", "采购后毛利率", "预计净利率",
            "数据来源及核验时间", "产品名称", "白底图链接", "竞品参考售价", "FBA USD", "头程 USD",
            "实重 kg", "长 cm", "宽 cm", "高 cm", "上架月数", "标准方向键", "精准词",
            "筛选状态", "开发备注",
        ])

    def read(self):
        self.book.save(self.path)
        before = self.path.read_bytes()
        data = load_workbook_data(self.path)
        self.assertEqual(before, self.path.read_bytes())
        return data

    def test_measurements_stay_with_the_original_keyword(self):
        self.directions.append([
            1, "a | pouch", "a", "袋", "月搜索量 12,345；新品数占比 18.75%；新品销售占比 2.4%；"
            "P1有价样本均价 $15.31，中位数 $14.99", "待复核", "2026-10-15T02:20:00Z",
            "Sorftime；node_id=123；合并同义词：small pouch / mini pouch；月搜索量99999",
        ])
        self.directions.append([
            2, "b", "b", None, 'monthly_search_volume="0"; search_result_top3_pages_new_product_3m_count_share="0.00"',
            "避雷", datetime(2026, 10, 31, 10, 15), "Sorftime", "利润选品 MJJL",
        ])
        self.directions.append([3, "c", "c", None, "月搜索量>3000；新品数占比>12%；新品销售占比 n.a.%"])
        a, b, c = self.read()["directions"]
        self.assertEqual((a["searchVolume"], a["newShare"], a["newSalesShare"]), (12345, 18.75, 2.4))
        self.assertEqual((a["avgPrice"], a["medianPrice"]), (15.31, 14.99))
        self.assertEqual(a["date"], "2026-10-15")
        self.assertEqual(a["aliases"], ["small pouch", "mini pouch"])
        self.assertEqual((b["searchVolume"], b["newShare"], b["source"]), (0, 0, "混合"))
        self.assertEqual(b["date"], "2026-10-31")
        for key in ("searchVolume", "newShare", "newSalesShare", "date"):
            self.assertIsNone(c[key])

    def test_preserve_avoid_status_and_skip_formula_only_rows(self):
        self.directions.append([1, "Area Rug", "rug", None, None, "避雷", "2026-09-10"])
        self.directions.append([2, "area   rug", "rug", None, None, "通过", "2026-10-11"])
        self.products.append([1, "B012345678", 2])
        self.products.append([2, "b012345678", 3])
        self.products.append([3, "invalid"])
        self.products.append([4, None, None, None, "=1+2"])
        data = self.read()
        self.assertEqual([r["status"] for r in data["directions"]], ["避雷"])
        self.assertEqual([r["asin"] for r in data["products"]], ["B012345678"])
        for key in ("duplicateProducts", "duplicateDirections", "invalidAsins"):
            self.assertEqual(data["meta"][key], 1)

    def test_product_percentages_and_unverified_costs(self):
        for i, cost in enumerate((7, 0.001, 10, "？", 0, None)):
            self.products.append([
                i + 1, f"B{i:09d}", cost, 0, "40.5%", 0.30, -0.03,
                "MJJL 2026/10/13；Sorftime 2026-10-14", "商品", None, 25, None, None, 0.2, 16, 7, 6,
            ])
        data = self.read()
        self.assertEqual(data["meta"]["commissionRate"], 15)
        first, *others = data["products"]
        self.assertEqual((first["margin"], first["grossMargin"], first["netMargin"]), (40.5, 30, -3))
        self.assertEqual((first["sales"], first["source"], first["date"]), (0, "混合", "2026-10-14"))
        self.assertEqual(first["dimensions"], [16, 7, 6])
        for item in others:
            for key in ("cost", "grossMargin", "netMargin", "fba"):
                self.assertIsNone(item[key])
