from openpyxl import load_workbook

left = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', data_only=False)
right = load_workbook(r'E:\10.5-脚本\.codex-tmp-mjjl-20261008\updated.xlsx', data_only=False)
assert left.sheetnames == right.sheetnames
for a, b in zip(left.worksheets, right.worksheets):
    value_changes = []
    style_changes = []
    for row in a:
        for c in row:
            d = b[c.coordinate]
            if c.value != d.value:
                value_changes.append(c.coordinate)
            if c._style != d._style:
                style_changes.append(c.coordinate)
    assert not value_changes, (a.title, value_changes[:10])
    assert not style_changes, (a.title, style_changes[:10])
    assert [(t.name, t.ref) for t in a.tables.values()] == [(t.name, t.ref) for t in b.tables.values()]
    assert len(a.conditional_formatting) == len(b.conditional_formatting)
    assert list(a.merged_cells.ranges) == list(b.merged_cells.ranges)
    assert len(a.data_validations.dataValidation) == len(b.data_validations.dataValidation)
    print('PRESERVED', a.title.encode('unicode_escape').decode(), a.max_row, b.max_row, len(value_changes), len(style_changes))

sheet = right.worksheets[0]
assert sheet.max_row == 521
assert [sheet.cell(r, 1).value for r in range(502, 522)] == list(range(496, 516))
assert len({sheet.cell(r, 2).value for r in range(502, 522)}) == 20
assert all(sheet.cell(r, 9).value == '待复核' for r in range(502, 522))
print('NEW_ROWS', sheet['A502'].value, sheet['B502'].value, sheet['A521'].value, sheet['B521'].value)

cached_left = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', data_only=True)
cached_right = load_workbook(r'E:\10.5-脚本\.codex-tmp-mjjl-20261008\updated.xlsx', data_only=True)
for a, b in zip(cached_left.worksheets, cached_right.worksheets):
    changed = []
    for row in a:
        for c in row:
            d = b[c.coordinate]
            if c.value != d.value:
                changed.append((c.coordinate, c.value, d.value))
    print('CACHED_CHANGES', a.title.encode('unicode_escape').decode(), len(changed), changed[:2])
