from openpyxl import load_workbook

a = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', data_only=False)
b = load_workbook(r'E:\10.5-脚本\.codex-tmp-mjjl-20261008\corrected.xlsx', data_only=False)
assert a.sheetnames == b.sheetnames
changes = []
for left, right in zip(a.worksheets, b.worksheets):
    assert left.max_row == right.max_row
    assert [(t.name, t.ref) for t in left.tables.values()] == [(t.name, t.ref) for t in right.tables.values()]
    assert len(left.conditional_formatting) == len(right.conditional_formatting)
    assert list(left.merged_cells.ranges) == list(right.merged_cells.ranges)
    for row in left:
        for x in row:
            y = right[x.coordinate]
            if x.value != y.value:
                changes.append((left.title, x.coordinate))
            assert x._style == y._style, (left.title, x.coordinate)
assert {(x[1]) for x in changes} == {'B505', 'C505', 'D505', 'H505'}, changes
assert b.worksheets[0]['B505'].value == 'toilet seat hinge bolts'
assert b.worksheets[0]['B505'].value != a.worksheets[0]['B505'].value
print('EXPECTED_CHANGES', changes)

ac = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', data_only=True)
bc = load_workbook(r'E:\10.5-脚本\.codex-tmp-mjjl-20261008\corrected.xlsx', data_only=True)
unexpected = []
for left, right in zip(ac.worksheets, bc.worksheets):
    for row in left:
        for x in row:
            if x.value != right[x.coordinate].value and x.coordinate not in {'B505', 'C505', 'D505', 'H505'}:
                unexpected.append((left.title, x.coordinate))
assert not unexpected, unexpected[:10]
print('CACHED_UNEXPECTED', len(unexpected))
