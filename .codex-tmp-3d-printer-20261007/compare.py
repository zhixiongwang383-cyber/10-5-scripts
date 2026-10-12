import json
from openpyxl import load_workbook

original = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', read_only=False, data_only=False)
updated = load_workbook(r'E:\10.5-脚本\.codex-tmp-3d-printer-20261007\updated.xlsx', read_only=False, data_only=False)
print('sheets', original.sheetnames, updated.sheetnames)
for left, right in zip(original.worksheets, updated.worksheets):
    changes = []
    for row in left:
        for cell in row:
            other = right[cell.coordinate]
            if cell.value != other.value:
                changes.append((cell.coordinate, str(cell.value)[:70], str(other.value)[:70]))
    print('sheet', left.title, 'shape', (left.max_row, left.max_column), (right.max_row, right.max_column), 'changes', len(changes), 'samples', json.dumps(changes[:8], ensure_ascii=True))
    print('tables', [(t.name, t.ref) for t in left.tables.values()], [(t.name, t.ref) for t in right.tables.values()])
    print('cf', len(left.conditional_formatting), len(right.conditional_formatting), 'merged', len(left.merged_cells.ranges), len(right.merged_cells.ranges))
for s in updated:
    for row in s:
        for c in row:
            if isinstance(c.value, str) and '3d printer accessories' in c.value.lower():
                print('key', s.title, c.coordinate, c.value[:120])
print('row501', json.dumps([updated.worksheets[0].cell(501, i).value for i in range(1, 12)], ensure_ascii=True, default=str))
original_cached = load_workbook(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx', read_only=False, data_only=True)
updated_cached = load_workbook(r'E:\10.5-脚本\.codex-tmp-3d-printer-20261007\updated.xlsx', read_only=False, data_only=True)
for left, right in zip(original_cached.worksheets, updated_cached.worksheets):
    cached_changes = []
    for row in left:
        for cell in row:
            other = right[cell.coordinate]
            if cell.value != other.value:
                cached_changes.append((cell.coordinate, str(cell.value)[:70], str(other.value)[:70]))
    print('cached', left.title, len(cached_changes), json.dumps(cached_changes[:12], ensure_ascii=True))
