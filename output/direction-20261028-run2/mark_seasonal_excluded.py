import re, zipfile, xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

db = Path(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx')
tmp = db.with_suffix('.seasonal-fix.tmp.xlsx')
NS = {'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main', 'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
with zipfile.ZipFile(db, 'r') as zin:
    names = zin.namelist()
    wb = ET.fromstring(zin.read('xl/workbook.xml'))
    rels = ET.fromstring(zin.read('xl/_rels/workbook.xml.rels'))
    sheet = next(x for x in wb.find('s:sheets', NS) if x.attrib['name'] == '共享查重数据库')
    rid = sheet.attrib['{' + NS['r'] + '}id']
    target = next(x.attrib['Target'] for x in rels if x.attrib['Id'] == rid)
    sheet_path = target.lstrip('/') if target.startswith('/') else 'xl/' + target
    sheet_path = sheet_path.replace('xl/xl/', 'xl/')
    xml = zin.read(sheet_path)
    row_rx = re.compile(rb'<row r="918".*?</row>', re.S)
    m = row_rx.search(xml)
    if not m:
        raise SystemExit('row 918 not found')
    row = m.group(0)
    def set_cell(row_bytes, col, value):
        rx = re.compile(rb'<c r="' + col.encode() + rb'918"([^>]*)>.*?</c>', re.S)
        hit = rx.search(row_bytes)
        if not hit:
            raise SystemExit(f'cell {col}918 not found')
        attrs = hit.group(1)
        repl = b'<c r="' + col.encode() + b'918"' + attrs + b'><is><t xml:space="preserve">' + escape(value).encode('utf-8') + b'</t></is></c>'
        return row_bytes[:hit.start()] + repl + row_bytes[hit.end():]
    row = set_cell(row, 'I', '避雷')
    row = set_cell(row, 'J', '明显节令/季节方向（月饼模具），按排除规则不计入可做方向；保留原始数值证据。')
    xml2 = xml[:m.start()] + row + xml[m.end():]
    with zipfile.ZipFile(tmp, 'w') as zout:
        zout.comment = zin.comment
        for info in zin.infolist():
            zout.writestr(info, xml2 if info.filename == sheet_path else zin.read(info.filename))
tmp.replace(db)
print('seasonal row marked excluded')
