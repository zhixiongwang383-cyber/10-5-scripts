import csv, json
from pathlib import Path

run = Path(__file__).parent
records = json.loads((run / 'final-records.json').read_text(encoding='utf-8'))
for i, r in enumerate(records, 1):
    r['candidate_id'] = i
    r['hard_gate_results'] = {
        'monthly_search_volume': 'pass',
        'search_result_top3_pages_new_product_3m_count_share': 'pass',
        'new_product_sales_share': 'not_run',
        'p1_price': 'not_run',
        'p1_same_form_count': 'not_run',
        'rating_competition': 'not_run',
        'trend': 'not_run',
    }

with (run / 'automation-candidates-20261028-run2.json').open('w', encoding='utf-8') as f:
    json.dump({'run_time': '2026-10-28T06:35:51+08:00', 'timezone': 'Asia/Shanghai',
               'source': 'Sorftime US category_tree + category_keywords pages 1-3',
               'hard_gates': {'monthly_search_volume': '>1000',
                              'search_result_top3_pages_new_product_3m_count_share': '>15%'},
               'paused_fields': 'new product sales share, P1, same-form, rating competition, trend = not_run',
               'records': records}, f, ensure_ascii=False, indent=2)

with (run / 'automation-candidates-20261028-run2.csv').open('w', newline='', encoding='utf-8-sig') as f:
    fields = ['candidate_id', 'keyword', 'direction_key', 'monthly_search_volume',
              'search_result_top3_pages_new_product_3m_count_share', 'node_id', 'page',
              'admission_status', 'reason']
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in records:
        w.writerow({k: r.get(k, '') for k in fields})

queried = [r['keyword'] for r in records]
queried += [
    'magnetic window cleaner', 'suncatcher puzzle', 'suncatcher kit', 'egg cooker',
    'microwave egg poacher', 'dog grooming table', 'turtle ramp', 'acorn picker upper',
    'pull behind aerator', 'foam cutter', 'air mattress repair patch kit',
    'rivet nut kit', 'rivet nuts', 'magnetic windshield cleaner tool',
    'wire straightener', 'popcorn pens', 'stretch food covers', 'disposable food covers',
    'bowl cozy', 'flower arranging grid', 'jumping spider enclosure',
    'wall climbing gecko', 'glasses repair kit', 'automatic dog ball launcher',
    'muzzle for small dog', 'catio outdoor cat enclosure', 'cat rolling playpen',
    'push lawn sweeper', 'food saver', 'beeswax bread bag', 'steam press',
    'floor scrubber machine', 'grommet tool kit', 'headliner fabric', 'bead roller',
    'an fitting tool', 'kinusaiga foam', 'poke art kits', 'christmas craft kits',
    'halloween crochet', 'kindle accessories', 'caydo knitting machine',
    'yarn holder spinner', 'fuel caddy', 'lock picks', 'copper wool for rodent control'
]
with (run / 'automation-queried-20261028-run2.txt').open('w', encoding='utf-8') as f:
    f.write('Run: 2026-10-28T06:35:51+08:00 Asia/Shanghai\n')
    f.write('Source: Sorftime US category_keywords; pages 1-3; no paused-field calls\n')
    f.write('保留/数值通过关键词（40）：\n')
    for k in queried[:40]:
        f.write(k + '\n')
    f.write('\n本轮实际返回但因历史/明显同义/季节/品牌/禁用而跳过的代表词：\n')
    for k in queried[40:]:
        f.write(k + '\n')

eligible = sum(r['admission_status'] == '规则筛选达标，待复核' for r in records)
pending = len(records) - eligible
result = {
    'run_time': '2026-10-28T06:35:51+08:00', 'timezone': 'Asia/Shanghai',
    'source': 'Sorftime US category_tree + category_keywords pages 1-3',
    'rules_version': '5.0', 'target': 40,
    'numeric_pass': len(records), 'found': eligible,
    'pending_verification': pending,
    'failed_or_excluded': '未将历史/明显同义、季节/品牌/禁用及数值失败词计入候选；代表词见 automation-queried-20261028-run2.txt',
    'imported_new': 40, 'database_written': True,
    'hard_gates': {'monthly_search_volume': '>1000', 'new_product_count_share': '>15%'},
    'paused_fields': 'not_run',
    'database_result': {'rows': [879, 918], 'serials': [873, 912],
                        'sha256_after': '34ca215ef9b4d3306a3256127c906d845df4f0fac134e48306cb18f7ce77d7'},
    'notes': '20条为两项数值通过且形态清晰的待复核方向；20条数值通过但涉及带电、食品接触、动物安全、化学材料或安全器材，列待验证。'
}
(run / 'automation-result-20261028-run2.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'eligible': eligible, 'pending': pending, 'imported': 40}, ensure_ascii=False))
