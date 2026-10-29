---
name: profit-selection
description: "按指定关键词或已确定方向，对 Amazon US 具体 ASIN 做采购前自动初筛，按采购前剩余金额排序并交人工询价。用于利润选品、按关键词选品或筛选 ASIN；默认 MJJL，可明确选择 Sorftime。方向发现与数据库导入由各自技能处理。"
---

# 利润选品 V4.1

Find concrete Amazon US products worth manual sourcing review within a supplied keyword or established direction. Purchase quotes are intentionally outside the automatic gate. A screening pass is not a purchase approval or a net-profit claim.

## Setup and routing

- Use `E:\10.5-脚本\shared-direction-database-us-working.xlsx` as the current shared database for history lookup and authorized database handoff, unless the user explicitly supplies another workbook. Read direction history from `共享查重数据库` and existing ASIN records from `产品库_ASIN模板`; inspect actual headers before mapping fields. Report an unreadable database instead of silently using the bundled template or another workbook.
- Read [V4.1 rules](references/v4.1-selection-rules.md) for gates, formulas, evidence, budgets, and states. Read [product exclusions](references/exclusion-screen.md) before screening and [product output](references/shared-output-schema.md) before reporting.
- Default to **MJJL**. Accept explicit `接口=MJJL` or `接口=Sorftime`, including equivalent natural language. Keep the selected provider throughout the run; report unavailability rather than silently switching. Read [MJJL mode](references/mjjl-mode.md) only for that provider.
- Apply the user's explicit task thresholds, budgets, and parameter overrides before defaults, and disclose them. Work on Amazon US only. If neither a keyword nor an established direction is available, request it.
- Use the established direction as input. Do not rerun direction trends, new-product share, or market competition gates. Check only candidate relevance and specific product-form exclusions; a primary department label cannot reject a product.
- When using history, normalize direction keys by trimming, lowercasing, and collapsing whitespace. An existing direction row alone does not prove prior profit screening. Reuse attributable product research and respect an explicit avoid marker or recheck instruction.

## Product workflow

1. Inspect the selected provider's current tool schema. Search the supplied intent and close variants, normally about 20 results per page. In Sorftime mode use US `product_search_from_name` / `product_search` and targeted detail/report/variation tools as available; in MJJL mode follow its reference.
2. Remove irrelevant matches and deduplicate known parent families. Confirm the actual selling ASIN, pack count, and specification. Keep price, monthly-sales scope, FBA, and package evidence tied to that same offer; never assign parent-family sales to each child.
3. Reuse applicable evidence and run cheap gates first. Prefer the original core price/age/sales band for discovery without imposing the removed sales ceiling or age cutoff. Retrieve package/FBA details only for candidates whose decision can still change.
4. Calculate and classify using V4.1. Missing procurement is expected; missing or estimated required market/package evidence is not a verified pass. Query only decision-relevant missing or conflicting fields, using batches where supported.
5. Stop at the requested number of screening passes, exhausted relevant candidates, provider unavailability, or the direction/run call limit. Three failed candidates do not stop a direction. Report unfinished coverage separately from a confirmed product failure.
6. Rank the verified passing set by remaining USD, remaining rate, then listing recency. Report the requested passes plus clearly separated reviews/rejects as required by the output reference; never count estimates toward the passing quota.

## Output and database handoff

Use the product-only [output schema](references/shared-output-schema.md). Keep automatic screening and manual procurement review separate. Document model parameters, field evidence, sales period, verification time, overrides, and actual call counts.

Profit selection does not write direction conclusions. Do not modify direction-table results, review status, summaries, or notes, including when no ASIN qualifies. Keep that outcome in the task report or an authorized product research record.

When product import is requested or already authorized, hand the selected ASINs and their evidence to `product-database-import`:

- A V4.1 `PASS` lacking a verified purchase quote maps to the existing product sheet's `待复核`, with `初筛通过、待人工询价` in its notes. Do not translate screening `PASS` directly to final database `通过`.
- Preserve the workbook's existing procurement-based profit formulas and manual data. Do not put the procurement-before-cost rate into a formula column representing procurement-after-cost profit; put the V4.1 measures in an appropriate existing input field or notes after inspecting actual headers.
- Do not change workbook columns, dropdowns, direction records, or import authorization merely to accommodate this skill. Estimated package values keep their estimate labels through handoff.
