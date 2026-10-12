import collections
import json
import zipfile
import openpyxl

root = r"E:\10.5-脚本"
path = root + r"\shared-direction-database-us-working.xlsx"
data_path = root + r"\artifact_work\import_90_products_data.json"
with open(data_path, encoding="utf-8") as fh:
    products = json.load(fh)
wb = openpyxl.load_workbook(path, data_only=False)
ws = wb.worksheets[1]
cached = openpyxl.load_workbook(path, data_only=True).worksheets[1]
formula_cols = [12, 23, 24, 25, 26, *range(28, 42)]
errors = []
for index, product in enumerate(products):
    row = 18 + index
    asin = ws.cell(row, 2).value
    if asin != product["asin"]:
        errors.append(f"ASIN {row}: {asin} vs {product['asin']}")
    expected_dims = [float(part) for part in product["dimensions"].split("×")]
    actual_dims = [ws.cell(row, col).value for col in (19, 20, 21)]
    if any(abs(a-b) > 1e-8 for a, b in zip(expected_dims, actual_dims)):
        errors.append(f"dimensions {row}")
    if abs(ws.cell(row, 22).value - product["weight"]) > 1e-9:
        errors.append(f"weight {row}")
    if abs(ws.cell(row, 27).value - product["fba"]) > 1e-9:
        errors.append(f"FBA {row}")
    for col in formula_cols:
        if ws.cell(row, col).data_type != "f":
            errors.append(f"formula {row},{col}")
asins = [ws.cell(row, 2).value for row in range(7, 108)]
media = [name for name in zipfile.ZipFile(path).namelist() if name.startswith("xl/media/")]
summary = {
    "errors": errors[:20],
    "errorCount": len(errors),
    "totalAsins": len(asins),
    "uniqueAsins": len(set(asins)),
    "newRows": sum(bool(ws.cell(row, 2).value) for row in range(18, 108)),
    "status": dict(collections.Counter(ws.cell(row, 13).value for row in range(18, 108))),
    "images": len(ws._images),
    "media": len(media),
    "validations": [str(x.sqref) for x in ws.data_validations.dataValidation],
    "conditionalFormats": [str(x) for x in ws.conditional_formatting],
    "mainRows": wb.worksheets[0].max_row,
    "legacyRows": wb.worksheets[2].max_row,
    "cached57": {openpyxl.utils.get_column_letter(col):cached.cell(57,col).value for col in (23,24,26,28,29,30,34,35)},
}
print(json.dumps(summary, ensure_ascii=True))
if errors or len(asins) != len(set(asins)) or len(media) != 5:
    raise SystemExit(1)
