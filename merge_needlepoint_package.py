import re
import zipfile
from pathlib import Path

source = Path(r"E:\10.5-脚本\shared-direction-database-us-working.xlsx")
candidate = Path(r"E:\10.5-脚本\artifact_runtime\needlepoint_candidate.xlsx")
merged = Path(r"E:\10.5-脚本\artifact_runtime\needlepoint_merged.xlsx")
part = "xl/worksheets/sheet2.xml"

with zipfile.ZipFile(source) as src, zipfile.ZipFile(candidate) as cand:
    if src.testzip() is not None or cand.testzip() is not None:
        raise RuntimeError("invalid xlsx package")
    candidate_sheet2 = cand.read(part).decode("utf-8")
    rows = []
    for row in range(304, 314):
        match = re.search(rf'<[^>]*row[^>]*\br="{row}"[^>]*>.*?</[^>]*row>', candidate_sheet2, re.DOTALL)
        if not match:
            raise RuntimeError(f"missing candidate row {row}")
        rows.append(match.group(0).replace('<x:', '<').replace('</x:', '</'))
    source_sheet2 = src.read(part).decode("utf-8")
    marker = re.search(r'</[^:>]*:?sheetData>', source_sheet2)
    if not marker:
        raise RuntimeError('source sheetData marker missing')
    close_tag = marker.group(0)
    sheet2 = source_sheet2.replace(close_tag, ''.join(rows) + close_tag, 1)
    sheet2 = sheet2.replace('sqref="AL7:AL303"', 'sqref="AL7:AL313"').encode("utf-8")
    with zipfile.ZipFile(merged, "w", compression=zipfile.ZIP_DEFLATED) as out:
        for info in src.infolist():
            data = sheet2 if info.filename == part else src.read(info.filename)
            out.writestr(info, data)

with zipfile.ZipFile(merged) as check:
    if check.testzip() is not None:
        raise RuntimeError("merged package invalid")
    final = check.read(part).decode("utf-8")
    assert len(re.findall(r'<[^>]*row[^>]*\br="304"', final)) == 1
    assert len(re.findall(r'<[^>]*row[^>]*\br="313"', final)) == 1
print(merged)
