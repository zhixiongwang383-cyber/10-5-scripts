# ASIN product worksheet schema

Current working database: `E:\10.5-脚本\shared-direction-database-us-working.xlsx`. Read the actual worksheet names, headers, and formulas from this file before importing. The bundled workbook and column maps below are schema references only; do not select the template as the live database or assume its layout matches this working file.

The second worksheet of `assets/shared-direction-database-us.xlsx` is `产品库_ASIN模板`. Its header is row 6, data/examples begin at row 7, and A:AO contains 41 columns. Rows 7–11 are five sourced examples from the prior product workbook, not automatically approved live records. Two examples have reported non-placeholder purchase prices (¥7 and ¥34.66); the other three have blank quotes. A ¥10 placeholder is not an actual quote. The market prices and sales in the source have no unified observation time; preserve that limitation in column O.

| Area | Columns | Fields |
| --- | --- | --- |
| Product identity | A:H | 固定序号, ASIN, 产品名称, 标准方向键, 精准词, Amazon 链接, 主图图片, 主图 URL |
| US screening | I:O | 售价 USD, 月销量 件, 上架月数, 筛选毛利率, 筛选状态, 开发备注, 数据来源及核验时间 |
| Inquiry and package | P:V | 询价是否完成, 采购价 RMB, 采购链接, 长 cm, 宽 cm, 高 cm, 实重 kg |
| Chargeable weight and fees | W:AC | 体积重 kg, 计费重 kg, 采购 USD, 头程 USD, FBA USD, 佣金 USD, 退货预留 USD |
| Profit and advertising | AD:AO | 仓储 USD（固定1%）, 广告 USD, 广告费占比, 采购后毛利 USD, 采购后毛利率, 预计净利润 USD, 预计净利率, 净利润产投比 ROI, 广告订单 ACOS 费用占比, 广告订单利润率, 广告订单 ROI, 盈亏平衡广告费率（上限） |

## User inputs and defaults

- Product column B is the deduplication key for ASINs; column D may refer to the normalized direction key in `共享查重数据库` column B. Preserve the fixed serial in A. Images belong visibly in G, with their original URL in H.
- P uses a `是`/`否` dropdown, left blank until inquiry completion is known. Q must be an actual supplier purchase price in RMB, not a ¥10 placeholder. R is the supplier link; S:V are supplier or verified package dimensions and weight. I, J, K and AA are market price, sales, listing age, and FBA fee from evidence, with source/verification notes in O. M is `筛选状态`, with a `通过`/`待复核`/`不通过` dropdown and matching green/yellow/red conditional formatting. Write these Chinese values on future imports; `通过` requires all screening gates and real quoted costs to be verified.
- Header parameter row 3: B3 exchange rate **6.7 RMB/USD**; D3 first-mile rate **¥15/kg**; F3 commission **15%**; H3 return reserve **8%**; J3 overall advertising share **0%**; L3 advertising-order ACOS **0%**. These are editable assumptions, not independently verified platform fees. Storage is fixed at **1% of sale price** and is not a header parameter.

## Calculated fields (row 7 example)

| Columns | Rule |
| --- | --- |
| W:X | `W7=S7*T7*U7/6000` once all dimensions exist; `X7=MAX(V7,W7)` if actual weight exists. |
| Y:Z | `Y7=Q7/$B$3` when Q is a positive real quote; `Z7=X7*$D$3/$B$3` when chargeable weight exists. |
| AB:AD | `AB7=I7*$F$3`, `AC7=I7*$H$3`, `AD7=I7*1%`. |
| AF:AE | `AF7=$J$3` (individual rows can override); `AE7=I7*AF7`. Advertising share is positioned after advertising USD. |
| AG:AH and L | `AG7=I7-Y7-Z7-AA7-AB7-AC7-AD7`; `AH7=AG7/I7`; `L7=AH7`. This screening/purchase gross margin deducts procurement, first mile, FBA, commission, returns, and storage, excluding advertising. |
| AI:AK | `AI7=AG7-AE7`; `AJ7=AI7/I7`; `AK7=AI7/(Y7+Z7)`. The last field is net profit divided by procurement plus first-mile cost. |
| AL:AN | `AL7=$L$3` (individual rows can override); `AM7=AH7-AL7`; `AN7=(AG7-I7*AL7)/(Y7+Z7)`. ACOS describes a separate advertising-order scenario; do not subtract AE again. |
| AO | `AO7=AH7` when AH is nonnegative: the maximum total advertising rate that leaves net margin at zero. Otherwise leave blank. |

The actual workbook formulas include numeric-input and divide-by-zero guards. Gross and net profit remain blank if the required quote, shipping weight, FBA fee, or sale price is missing. Preserve those guards, formulas, image cells, percent/currency number formats, dropdowns, five example rows, and frozen columns/rows when extending the sheet.
