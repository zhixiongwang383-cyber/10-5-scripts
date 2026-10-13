---
name: direction-selection
description: "Use for Amazon US opportunity discovery when the user wants randomly sampled, blue-ocean product directions rather than a finished product shortlist. First exclude listed avoid-list forms and every direction already present in the shared history database, then use Sorftime's first-three-page organic aggregate for three-month new-product share and apply a hard average/median selling-price cap. Use for requests such as 随机找趋势方向, 找蓝海方向, 美国站趋势雷达, or 规避历史方向后找新品。"
---

# 方向选品

Discover and validate Amazon US product directions through random market sampling. Return direction-level opportunities, not a random product dump, ASIN shortlist, or full profitability study.

## Required setup

- Work only on Amazon US.
- Do not require or ask for a seed keyword. The workflow starts from Sorftime's Amazon US category tree or another Sorftime category-discovery equivalent.
- Use the connected Sorftime MCP exclusively for every market and product-data call. Do not invoke MJJL, web search, or another Amazon data connector. Inspect Sorftime's available tool descriptions before calling it. If Sorftime is unavailable or does not return a required field, preserve the missing-data state; do not invent figures.
- Read the V4.8 rules, shared output schema, and category/product exclusion screen before sampling. The current rules use Sorftime `category_keywords`'s first-three-page aggregate field `search_result_top3_pages_new_product_3m_count_share` as the new-product metric, use the matching sales-share field for the borderline band, and require a returned-product average/median price guard.
- Read the current shared direction database before sampling. Use the main direction sheet's standard direction key column when available. Normalize Unicode text with case folding, trimmed text, collapsed internal spaces, and the separator " | ". Build a canonical key as normalized core buyer keyword + " | " + normalized specific product form, and keep the normalized core keyword as a secondary duplicate key.
- Treat every existing canonical or secondary normalized direction key as already researched and unavailable for this run, including rows marked as researched, pending review, or avoid. Treat rows containing an avoid conclusion as an explicit stop list. If the current database cannot be read, return STOP_NO_DATA rather than claiming that history was excluded.
- Exclude the specific saturated subcategories and complex product forms in the exclusion screen before the new-product gate. Never exclude an entire Amazon primary category from its name alone.

## Random discovery workflow

1. Load the exclusion screen and the shared direction database. Build two in-memory stop lists: excluded product forms/categories and all normalized historical direction keys.
2. Generate a local pseudo-random seed from the Asia/Shanghai execution timestamp and record it. Query the Amazon US category tree with Sorftime, locally shuffle the returned roots, recursively expand sampled nodes until a specific queryable subcategory is reached, and sample without replacement. This is a bounded local shuffle of Sorftime results, not a statistically uniform whole-market sample. Use the returned category path and node ID; do not choose categories from memory or web search.
3. For each sampled node, query Sorftime `category_keywords`, normally page 1. Preserve the returned core buyer keyword, specific product form, and subcategory. Treat `search_result_top3_pages_new_product_3m_count_share` as the authoritative first-three-page, within-three-month new-product-count share and retain `search_result_top3_pages_new_product_3m_sales_share` for the borderline rule.
4. Normalize the returned canonical direction key and secondary core-key. Skip it before scoring when either key matches the history stop list, the exclusion screen, or another candidate already seen in this run. Keep a compact sampling audit note so the skipped reason remains visible.
5. For each remaining eligible direction, use the returned category-keywords fields to apply the three-month first-three-page gate: `>=12%` passes; `8%` to `<12%` passes only when the matching three-month new-product sales share is `>=5%`; `<8%` fails. Then query Sorftime `keyword_search_results` once with page 1 and organic positions only, up to 20 products, for the returned-product price guard. Across all valid returned USD selling prices, calculate the arithmetic average and median. Exclude directions when either price value is strictly greater than $40. Never fill missing aggregate fields, sales shares, or prices with zero or infer them.
6. On the first direction that passes both the three-month first-three-page new-product gate and the price guard, mark it EXCELLENT_CASE — 新品数占比与客单价通过 and output it. Rank qualified directions by three-month new-product-count share descending, then three-month new-product-sales share descending. The default request returns one direction and stops after the first pass. Continue sampling only when the user asks for more than one direction.
7. On a three-month new-product gate failure, mark the direction NOT_QUALIFIED — 新品数占比未通过. When the average or median returned selling price is above $40, mark NOT_QUALIFIED — 客单价超限. Keep the row visible when research results are requested and continue sampling until the requested qualified count is reached. A missing required three-month aggregate, borderline sales share, or price response is STOP_NO_DATA; optional checks cannot rescue a failed or unevaluable required gate.
8. Do not impose an internal Sorftime call-count budget or stop solely because an attempt count is high. Continue sampling until the requested qualified count is reached; if the user does not specify a count, stop after the first direction that passes both required gates. Count every sampled node, duplicate, exclusion, review, price check, retry, and no-data response for audit and report those counts. Stop when the requested result count is reached, a required field cannot be evaluated, Sorftime returns a category/source stop or fails, or the user stops the run.
9. Run optional checks only when the user expressly selects them. The required keyword_search_results page-1 price response must be reused if P1 is later selected; do not make a duplicate call. When more than one optional check is selected, use this order: keyword_trend; product_search_from_name with 10 same-form samples; P1 checks on the already returned keyword_search_results page. P1 is always last.
10. Prepare one normalized direction record for the shared database after the conclusion. Use the product-database-import workflow's preview and user-selection step before writing a workbook row. Store only the direction and conclusion, never raw responses, ASIN caches, or logs.

