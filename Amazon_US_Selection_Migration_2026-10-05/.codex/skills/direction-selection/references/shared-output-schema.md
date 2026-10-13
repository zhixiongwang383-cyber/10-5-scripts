# Shared Amazon US research output

Use this exact section order and exact result-table columns in the trend-direction workflow. Return data that the chosen workflow actually obtained; never derive unavailable fields from guesses.

## 调研摘要

For direction work, state the Amazon marketplace, the local random seed, the random sampling scope and sampled category paths, the number of sampled nodes and attempt counts, the research method, the data source, the data time, the number of returned rows, and the number of qualified rows in two concise sentences. No user seed keyword is required. For each row, 核心关键词 is the returned buyer keyword from Sorftime.

## 结果表

Render one Markdown table with this header, without removing or reordering columns:

| 排名 | 调研类型 | 核心关键词 | 中文方向 | 产品形态 | ASIN | Amazon 链接 | 一级类目 | 售价 USD | 上架月数 | 月销 | FBA USD | 包装实重 kg | 尺寸 cm (L×W×H) | 计费重 kg | 头程 USD/件 | 最终毛利率 | 趋势 / 快筛信号 | 准入状态 | 共享查重 | 数据来源与时间 | 风险 / 淘汰理由 | 下一步 |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |

## Field policy

- Use n.a. — reason for every unsupported or intentionally uncalled field. Never write 0 for unavailable data.
- Create an ASIN link as https://www.amazon.com/dp/<ASIN> only when the ASIN is confirmed.
- Write percentages with one decimal place and USD with two decimals when the source supports those precisions.
- For direction work, use EXCELLENT_CASE, NOT_QUALIFIED, NOT_ELIGIBLE, or STOP_NO_DATA in 准入状态.
- In 趋势 / 快筛信号, state that the new-product metrics come from the Sorftime `category_keywords` first-three-page aggregate, then report the three-month new-product-count share, the three-month new-product-sales share when used for the `8%` to `<12%` borderline rule, the valid price sample count from the organic `keyword_search_results` page-1 response, the average Amazon selling price, and the median Amazon selling price. Treat an average or median above $40 as NOT_QUALIFIED — 客单价超限. Use STOP_NO_DATA when the required category-keyword fields or prices cannot support the calculation.
- Keep the random seed, random sampling scope, category path, source, timestamp, and relevant attempt counts in 数据来源与时间. Keep disqualifying facts in 风险 / 淘汰理由.
- Do not hide rejected, excluded, historical-skip, or no-data rows when the user asks for the research set. Put qualified rows first, then clearly labelled rejects, skips, and reviews.

## 结论

After the table, provide at most three bullets: the leading result, the key evidence, and the immediate next action. Do not introduce a different table or a separate product-format section.

