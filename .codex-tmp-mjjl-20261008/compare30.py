from openpyxl import load_workbook

source = r'E:\10.5-脚本\shared-direction-database-us-working.xlsx'
candidate = r'E:\10.5-脚本\.codex-tmp-mjjl-20261008\updated30.xlsx'
a = load_workbook(source, data_only=False)
b = load_workbook(candidate, data_only=False)
assert a.sheetnames == b.sheetnames
for old, new in zip(a.worksheets, b.worksheets):
    values = []
    styles = []
    for row in old:
        for cell in row:
            other = new[cell.coordinate]
            if cell.value != other.value:
                values.append(cell.coordinate)
            if cell._style != other._style:
                styles.append(cell.coordinate)
    assert not values, (old.title, values[:10])
    assert not styles, (old.title, styles[:10])
    assert [(t.name, t.ref) for t in old.tables.values()] == [(t.name, t.ref) for t in new.tables.values()]
    assert len(old.conditional_formatting) == len(new.conditional_formatting)
    assert list(old.merged_cells.ranges) == list(new.merged_cells.ranges)
    assert len(old.data_validations.dataValidation) == len(new.data_validations.dataValidation)
    print('PRESERVED', old.title.encode('unicode_escape').decode(), old.max_row, new.max_row)

s = b.worksheets[0]
assert s.max_row == 551
assert [s.cell(r, 1).value for r in range(522, 552)] == list(range(516, 546))
assert len({s.cell(r, 2).value for r in range(522, 552)}) == 30
assert all(s.cell(r, 9).value == '待复核' for r in range(522, 552))
print('NEW_ROWS', s['A522'].value, s['B522'].value, s['A551'].value, s['B551'].value)

ca = load_workbook(source, data_only=True)
cb = load_workbook(candidate, data_only=True)
for old, new in zip(ca.worksheets, cb.worksheets):
    changed = []
    for row in old:
        for cell in row:
            if cell.value != new[cell.coordinate].value:
                changed.append(cell.coordinate)
    assert not changed, (old.title, changed[:10])
    print('CACHED_PRESERVED', old.title.encode('unicode_escape').decode())
