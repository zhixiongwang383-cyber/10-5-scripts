import json
from pathlib import Path
run = Path(__file__).parent
key = 'mooncake mold | moon cake press mold'
reason = '明显节令/季节方向（月饼模具），按排除规则不计入可做方向；保留原始数值证据。'
for name in ('final-records.json', 'automation-candidates-20261028-run2.json'):
    p = run / name
    d = json.loads(p.read_text(encoding='utf-8'))
    rows = d if isinstance(d, list) else d.get('records', [])
    for r in rows:
        if r.get('direction_key') == key:
            r['admission_status'] = '排除'
            r['reason'] = reason
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
r = json.loads((run / 'automation-result-20261028-run2.json').read_text(encoding='utf-8'))
r['found'] = 20
r['pending_verification'] = 19
r['failed_or_excluded'] = 1
r['database_result']['sha256_after'] = '799a5a0a4cb3f8de4b38b2b73bc26a24c0200813040518545a4565f8629c7f7b'
r['notes'] = '20条形态清晰列规则筛选达标待复核；19条数值通过但涉及带电、食品接触、动物安全、化学材料或安全器材列待验证；1条月饼模具因明显节令/季节属性已标记避雷并不计入方向。'
(run / 'automation-result-20261028-run2.json').write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
print('audit updated')
