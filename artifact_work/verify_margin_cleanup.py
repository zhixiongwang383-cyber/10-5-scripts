import collections
import json
import openpyxl

root = r"E:\10.5-脚本"
before_path = root + r"\artifact_work\product-db-before-margin-cleanup-20261008.xlsx"
after_path = root + r"\shared-direction-database-us-working.xlsx"
before = openpyxl.load_workbook(before_path, data_only=False)
after = openpyxl.load_workbook(after_path, data_only=False)
cached = openpyxl.load_workbook(after_path, data_only=True)
deleted = {
    7: "B0GSMXCLTM", 8: "B0H6RSSB7N", 10: "B0H6JS3QW2",
    11: "B0GRGN63BQ", 14: "B0GYSJQBRH", 15: "B0H4TN6GSC",
    16: "B0GGHFWRGC", 107: "B0H7HX3RDP",
}
errors = []
for sheet_index in (0, 2):
    src, dst = before.worksheets[sheet_index], after.worksheets[sheet_index]
    for row in src.iter_rows():
        for cell in row:
            if cell.value != dst[cell.coordinate].value:
                errors.append(f"other sheet changed {sheet_index} {cell.coordinate}")
src, dst = before.worksheets[1], after.worksheets[1]
for row in range(1, 108):
    for col in range(1, 42):
        old, new = src.cell(row, col), dst.cell(row, col)
        if row in deleted and 1 <= col <= 41:
            if new.value is not None:
                errors.append(f"deleted row not empty {new.coordinate}")
        elif row in {9, 12, 13, 17} and col in {37, 40}:
            if not (isinstance(new.value, str) and new.value.startswith("=")):
                errors.append(f"repaired formula missing {new.coordinate}")
        elif old.value != new.value:
            errors.append(f"survivor changed {new.coordinate}")
asins = [dst.cell(row, 2).value for row in range(7, 108) if dst.cell(row, 2).value]
if len(asins) != 93 or len(set(asins)) != 93:
    errors.append("ASIN count/uniqueness")
if any(asin in asins for asin in deleted.values()):
    errors.append("deleted ASIN remains")
images = [(im.anchor._from.row + 1, im.anchor._from.col + 1) for im in dst._images]
if images != [(9, 7)]:
    errors.append(f"remaining images {images}")
cached_sheet = cached.worksheets[1]
formula_errors = [
    (cell.coordinate, cell.value)
    for row in cached_sheet.iter_rows(min_row=7, max_row=107, min_col=1, max_col=41)
    for cell in row if cell.data_type == "e"
]
print(json.dumps({
    "errorCount": len(errors), "errors": errors[:20],
    "remaining": len(asins), "unique": len(set(asins)),
    "images": images, "formulaErrors": formula_errors[:20],
    "formulaErrorCount": len(formula_errors),
    "validations": [str(x.sqref) for x in dst.data_validations.dataValidation],
    "conditionalFormats": [str(x) for x in dst.conditional_formatting],
    "productTable": [(name, dst.tables[name].ref) for name in dst.tables],
}, ensure_ascii=True))
if errors or formula_errors:
    raise SystemExit(1)