## Guardrails

- The absence of a seed keyword is intentional. Never stop only because the user did not provide one.
- Random means bounded local pseudo-random sampling of Sorftime category markets. Record the seed, sampled roots, sampled category paths, and attempt counts. Do not run an unbounded whole-site product scan or select a direction from memory.
- Exclude all existing canonical and secondary history keys before the core gate, regardless of their current review status. Do not recreate a historical direction unless the user explicitly asks for a recheck.
- Apply the exclusion screen to the most specific returned subcategory and product form. A broad department name such as Home & Kitchen, Beauty & Personal Care, Pet Supplies, Sports & Outdoors, Toys & Games, Clothing, Grocery, Health & Household, or Electronics is not a rejection reason by itself.
- Treat the first-three-page three-month new-product-count aggregate and the returned-product price guard as required core gates. The three-month count share is the primary ranking signal, and the matching three-month sales share is used only for the `8%` to `<12%` borderline band. In this workflow, an eligible unseen direction that passes both gates is a new-product blue-ocean candidate. This status is an opportunity signal, not a claim that the whole market has low concentration unless a concentration/P1 check is also run. Trend, lightweight, and P1 remain optional annotations.
- Do not automatically run any optional check after a core pass. An optional failure adds a review note but cannot reverse a core pass.
- Do not call product detail, Top100 reports, full VOC, supplier search, or profitability deep dives in this skill. The required price guard may use only the returned product-level selling-price fields from the single keyword_search_results page.
- Retry missing required category-keyword or price data once after 75 seconds when a retry is possible. Retry a selected optional response once after 75 seconds. Record STOP_NO_DATA or n.a. — 数据未获取 when the response remains unavailable.
- Keep duplicate directions, excluded directions, source errors, timeouts, and no-data states visible in the result. Never fill missing fields with zero or guessed values.

## Output

Render the result according to the shared output schema.

- Set 调研类型 to 趋势方向.
- In the summary, state Amazon US, the local random seed, the random sampling scope and sampled category paths, the number of sampled nodes and attempt counts, the Sorftime method, the category-keyword/price response times when available, returned rows, and qualified rows. Do not describe a nonexistent user seed.
- Set 核心关键词 to the returned buyer keyword for each direction. It is not a required user input.
- Start 趋势 / 快筛信号 with the first-three-page three-month new-product-count share, the three-month new-product-sales share when used for the borderline band, the valid price sample count, average selling price, and median selling price. Set 准入状态 to EXCELLENT_CASE — 新品数占比与客单价通过 after both required gates pass. Use NOT_QUALIFIED — 新品数占比未通过 for a three-month gate failure, NOT_QUALIFIED — 客单价超限 for an average or median price above $40, NOT_ELIGIBLE — 排除规则命中 for an exclusion match, and STOP_NO_DATA when the required aggregate, borderline sales share, or prices cannot support the required calculation.
- Set product-specific fields, including ASIN, FBA, size, and margin, to n.a. — 方向阶段未调用产品详情 unless the same field was explicitly returned and is essential to the direction verdict. The selling-price average and median are required direction-level signals and must be reported separately.
- Rank qualified directions first by three-month first-three-page new-product-count share, then by the matching three-month new-product-sales share. Keep sampled rejects and skipped reasons after them when the user asks for the research set.

