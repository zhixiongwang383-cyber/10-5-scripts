# Shared Amazon US research output

Use this exact section order and exact result-table columns in both the trend-direction skill and the product-selection skill. Return data that the chosen workflow actually obtained; never derive unavailable fields from guesses.

## 调研摘要

State the Amazon marketplace, seed keyword, research method, data source, data time, number of returned rows, and number of qualified rows in two concise sentences.

## 结果表

Render one Markdown table with this header, without removing or reordering columns:

| 排名 | 调研类型 | 核心关键词 | 中文方向 | 产品形态 | ASIN | Amazon 链接 | 一级类目 | 售价 USD | 上架月数 | 月销 | FBA USD | 包装实重 kg | 尺寸 cm (L×W×H) | 计费重 kg | 头程 USD/件 | 最终毛利率 | 趋势 / 快筛信号 | 准入状态 | 共享查重 | 数据来源与时间 | 风险 / 淘汰理由 | 下一步 |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |

## Field policy

- Use `n.a. — <reason>` for every unsupported or intentionally uncalled field. Never write `0` for unavailable data.
- Create an ASIN link as `https://www.amazon.com/dp/<ASIN>` only when the ASIN is confirmed.
- Write percentages with one decimal place and USD with two decimals when the source supports those precisions.
- Make `准入状态` explicit: trend work uses `EXCELLENT_CASE`, `NOT_QUALIFIED`, `NOT_ELIGIBLE`, or `STOP_NO_DATA`; use `NOT_ELIGIBLE` for a specific exclusion-screen match, not a failed new-product gate. Product selection uses `PASS`, `REVIEW`, `FAIL`, or `PARTIAL`; use `FAIL` for a confirmed specific subcategory/product-form exclusion and `REVIEW` when compliance classification or documents are unresolved.
- Keep evidence and source timestamp in `数据来源与时间`; keep disqualifying facts in `风险 / 淘汰理由`.
- Do not hide rejected rows when the user asks for research results. Put qualified rows first, then clearly labelled rejects/reviews.

## 结论

After the table, provide at most three bullets: the leading result, the key evidence, and the immediate next action. Do not introduce a different table or a separate product-format section.
