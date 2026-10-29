# V4.1 product screening output

This file is local to `profit-selection`. It does not define or change the direction-selection skill's output despite the historical filename.

## 调研摘要

State Amazon US, the supplied direction/keyword, provider, effective gates/overrides, requested and verified-pass counts, and actual calls against direction/run limits. State whether coverage is complete or `PARTIAL` and the stop reason. Describe results as pre-procurement screening, with procurement review separate.

Show effective exchange, freight, volumetric divisor, commission, and return-reserve assumptions once; identify product-specific overrides in their rows. The exchange rate must be the real-time USD/CNY rate actually used, with its source and query time; if the user supplied the rate, label it `用户指定汇率`. Optional advertising/other/profit budgets must be explicit, not hidden defaults.

## 产品结果

Use the following columns for the product table. Put requested verified passes first, sorted according to V4.1. Place reviews and rejected products in a clearly labelled separate block using the same columns; they do not count toward the passing quota. Show their actual triggers and do not pad a shortage with estimates. If the user requests only a shortlist, summarize other screened outcomes by count/reason; provide all rows when asked for full research or export.

| 排名 | 方向/关键词 | 中文产品/规格 | ASIN / Amazon 链接 | 售价 USD | 月销 / 统计月 | 上架月数 / 标签 | FBA USD | 包装实重 kg | 包装尺寸 cm (L×W×H) | 计费重 kg | 头程 USD/件 | 采购前剩余金额 USD | 采购前筛选剩余率 | 可承受采购相关成本上限 RMB | 初筛状态 | 人工采购复核 | 数据依据 / 核验时间 | 风险 / 下一步 |
| ---: | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |

## Field policy

- `初筛状态`: `PASS — 初筛通过`, `REVIEW — 数据待核`, or `FAIL — 淘汰`. `PARTIAL` is run-level only. Never describe the rate as final gross margin, net margin, or confirmed purchasing profitability.
- `人工采购复核`: retain the evidenced manual state (`未询价`, `已询价`, `可采购`, `不采购`); ordinarily `未询价`. An automatic pass cannot establish `可采购`.
- Unknown age is `未知` and is not by itself a review state. Apply `高销量参考款` and `成熟参考款` labels where relevant without turning them into failures.
- Use `n.a. — 原因` for unavailable required fields; never fill gaps with zero. The optional procurement cap stays blank if its user-supplied scenario is incomplete; state missing scenario inputs in notes without changing the screening verdict.
- Label every estimated package value and any dependent weight, freight, remaining-rate, or cap calculation `估算`. Preserve the estimate's basis and review status. Keep a suspect source value distinguishable from a later correction.
- Retain actual provider/tool, offer/pack and sales scope, metric period, and capture/verification time. Use an explicit time zone, normally Asia/Shanghai. Do not refresh timestamps just by rereading a cache.
- Form `https://www.amazon.com/dp/<ASIN>` only for a confirmed ASIN. Keep row identity and specification consistent across inputs.
- Display money with two decimals and percentages with one decimal where appropriate; use full precision for decisions. If rounding hides a boundary decision, show extra precision and explain the strict threshold.
- Structured exports keep `screening_status`, `procurement_review_status`, and run completion separate. Keep source and assumption evidence with exported values.

## 人工复核与入库交接

Close with the most useful sourcing candidate, outstanding evidence/manual work, and any unfinished directions. An optional procurement cap is a scenario ceiling for remaining procurement-related costs, not a quote.

Only invoke product import when requested or already authorized. Hand over selected ASINs, normalized direction keys, provenance, fields, and both states. For existing databases:

- A screening pass without a verified quote stays product-table `待复核`, with `初筛通过、待人工询价` in notes.
- Inspect actual headers/formulas before mapping fields; do not assume column letters from an older template. Do not overwrite procurement-after-cost profit formulas with V4.1 remaining values or invent new workbook columns for them.
- Keep estimates labelled, preserve manual sourcing data, and do not write product outcomes into the direction sheet. A search with no candidate belongs in the task report, not a rewritten direction status.
