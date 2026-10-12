---
name: profit-selection
description: "Use for Amazon US product selection when the user supplies a specific keyword and wants concrete ASIN-level candidates ranked by the V4.0 profit-priority hard gates. Use Sorftime MCP exclusively for keyword-focused product search, ASIN screening, package data, shipping calculation, and margin ranking. Use for requests such as 按关键词选品, 找五个产品, 美国站选品, 毛利优先筛品, or 筛选 ASIN."
---

# 利润选品

Screen concrete Amazon US products from a user-specified keyword. Use a focused fuzzy keyword search, not a random whole-site investigation. Apply the V4.0 operational configuration derived from the supplied V3.0 template and the user's current exchange-rate setting.

## Required setup

- Work only on Amazon US. Exclude all Japan-market data, links, and analysis.
- Require a specific keyword or a direction returned by the trend-direction skill. Ask for one if absent.
- Use the connected Sorftime MCP exclusively for discovery, ASIN screening, and package details. Do not call MJJL or another Amazon data connector, even when connected. Inspect the actual Sorftime tool descriptions and use US-site parameters. If Sorftime is unavailable, stop and say it must be connected; if a required field is absent, mark the product `REVIEW` rather than switching providers, using web search, or inventing a value.
- Read [V4.0 selection rules](references/v4.0-selection-rules.md) and [the shared output schema](references/shared-output-schema.md) before research.
- Read [category and product exclusions](references/exclusion-screen.md) before screening. Apply exclusions to the specific subcategory or product form; never reject an entire Amazon primary category.
- Check the shared direction database when available. Normalize direction keys as lowercase trimmed keywords. Respect an already-researched direction unless the user asks for a recheck.

## Workflow

1. Search only the user's keyword and close fuzzy variants with Sorftime `product_search_from_name` (up to 20 per page). Use Sorftime `product_search` with `search_name` and US price/sales filters where useful. Keep the query anchored to the requested product intent; do not scan the whole marketplace randomly.
2. Create ASIN candidates from those Sorftime results. For each candidate, obtain or verify the ASIN, Amazon link, primary category, current US price, listing age, monthly sales estimate, and FBA fee. Use Sorftime `product_detail` for a missing decisive ASIN-level field; use `product_report` only if the detail response lacks a decision-changing field. Use `product_variations` only when parent/child ASIN data must be resolved.
3. Apply the price, listing-age, monthly-sales, specific subcategory, and product-complexity gates before a package-data call. Unless the user explicitly changes it, require monthly sales strictly above 50 and below 1,000 units. Treat missing sales as `REVIEW` and values outside the range as `FAIL`. Do not use a primary-category name alone as a red-ocean rejection reason. Stop deep verification immediately for a failed ASIN.
4. For a preliminary pass, obtain package actual weight and, where available, length, width, and height from Sorftime ASIN-level data. Calculate chargeable weight, first-mile shipping, and final screening margin using the V4.0 rules. If Sorftime does not supply FBA or usable package weight after the targeted check, keep `REVIEW` and leave the margin unavailable.
5. Mark only fully populated passing rows as `PASS`. Mark missing core fields as `REVIEW`; request only the missing field. Mark hard-gate failures as `FAIL` with the exact reason.
6. Stop the current direction after three consecutive `FAIL` rows. If fewer than the requested number of qualified products remain, return the valid rows as `PARTIAL`; never weaken a hard gate to meet quota.
7. Record the direction conclusion to the shared direction database, but do not save raw tool responses, per-ASIN cache entries, or logs as direction history.

## Margin and ranking

- Use the exact monthly-sales, price, listing-age, and margin thresholds in [V4.0 selection rules](references/v4.0-selection-rules.md), plus the specific subcategory and product-form exclusions in [category and product exclusions](references/exclusion-screen.md).
- Calculate chargeable weight as `max(actual package weight kg, L cm × W cm × H cm ÷ 6000)`. When any dimension is missing, use actual package weight only and label the calculation basis.
- Calculate first-mile cost as `chargeable weight × ¥15/kg ÷ 6.7`. Use the fixed commission rate of 15% and fixed return rate of 8%.
- Calculate final screening margin as `1 − FBA/price − 15% − 8% − first-mile/price`. Do not add purchase cost, storage, advertising, ROI, or a dynamic return rate; label the result as the script's screening margin, not a complete landed-profit forecast.
- Sort `PASS` rows by final screening margin descending, listing age ascending, then price ascending.

## Guardrails

- Preserve the 100 effective-call budget: direction exploration 25%, initial screening plus package deep check 60%, and review/overflow 15%. History lookup, automatic calculation, and history write-back do not consume this product-data budget.
- Reuse complete, current fields. Call only when a missing, stale, conflicting, or newly introduced field can change the decision.
- Count only Sorftime calls toward the 100-call product-data budget. If a Sorftime endpoint or field is unavailable, report it and continue only with fields already returned by Sorftime; do not use another provider to fill the gap.
- Treat a missing required field as `REVIEW`, never as zero or a pass.
- Do not reject a candidate solely because it belongs to a broad Amazon primary category. Record the actual subcategory or product-form trigger from [category and product exclusions](references/exclusion-screen.md). Do not invent compliance requirements; if a product's classification or documents are unclear, mark `REVIEW` and state what must be verified.
- Do not use a purchase-cost-rate assumption, warehouse-rate assumption, advertising ACOS, or ROI threshold.
- Keep an ASIN's Amazon link only after confirming its ASIN. Do not infer product details from a title alone.

## Output

Render the result exactly according to [the shared output schema](references/shared-output-schema.md).

- Set `调研类型` to `利润选品`.
- Populate the ASIN, Amazon link, category, price, age, FBA, package data, chargeable weight, first-mile cost, and final screening margin where verified.
- Set `趋势 / 快筛信号` to `n.a. — 未运行趋势方向雷达` unless the user supplied a verified trend result.
- Use `PASS`, `REVIEW`, `FAIL`, or `PARTIAL` exactly in `准入状态`; place every failed gate and incomplete field in `风险 / 淘汰理由`.
- Return no more rows than the user asks for when enough `PASS` rows exist. If fewer pass, return the smaller valid set and state `PARTIAL` rather than padding the table with guesses.
