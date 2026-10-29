# Shared direction database schema

Current working database: `E:\10.5-脚本\shared-direction-database-us-working.xlsx`. Read the actual worksheet names, headers, and formulas from this file before importing. The bundled workbook and column maps below are schema references only; do not select the template as the live database or assume its layout matches this working file.

The bundled source is `assets/shared-direction-database-us.xlsx`. Worksheet 1, `共享查重数据库`, is the writable direction sheet; worksheet 2, `产品库_ASIN模板`, is the 41-column ASIN product sheet; worksheet 3, `Sheet1`, is a legacy direction mirror and not a normal import target. Both active sheets have headers in row 6 and records or product examples beginning in row 7. See [product schema](product-schema.md) for the second worksheet.

## Main-sheet fields

| Column | Field | Import rule |
| --- | --- | --- |
| A | 序号 | Fixed historical serial. Append with the next integer only; never renumber existing rows. |
| B | 标准方向键 | Unique normalized key. One row only for each direction. |
| C | 方向原词 | Retain the original buyer keyword/direction. |
| D | 中文翻译 | Write verified translation, or `n.a. — 未提供翻译`. |
| E | 首次查询日期 | Set on a new row only. Preserve on updates. |
| F | 最近查询日期 | Set to the most recent supported call time on new rows and approved updates. |
| G | 来源脚本 | Record the source skill/script, for example `方向选品` or `利润选品`. |
| H | 最近结果 | Write a concise supported result, not a raw response. |
| I | 复查状态 | Preserve the source status, such as `待复核`, `通过`, or `避雷`. |
| J | 淘汰/结论摘要 | Write the supported qualification, rejection, or follow-up summary. |
| K | 备注 | Record source, time, and any essential import note. |

## Direction-sheet constraints

- The value in B is the deduplication key and must be unique.
- A status containing `避雷` prevents automatic research and follow-up. Keep that status visible.
- Do not store ASIN, raw MCP calls, product details, or an execution log in the direction sheet. Product-level data belongs only in `产品库_ASIN模板`; neither sheet is a raw tool log.
- Preserve frozen pane `A7`, all existing styling, and each historical serial in column A.
