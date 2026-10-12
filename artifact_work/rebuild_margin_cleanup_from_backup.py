import os
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import openpyxl

root = Path(r"E:\10.5-脚本").resolve()
source = (root / "artifact_work" / "product-db-before-margin-cleanup-20261008.xlsx").resolve()
target = (root / "shared-direction-database-us-working.xlsx").resolve()
temporary = (root / "artifact_work" / "margin_cleanup_rebuilt.xlsx").resolve()
for path in (source, target, temporary):
    if not path.is_relative_to(root):
        raise RuntimeError("Path escaped workspace")
deleted_rows = {7, 8, 10, 11, 14, 15, 16, 107}
keep_image_row_zero_based = 8
wb = openpyxl.load_workbook(source, data_only=False)
ws = wb["产品库_ASIN模板"]
formulas = {}
for row in ws.iter_rows(min_row=7, max_row=107, min_col=1, max_col=41):
    for cell in row:
        if cell.data_type == "f" and cell.row not in deleted_rows:
            formulas[cell.coordinate] = cell.value
for row in (9, 12, 13, 17):
    formulas[f"AK{row}"] = (
        f'=IF(AND(ISNUMBER(AI{row}),ISNUMBER(Y{row}),ISNUMBER(Z{row})),'
        f'IF(Y{row}+Z{row}>0,AI{row}/(Y{row}+Z{row}),""),"")'
    )
    formulas[f"AN{row}"] = (
        f'=IF(AND(ISNUMBER(AG{row}),ISNUMBER(I{row}),ISNUMBER(AL{row}),'
        f'ISNUMBER(Y{row}),ISNUMBER(Z{row})),'
        f'IF(Y{row}+Z{row}>0,(AG{row}-I{row}*AL{row})/(Y{row}+Z{row}),""),"")'
    )
error_cells = {f"{col}{row}" for row in (9, 12, 13, 17) for col in ("AK", "AN")}

def replace_cell(match):
    text = match.group(0)
    address = match.group(1)
    formula = formulas.get(address)
    if formula is None:
        return text
    replacement = "<x:f>" + escape(formula[1:]) + "</x:f>"
    text, count = re.subn(r"<x:f(?:\s[^>]*)?>.*?</x:f>", replacement, text, count=1, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError(f"Formula cell missing f element: {address}")
    if address in error_cells:
        text = re.sub(r'(<x:c r="' + address + r'"[^>]*?) t="e"', r'\1 t="str"', text, count=1)
        text, count = re.subn(r"<x:v>.*?</x:v>", "<x:v></x:v>", text, count=1, flags=re.DOTALL)
        if count != 1:
            raise RuntimeError(f"Error cache missing for {address}")
    return text

def clean_sheet(data):
    xml = data.decode("utf-8")
    for row in deleted_rows:
        pattern = rf'<x:row r="{row}"(?:\s[^>]*)?>.*?</x:row>'
        xml, count = re.subn(pattern, "", xml, count=1, flags=re.DOTALL)
        if count != 1:
            raise RuntimeError(f"Expected one row element {row}, found {count}")
    xml = re.sub(
        r'<x:c r="([A-Z]+[0-9]+)"[^>]*>.*?</x:c>',
        replace_cell,
        xml,
        flags=re.DOTALL,
    )
    return xml.encode("utf-8")

def clean_drawing(data):
    xml = data.decode("utf-8")
    seen = []
    def anchor(match):
        text = match.group(0)
        row_match = re.search(r"<xdr:from>.*?<xdr:row>(\d+)</xdr:row>", text, re.DOTALL)
        if not row_match:
            raise RuntimeError("Image anchor missing row")
        row = int(row_match.group(1))
        seen.append(row)
        return text if row == keep_image_row_zero_based else ""
    xml = re.sub(r"<xdr:oneCellAnchor>.*?</xdr:oneCellAnchor>", anchor, xml, flags=re.DOTALL)
    if sorted(seen) != [6, 7, 8, 9, 10]:
        raise RuntimeError(f"Unexpected image anchor rows: {seen}")
    return xml.encode("utf-8")

with zipfile.ZipFile(source) as zsrc, zipfile.ZipFile(temporary, "w") as zout:
    for info in zsrc.infolist():
        data = zsrc.read(info.filename)
        if info.filename == "xl/worksheets/sheet2.xml":
            data = clean_sheet(data)
        elif info.filename == "xl/drawings/drawing1.xml":
            data = clean_drawing(data)
        zout.writestr(info, data)
with zipfile.ZipFile(temporary) as z:
    if z.testzip() is not None:
        raise RuntimeError("Rebuilt workbook ZIP failed integrity test")
test = openpyxl.load_workbook(temporary, data_only=False)
sheet = test["产品库_ASIN模板"]
if any(sheet.cell(r,c).value is not None for r in deleted_rows for c in range(1,42)):
    raise RuntimeError("Deleted product row still has content")
asins = [sheet.cell(r,2).value for r in range(7,108) if sheet.cell(r,2).value]
if len(asins) != 93 or len(set(asins)) != 93:
    raise RuntimeError("Unexpected ASIN count")
if len(sheet._images) != 1 or sheet._images[0].anchor._from.row != keep_image_row_zero_based:
    raise RuntimeError("Remaining product image changed")
if any(sheet[addr].value != formula for addr,formula in formulas.items()):
    raise RuntimeError("A surviving formula changed")
cached = openpyxl.load_workbook(temporary, data_only=True)["产品库_ASIN模板"]
if any(cell.data_type == "e" for row in cached.iter_rows(min_row=7,max_row=107,min_col=1,max_col=41) for cell in row):
    raise RuntimeError("Formula error cache remains")
os.replace(temporary, target)
print(f"Rebuilt cleanup from backup: {len(deleted_rows)} removed, {len(asins)} retained, {len(formulas)} formulas preserved.")
