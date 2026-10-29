---
name: product-database-import
description: "Use for the shared Amazon US product-selection database: preview and selectively import recent direction records, or inspect and maintain its second ASIN product worksheet for concrete profit-selection candidates. Use for 导入今天的方向记录, 更新选品数据库, 产品子表, or ASIN 产品库. Preview actual record imports first and write only after the user selects records."
---

# 选品数据库导入

Review real, recently called Amazon US direction records and selectively write them into the shared database. The workbook has the direction sheet first and the ASIN product sheet second; the legacy `Sheet1` mirror is third. The bundled workbook is the schema-preserving template; use a working database copy for actual record imports. A direct request to change the skill template itself is template maintenance, not a record import.

## Required setup

- Work only with Amazon US direction records and their concrete ASIN product candidates.
- Read [database schema](references/database-schema.md) and [import protocol](references/import-protocol.md) before processing. Read [product schema](references/product-schema.md) when working with ASINs or the product sheet.
- Treat “最近一天” as the rolling 24 hours ending at execution time, using `Asia/Shanghai` unless the user gives another time zone. Show the exact cutoff in the preview.
- The current working database is `E:\10.5-脚本\shared-direction-database-us-working.xlsx`. Use it for direction and ASIN imports unless the user explicitly supplies another workbook. Read its existing `共享查重数据库` and `产品库_ASIN模板` sheets before previewing or mapping fields; actual headers and formulas take precedence over the bundled template. If this file cannot be read, report the problem instead of silently creating or selecting another database. `assets/shared-direction-database-us.xlsx` remains a schema template only.
- Accept only records backed by an actual MCP call/result with an attributable timestamp. Allowed sources are the current conversation's actual tool results, a supplied `调用与缓存` export, or a supplied recent-call record. Do not infer a call from a claim, summary, or guessed data.
- If recent records from another chat or system are unavailable, say exactly that and ask for the call-log export or the records to be provided. Do not claim cross-chat access.

## Preview first

1. Collect all eligible direction records within the time window from the available evidence.
2. Normalize each candidate key as lowercase trimmed text with collapsed internal spaces. Group duplicate keys before showing the preview, retaining the latest supported result.
3. Validate the required fields: standard direction key, original direction/keyword, call time, source skill or script, and latest result/conclusion. Mark incomplete rows `不可导入` and state the missing field.
4. Compare each key against column B of the main database sheet and mark it as `新增`, `已存在`, or `避雷已存在`.
5. Render a preview table with the exact columns below. Do not write a file at this stage.

| 候选编号 | 导入动作 | 标准方向键 | 方向原词 | 中文翻译 | 调用时间 | 来源技能/脚本 | 最近结果 | 复查状态 | 重复检查 | 导入摘要 |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

6. Ask for a clear selection in the same message: `导入全部新增`、`导入 1,3,5`、`更新 2,4`，or `不导入`.

## Import only after selection

- Import only explicitly selected `新增` candidates.
- Treat `已存在` as a skip by default. Update an existing row only when the user explicitly chooses `更新 <编号>`; preserve its fixed serial number and first-query date.
- Treat `避雷已存在` as a skip. Do not trigger new MCP research or alter its review status unless the user explicitly requests a recheck.
- Write only to the `共享查重数据库` sheet. Do not overwrite the legacy `Sheet1` mirror unless the user explicitly asks for a mirrored update.
- Preserve the existing workbook's formatting, fixed A-column serials, historical rows, and tab layout. Append a selected new row using `max(existing serial) + 1`.
- Store only the fields defined for the direction sheet. Never store ASINs, raw responses, tool logs, or product-detail data in the direction sheet.
- After writing, validate that each imported standard direction key occurs once, dates remain typed dates, and the fixed serial values of existing rows did not change.

## Result

After an import, return a compact confirmation table with `候选编号`, `动作`, `标准方向键`, `写入行`, and `结果`. State the count of new rows, updates, skips, and non-importable records. If no user selection was supplied, end after the preview and wait; do not write anything.

## ASIN product worksheet

- `产品库_ASIN模板` is the second worksheet, with 41 columns (A:AO), a left product/screening area and a right inquiry, specification, cost, and profit area. The existing five rows (7–11) are template examples, not five newly verified or automatically imported records. Preserve their source notes and the difference between verified purchase prices and missing quotes.
- Use [product schema](references/product-schema.md) for the column map, input rules, cost formulas, and worksheet defaults. Keep the product sheet in the same working workbook as the direction sheet, linking product column D to direction column B when a direction key is available.
- When asked to import actual products, preview the specific ASINs, source, quote availability, and existing matches first. Write only after the user selects them, following the product part of [import protocol](references/import-protocol.md). Do not mix product candidates into the direction preview or write products to the direction sheet.
- Preserve inserted product images, formulas, dropdowns, parameters above row 6, and existing manual sourcing data when extending or updating product rows. Do not turn a ¥10 placeholder into a verified purchase quote; never infer `询价是否完成` from the existence of a price.
- Use the product sheet's Chinese `筛选状态` values `通过`, `待复核`, and `不通过` with its dropdown and matching green/yellow/red display; do not reintroduce English status values in this sheet.
