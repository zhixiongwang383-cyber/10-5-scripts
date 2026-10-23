# MJJL mode — V4.1 default

Use MJJL when no provider is specified or the user explicitly selects it. Use Amazon US parameters and the same [V4.1 gates](v4.1-selection-rules.md), calculations, and shared run/direction budgets as Sorftime. Do not switch providers to fill gaps without user instruction.

## Candidate routing

- Start with connected MJJL `product_research` or `competitor_lookup`, anchored to the supplied keyword/product intent. Inspect the current exposed schema; tool namespace prefixes may change.
- Request about 20 records per page within schema limits. Prefer phrase/exact intent where appropriate; fuzzy matches still need a product-form check. For `competitor_lookup`, current match modes are 1 = phrase, 2 = fuzzy, 3 = exact.
- Do not set an upper monthly-sales filter or maximum listing age by default. Sales must be greater than 50; if an inclusive endpoint filter returns 50, reject it locally. Use latest applicable monthly data and retain its period.
- For missing fields on a known ASIN, use suitable selected-provider `asin_detail`, `asin_prediction`, `asin_sales_trend`, or `keepa_info` endpoints. Use only fields actually returned for the relevant offer and period.
- Do not start keyword-demand, traffic, new-product-share, or competition research for an established direction. Those calls belong to a separately requested analysis.

## Field mapping and one-time probe

The observed `competitor_lookup` response uses the fields below. Treat this as an evidence-backed starting map, not a promise that every endpoint/version supports identical names.

| Screening field | Observed response field | Check |
| --- | --- | --- |
| ASIN / family | `asin`, `parent` | Confirm selling configuration and parent scope. |
| Title / category | `title`, `nodeLabelPath` | Verify buyer intent and product form. |
| Price | `price` | Current offer price in USD; identify incompatible historical/promotional values. |
| Monthly sales | `units` | Confirm period and ASIN/family scope. `amzUnit` is not an automatic substitute. |
| FBA fee | `fba` | Match the selling pack/specification and fee period. |
| Listing date | `availableDate` | Decode returned date format; absence is not a hard failure. |
| Package dimensions | `pkgDimensions` | Normalize explicit units to cm; `dimension` may describe the item instead. |
| Package actual weight | `pkgWeight` | Normalize explicit units to kg; `weight` may describe the item instead. |

Use an explicit `returnFields` list such as `asin,parent,title,nodeLabelPath,price,units,fba,availableDate,pkgDimensions,pkgWeight` after verifying the response shape. The tool schema's example may mention `totalUnits`; do not assume that name is returned when the actual payload uses `units`. Sorting names such as `total_units` are separate from response-field names.

If expected fields are absent or unexpectedly all null and mapping is uncertain, make one small known-ASIN request without `returnFields` to inspect the complete payload, budget permitting. Correct the mapping and then batch missing fields. Do not repeat full probes for each ASIN or label an entire provider incapable because a projected field name was wrong.

An endpoint's `profit` value has no established equivalence to the V4.1 remaining rate; calculate locally from required inputs. Preserve package strings and units alongside normalized numbers. Do not manufacture price, sales, FBA, or package evidence from titles or BSR.

## Batching, variants, and missing data

- `competitor_lookup` currently accepts at most 40 ASINs per request; split larger batches and follow any stricter current schema limit. A batch is one call regardless of record count.
- Follow the schema's required/default `variation` setting (currently `Y` when unspecified). Its wording is not proof of child-level sales attribution; inspect returned `asin`, `parent`, and metric scope, and resolve ambiguity before passing a child ASIN.
- Deduplicate confirmed families for the passing quota. Never combine fee/package fields from different variants merely because they share a parent.
- Missing/contradictory required fields remain `REVIEW`. User-authorized package estimates may support a labelled illustrative calculation but not a verified pass. Do not present an old cached value as newly observed.
- Report provider, actual call counts, data period, capture/verification times, and field/scope limitations using the product output reference.
