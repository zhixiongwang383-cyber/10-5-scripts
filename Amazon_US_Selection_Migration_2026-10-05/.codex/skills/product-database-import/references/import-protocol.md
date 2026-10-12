# Recent direction import protocol

## Eligible records

An eligible record must be from Amazon US, be inside the rolling 24-hour window, and have all of the following:

1. A real MCP/tool result or supplied call-log record.
2. A source timestamp.
3. A standard direction key and original direction/keyword.
4. The source skill/script and a supported latest result or conclusion.

Missing evidence makes a row `不可导入`; do not reconstruct it from memory or a plain-language claim.

## Preview deduplication

1. Normalize keys with lowercase, trim, and collapsed spaces.
2. Consolidate repeated candidates in the same 24-hour window into one preview row using the most recent supported result.
3. Look up the normalized key in the main sheet's column B.
4. Use `新增` for absent keys, `已存在` for ordinary matches, and `避雷已存在` when the matching row's review status includes `避雷`.

## Selection and writing

- No user selection means preview only.
- `导入全部新增` imports only new rows.
- `导入 <编号列表>` imports listed new rows and reports other selections that cannot be imported.
- `更新 <编号列表>` updates only existing rows after an explicit instruction. Preserve A, B, C, D, and E unless the user explicitly asks to correct them.
- Write dates as dates, not text. Keep results concise and traceable to the source timestamp.
- After the edit, inspect the written rows, verify no duplicate B value, and preserve all existing rows and formatting.

## Product candidates (separate request)

Apply this section when the user asks to import concrete ASINs from profit selection, not when they request only direction records.

1. Collect traceable product evidence from the current tool results or a supplied product workbook. Record the source and its actual verification time, or mark the market data as having no unified query time. Do not invent a time, price, quote, package size, or fee.
2. Compare each candidate's uppercase ASIN against column B of `产品库_ASIN模板`, including example rows 7–11. Preview ASIN, product name, direction key, market price, actual quote or `待询价`, existing-match status, source, and intended action. Clearly identify whether a match is a template example. Ask the user to select new rows or explicitly approve an update before writing.
3. Write selected new ASINs to the product sheet in a working workbook, extending the 41-column formulas, formatting, dropdowns, and image placement when necessary. Update existing ASIN rows only on explicit instruction. Keep manually supplied sourcing values and completion flags unless the user explicitly changes them.
4. Preserve the first direction sheet and third legacy mirror. Keep formulas tied to header parameters and leave dependent profits blank when procurement price, shipping weight, or FBA fee is missing. Validate unique ASINs, the direction link when available, real quote provenance, five existing sample rows, and formula behavior before reporting the result.
