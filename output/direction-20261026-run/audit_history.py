import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import unicodedata
from collections import defaultdict

import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(r'E:\10.5-脚本')
OUT = ROOT / 'output/direction-20261026-run'
OUT.mkdir(parents=True, exist_ok=True)
DB = ROOT / 'shared-direction-database-us-working.xlsx'


def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(s)).lower()).strip()


terms = defaultdict(lambda: {'sources': set(), 'forms': set(), 'chinese': set()})


def add(s, source, cn=None):
    if not isinstance(s, str) or not s.strip():
        return
    n = norm(s)
    if n in {'none', 'null', 'not_run'}:
        return
    terms[n]['sources'].add(source)
    terms[n]['forms'].add(s.strip())
    if isinstance(cn, str) and cn:
        terms[n]['chinese'].add(cn)
    if '|' in n:
        first = n.split('|', 1)[0].strip()
        if first:
            terms[first]['sources'].add(source)
            terms[first]['forms'].add(s.split('|', 1)[0].strip())
            if isinstance(cn, str) and cn:
                terms[first]['chinese'].add(cn)


workbook = openpyxl.load_workbook(DB, read_only=True, data_only=False)
sheet = workbook['共享查重数据库']
database_rows = []
for rn, row in enumerate(sheet.iter_rows(min_row=7, values_only=True), 7):
    if not row[1] and not row[2]:
        continue
    rec = dict(row=rn, serial=row[0], standard_key=row[1], keyword=row[2], chinese=row[3],
               source_script=row[6], status=row[8], conclusion=row[9], notes=row[10])
    database_rows.append(rec)
    add(row[1], f'workbook:共享查重数据库!B{rn}', row[3])
    add(row[2], f'workbook:共享查重数据库!C{rn}', row[3])
    add(row[3], f'workbook:共享查重数据库!D{rn}', row[3])

product = workbook['产品库_ASIN模板']
product_direction_rows = 0
for rn, row in enumerate(product.iter_rows(min_row=7, values_only=True), 7):
    if row[28] or row[29]:
        product_direction_rows += 1
        add(row[28], f'workbook:产品库_ASIN模板!AC{rn}')
        add(row[29], f'workbook:产品库_ASIN模板!AD{rn}')

keyword_fields = {'keyword', 'core_keyword', 'direction_key', 'standard_key', 'key',
                  '标准方向键', '方向原词', '关键词', '英文关键词', 'existing_keyword', 'existing_key'}
cn_fields = {'cn', 'chinese', '中文翻译', '中文方向'}
list_term_fields = {'aliases', 'seen_keywords', 'seen', 'queried_keywords', 'history_keys',
                    'qualified_keywords', 'overall_pass_keywords'}
source_files = []
errors = []


def walk(d, source, parent=None):
    if isinstance(d, dict):
        cn = next((d[x] for x in cn_fields if isinstance(d.get(x), str)), None)
        for k, v in d.items():
            if k in keyword_fields and isinstance(v, str):
                add(v, source, cn)
            if k in cn_fields and isinstance(v, str):
                add(v, source, v)
            if k in list_term_fields and isinstance(v, list):
                for x in v:
                    if isinstance(x, str):
                        add(x, source, cn)
            # One historical batch stores row arrays: keyword is first member.
            if k in {'eligible_rows', 'screened_noneligible_or_review'} and isinstance(v, list):
                for x in v:
                    if isinstance(x, list) and x:
                        add(x[0], source, x[1] if len(x) > 1 else None)
            walk(v, source, k)
    elif isinstance(d, list):
        for x in d:
            walk(x, source, parent)


for folder in ('output', 'outputs', 'research-20261019'):
    base = ROOT / folder
    if not base.exists():
        continue
    for path in sorted(base.rglob('*')):
        if OUT in path.parents or path.suffix.lower() not in {'.json', '.csv', '.md'}:
            continue
        source = str(path.relative_to(ROOT)).replace('\\', '/')
        try:
            if path.suffix.lower() == '.json':
                data = json.loads(path.read_text(encoding='utf-8-sig'))
                if path.name == 'history-keys.json' and isinstance(data, list):
                    for item in data:
                        add(item, source)
                else:
                    walk(data, source)
            elif path.suffix.lower() == '.csv':
                with path.open(encoding='utf-8-sig', newline='') as file:
                    for row in csv.DictReader(file):
                        walk(row, source)
            elif path.name == 'recent5d_direction_candidates_20261020.md':
                for line in path.read_text(encoding='utf-8-sig').splitlines():
                    cells = line.split('|')
                    if len(cells) > 4 and cells[1].isdigit():
                        add(cells[3], source)
            else:
                continue
            source_files.append(source)
        except Exception as exc:
            errors.append({'file': source, 'error': str(exc)})

explicit_synonym_groups = []
for folder in ('import-historical40-20261026', 'import-directions22-20261026'):
    path = ROOT / 'output' / folder / 'result.json'
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    for rec in data.get('records', []):
        aliases = rec.get('aliases', [])
        if len(aliases) > 1:
            explicit_synonym_groups.append({'keyword': rec['keyword'], 'aliases': aliases,
                                            'source': str(path.relative_to(ROOT)).replace('\\', '/')})

payload = {
    'created_at': dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(),
    'purpose': 'Read-only history deduplication; no market calls; not evidence of current qualification',
    'database': str(DB),
    'database_sha256': hashlib.sha256(DB.read_bytes()).hexdigest(),
    'sheets': [{'name': s.title, 'max_row': s.max_row, 'max_column': s.max_column} for s in workbook],
    'database_direction_count': len(database_rows),
    'product_direction_row_count': product_direction_rows,
    'database_rows': database_rows,
    'source_files': source_files,
    'source_file_count': len(source_files),
    'normalized_term_count': len(terms),
    'normalized_terms': sorted(terms),
    'term_details': {k: {f: sorted(v) for f, v in terms[k].items()} for k in sorted(terms)},
    'explicit_synonym_groups': explicit_synonym_groups,
    'notes': [
        'All historical statuses exclude re-query, including failures, pending, and unimported batches.',
        '10/26 prior 40-term batch targeted a now-missing migration workbook: terms remain researched history.',
        '10/26 09:49 had 38 queried terms; 22 candidates corrected to 9 new groups and 12 existing skips.',
        '10/25 original40 corrected to 9 new groups plus 17 merged aliases, 12 historical synonyms and 2 brand-only terms.',
        'Old field names or old pass/fail rules are historical context only; do not reuse their qualification.',
        'Chinese forms included for manual synonym review. Exact normalization is not comprehensive semantic deduplication.'
    ],
    'read_errors': errors
}
(OUT / 'history.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
print(json.dumps({k: payload[k] for k in ('database_direction_count', 'product_direction_row_count', 'source_file_count', 'normalized_term_count', 'explicit_synonym_groups', 'read_errors')}, ensure_ascii=False))
