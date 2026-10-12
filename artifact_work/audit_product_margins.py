import json
import re
import openpyxl

path = r"E:\10.5-脚本\shared-direction-database-us-working.xlsx"
wb = openpyxl.load_workbook(path, data_only=False)
ws = wb["产品库_ASIN模板"]
rate = float(ws["D3"].value) / float(ws["B3"].value)
commission = float(ws["F3"].value)
reserve = float(ws["H3"].value)
rows = []
for row in range(7, ws.max_row + 1):
    asin = ws.cell(row, 2).value
    if not asin:
        continue
    price = ws.cell(row, 9).value
    fba = ws.cell(row, 27).value
    weight = ws.cell(row, 22).value
    dims = [ws.cell(row, col).value for col in (19, 20, 21)]
    vol = dims[0] * dims[1] * dims[2] / 6000 if all(isinstance(x, (int, float)) and x > 0 for x in dims) else None
    charge = max(weight, vol) if isinstance(weight, (int, float)) and weight > 0 and vol is not None else weight
    computed = (1 - fba / price - commission - reserve - charge * rate / price) if all(isinstance(x, (int, float)) and x > 0 for x in (price, fba, charge)) else None
    note = str(ws.cell(row, 14).value or "")
    match = re.search(r"(?:毛利(?:率)?|margin)[^0-9]{0,20}(\d+(?:\.\d+)?)%", note, re.I)
    rows.append({
        "row": row, "asin": asin, "name": ws.cell(row, 3).value,
        "status": ws.cell(row, 13).value, "price": price, "fba": fba,
        "weight": weight, "dims": dims, "computed": computed,
        "noteMargin": float(match.group(1))/100 if match else None,
        "note": note[:180], "source": str(ws.cell(row, 15).value or "")[:120],
        "quote": ws.cell(row, 17).value,
    })
print(json.dumps({
    "count": len(rows),
    "computed": sum(x["computed"] is not None for x in rows),
    "belowOrEqual40": [x for x in rows if x["computed"] is not None and x["computed"] <= 0.40],
    "missingComputed": [x for x in rows if x["computed"] is None],
    "oldRecords": rows[:11],
}, ensure_ascii=True))
