import json,sys,re,unicodedata,datetime as dt,hashlib
from pathlib import Path
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'E:\10.5-脚本'); RUN=Path(__file__).resolve().parent
base=ROOT/'output/direction-20261029-1652/history-index.json'
old=json.loads(base.read_text(encoding='utf-8-sig'))
def norm(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
terms=set(old['normalized_terms']); records=[];source_files=[]
fields={'keyword','core_keyword','original_keyword','source_keyword','search_keyword','direction_key','standard_key','standard_direction_key','chinese','cn','关键词','英文关键词','方向原词','标准方向键','中文翻译','中文方向'}
lists={'normalized_terms','keywords','queried_keywords','queried_terms','history_terms','aliases'}
def add(s):
 if isinstance(s,str) and 1<len(s)<221:
  terms.add(norm(s))
  if '|' in s:terms.add(norm(s.split('|',1)[0]))
def scan(x):
 if isinstance(x,dict):
  for k,v in x.items():
   if k in fields:add(v)
   elif k in lists and isinstance(v,list):
    for z in v:add(z)
   elif isinstance(v,(dict,list)) and k not in {'raw','responses','products','calls','logs'}:scan(v)
 elif isinstance(x,list):
  for v in x:
   if isinstance(v,(dict,list)):scan(v)
for folder in (ROOT/'output',ROOT/'outputs',ROOT/'research-20261019'):
 if not folder.exists():continue
 for p in folder.rglob('*.json'):
  if RUN in p.parents or 'node_modules' in p.parts or p==base:continue
  if not re.search(r'final-records|candidates|queried|non-importable|history.*skips|automation-report|normalized-observations|keyword-dispositions',p.name):continue
  try:scan(json.loads(p.read_text(encoding='utf-8-sig')));source_files.append(str(p))
  except (ValueError,OSError):pass
db=ROOT/'shared-direction-database-us-working.xlsx'
wb=openpyxl.load_workbook(db,read_only=True,data_only=False)
for name in ('共享查重数据库','产品库_ASIN模板'):
 if name not in wb.sheetnames:raise ValueError('Missing '+name)
ws=wb['共享查重数据库']; headers=[c.value for c in ws[6]]
for row in ws.iter_rows(min_row=7,values_only=True):
 if not row[1]:continue
 for s in row[1:4]:add(s)
 records.append({'row':row[0],'direction_key':row[1],'keyword':row[2],'chinese':row[3]})
product_headers=[c.value for c in wb['产品库_ASIN模板'][6]]
summary={'generated_at':dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(),'database_records':len(records),'normalized_term_count':len(terms),'sheets':wb.sheetnames,'headers':headers,'product_headers':product_headers,'sha256':hashlib.sha256(db.read_bytes()).hexdigest(),'base_history':str(base),'additional_files':len(source_files)}
wb.close()
value={'summary':summary,'normalized_terms':sorted(terms),'database_records':records,'additional_source_files':source_files}
(RUN/'history-index.json').write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,default=str))


