import os
import re
import zipfile
from pathlib import Path
import openpyxl

workspace = Path(r"E:\10.5-脚本").resolve()
target = (workspace / "shared-direction-database-us-working.xlsx").resolve()
temporary = (workspace / "artifact_work" / "margin_cleanup_finalizing.xlsx").resolve()
backup = (workspace / "artifact_work" / "product-db-before-margin-cleanup-20261008.xlsx").resolve()
if not all(p.is_relative_to(workspace) for p in (target, temporary, backup)):
    raise RuntimeError("Workbook path escaped workspace")
if not backup.exists():
    raise RuntimeError("Recoverable backup is missing")
rows = (7, 8, 10, 11, 14, 15, 16, 107)
sheet_name = "xl/worksheets/sheet2.xml"
with zipfile.ZipFile(target) as source, zipfile.ZipFile(temporary, "w") as destination:
    for info in source.infolist():
        data = source.read(info.filename)
        if info.filename == sheet_name:
            xml = data.decode("utf-8")
            for row in rows:
                pattern = rf'<x:row r="{row}"(?:\s[^>]*)?>.*?</x:row>'
                xml, count = re.subn(pattern, "", xml, count=1, flags=re.DOTALL)
                if count != 1:
                    raise RuntimeError(f"Expected one row XML element for {row}, found {count}")
            data = xml.encode("utf-8")
        destination.writestr(info, data)
with zipfile.ZipFile(temporary) as z:
    if z.testzip() is not None:
        raise RuntimeError("Temporary workbook ZIP failed integrity check")
wb = openpyxl.load_workbook(temporary, data_only=False)
sheet = wb["产品库_ASIN模板"]
for row in rows:
    if any(sheet.cell(row, col).value is not None for col in range(1, 42)):
        raise RuntimeError(f"Deleted row {row} still contains a value")
asins = [sheet.cell(row, 2).value for row in range(7, 108) if sheet.cell(row, 2).value]
if len(asins) != 93 or len(set(asins)) != 93:
    raise RuntimeError("Unexpected ASIN count after cleanup")
if len(sheet._images) != 1 or sheet._images[0].anchor._from.row != 8:
    raise RuntimeError("Remaining product image changed")
os.replace(temporary, target)
print(f"Finalized {len(rows)} empty rows; retained {len(asins)} unique ASINs.")
