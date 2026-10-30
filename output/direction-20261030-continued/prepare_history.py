import json, csv, re, unicodedata, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'E:\10.5-脚本'); RUN=Path(__file__).resolve().parent
def norm(x): return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
terms=set(); sources=[]
fields={'keyword','core_keyword','original_keyword','source_keyword','search_keyword','direction_key','standard_key','standard_direction_key','chinese','cn','关键词','英文关键词','方向原词','标准方向键','中文翻译','中文方向'}
lists={'normalized_terms','keywords','queried_keywords','queried_terms','history_terms','aliases'}
def add(s):
    if isinstance(s,str) and 1<len(s)<240:
        terms.add(norm(s))
        if '|' in s:
            for z in s.split('|'): terms.add(norm(z))
def scan(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if k in fields: add(v)
            elif k in lists and isinstance(v,list):
                for z in v: add(z)
            elif isinstance(v,(dict,list)) and k not in {'raw','responses','products','calls','logs'}: scan(v)
    elif isinstance(x,list):
        for v in x:
            if isinstance(v,(dict,list)): scan(v)
for folder in (ROOT/'output',ROOT/'outputs',ROOT/'research-20261019'):
    if not folder.exists(): continue
    for p in folder.rglob('*'):
        if not p.is_file() or RUN in p.parents or 'node_modules' in p.parts: continue
        if p.suffix.lower()=='.json' and re.search(r'history-index|final-records|candidates|queried|non-importable|history.*skips|automation-report',p.name):
            try: scan(json.loads(p.read_text(encoding='utf-8-sig'))); sources.append(str(p))
            except (ValueError,OSError): pass
        elif p.suffix.lower()=='.csv' and re.search(r'queried|directions|candidates|non-importable',p.name):
            try:
                with p.open(encoding='utf-8-sig',newline='') as f:
                    for row in csv.DictReader(f): scan(row)
                sources.append(str(p))
            except (ValueError,OSError): pass
db=ROOT/'shared-direction-database-us-working.xlsx'
wb=openpyxl.load_workbook(db,read_only=True,data_only=False)
assert all(x in wb.sheetnames for x in ('共享查重数据库','产品库_ASIN模板'))
records=[]
for row_no,row in enumerate(wb['共享查重数据库'].iter_rows(min_row=7,values_only=True),7):
    if not row[1]: continue
    for z in row[1:4]: add(z)
    records.append({'row':row_no,'serial':row[0],'direction_key':row[1],'keyword':row[2],'chinese':row[3],'database_status':row[8]})
summary={'generated_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'database_records':len(records),'normalized_term_count':len(terms),'sheets':wb.sheetnames,'product_sheet_rows':wb['产品库_ASIN模板'].max_row,'source_files':len(sources),'sha256':hashlib.sha256(db.read_bytes()).hexdigest()}
wb.close()
(RUN/'history-index.json').write_text(json.dumps({'summary':summary,'normalized_terms':sorted(terms),'database_records':records,'source_files':sources},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
