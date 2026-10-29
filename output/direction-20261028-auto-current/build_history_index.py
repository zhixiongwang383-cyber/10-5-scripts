"""Expand the pre-query history snapshot from existing standardized research only."""
import collections, csv, datetime as dt, json, re, sys, unicodedata
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'E:\10.5-脚本'); RUN=ROOT/'output'/'direction-20261028-auto-current'; INDEX=RUN/'history-index.json'
old=json.loads(INDEX.read_text(encoding='utf-8-sig'))
def norm(x): return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
BAD={'通过','待复核','避雷','不通过','待验证','not_run','pass','fail','pending','review','excellent_case','not_qualified','not_eligible','true','false','none','null','美国站','us','方向选品','利润选品','date','keyword','关键词','方向','标准方向键'}
def valid(x):
 s=norm(x)
 if not s or len(s)>220 or s in BAD or s.startswith(('http:','https:','file:','e:\\','c:\\','=_','sorftime ')):return False
 if re.fullmatch(r'[\d\s.,%+:\-/]+',s):return False
 if re.match(r'^\d{4}-\d{2}-\d{2}[t ]',s):return False
 if re.fullmatch(r'b0[a-z0-9]{8}',s):return False
 if s.endswith(('.xlsx','.json','.csv','.md','.py','.mjs','.png')):return False
 return True
KWS=('keyword','core_keyword','original_keyword','source_keyword','search_keyword','关键词','英文关键词','核心关键词','方向原词','方向','原关键词')
KEYS=('direction_key','standard_key','standard_direction_key','标准方向键')
CNS=('chinese','cn','中文翻译','中文方向','中文名称')
LISTS={'normalized_terms','terms','keywords','queried_keywords','queried_terms','history_terms','history_keys','standard_keys','aliases','方向词','已查询关键词','本轮已查询关键词'}
SKIP={'content','raw','raw_response','raw_responses','response','responses','tool_logs','logs','calls','products','product_details','asins','asin_list','term_details','market_response','keyword_raw'}
terms={norm(t) for t in old.get('normalized_terms',[]) if valid(t)}
records={}; sources=[]; errors=[]; scanned=0

def ingest(v,source,terms_here):
 def add(t):
  if isinstance(t,str) and valid(t):
   s=norm(t);terms.add(s);terms_here.add(s)
   if '|' in s:
    core=s.split('|',1)[0].strip()
    if valid(core):terms.add(core);terms_here.add(core)
 if isinstance(v,dict):
  kw=next((v[k] for k in KWS if isinstance(v.get(k),str) and v[k]),None)
  key=next((v[k] for k in KEYS if isinstance(v.get(k),str) and v[k]),None)
  cn=next((v[k] for k in CNS if isinstance(v.get(k),str) and v[k]),None)
  for t in (kw,key,cn):add(t)
  if kw or key:
   tup=(norm(key),norm(kw),norm(cn));r=records.setdefault(tup,{'direction_key':key,'keyword':kw,'chinese':cn,'source_files':set()});r['source_files'].add(source)
  for k,value in v.items():
   if k in SKIP:continue
   if k in LISTS and isinstance(value,list):
    for t in value:
     if isinstance(t,str):add(t)
     elif isinstance(t,(dict,list)):ingest(t,source,terms_here)
   elif isinstance(value,(dict,list)):ingest(value,source,terms_here)
 elif isinstance(v,list):
  # Top-level standalone history lists contain standardized direction terms.
  if v and all(isinstance(t,str) for t in v):
   for t in v:add(t)
  else:
   for item in v:
    if isinstance(item,(dict,list)):ingest(item,source,terms_here)

folders=[p for p in [ROOT/'output',ROOT/'outputs',*ROOT.glob('research-*'),ROOT/'Amazon_US_Selection_Migration_2026-10-05'] if p.is_dir()]
seen=set()
for folder in folders:
 for p in folder.rglob('*'):
  if not p.is_file() or p.suffix.lower() not in {'.json','.csv','.md','.txt'}:continue
  if RUN in p.parents or '.codex' in p.parts or 'node_modules' in p.parts or p in seen:continue
  seen.add(p)
  if re.search(r'raw|response|evidence|(?:^|[-_])asin|(?:^|[-_])tool[-_]log|(?:^|[-_])call[-_]log',p.name,re.I):continue
  if p.suffix.lower()=='.txt' and not re.search('queried|keywords|directions|方向|关键词',p.name,re.I):continue
  if p.suffix.lower()=='.md' and not re.search('direction|candidate|selection|research|方向|选品',p.name,re.I):continue
  terms_here=set();scanned+=1
  try:
   raw=p.read_text(encoding='utf-8-sig')
   if p.suffix.lower()=='.json':ingest(json.loads(raw),str(p),terms_here)
   elif p.suffix.lower()=='.csv':
    for r in csv.DictReader(raw.splitlines()):ingest(r,str(p),terms_here)
   elif p.suffix.lower()=='.md':
    columns=None
    for line in raw.splitlines():
     if not line.strip().startswith('|'):continue
     cells=[v.strip() for v in line.strip().strip('|').split('|')]
     if any(v in KWS+KEYS+CNS for v in cells):columns=cells;continue
     if columns and len(cells)>=len(columns) and not all(re.fullmatch(r'[-: ]*',v) for v in cells):ingest(dict(zip(columns,cells)),str(p),terms_here)
   else:
    for line in raw.splitlines():
     line=line.strip()
     if not line or line.startswith(('#','已查询','调用','节点','Sorftime','US')):continue
     # Keep only simple term lists; avoid prose summaries or numeric logs.
     if len(line)<=120 and not re.search(r'\b(?:node_id|page|count|query_time)\b|[{}\[\]]',line):ingest([line],str(p),terms_here)
  except (ValueError,OSError,UnicodeError) as exc:errors.append({'file':str(p),'error':str(exc)[:200]});continue
  if terms_here:sources.append({'file':str(p),'term_count':len(terms_here)})
research=[]
for r in records.values():
 r['source_files']=sorted(r['source_files']);research.append(r)
old['research_records']=research
old['research_sources']=sources
old['normalized_terms']=sorted(terms)
old['summary']['research_rows']=len(research)
old['summary']['normalized_term_count']=len(terms)
old['summary']['history_snapshot_at']=old['summary']['generated_at']
old['summary']['history_extended_at']=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
old['summary']['history_source_files']=len(sources)
old['summary']['history_scanned_files']=scanned
old['history_read_errors']=errors
old['history_scope_notes']=['All available previous standardized JSON/CSV research and direction-only tables/lists from output, outputs when present, research-* and migration historical result locations.','Current auto-current folder and skill instructions/templates excluded. Raw responses, evidence, ASIN/tool logs excluded.','Expanded history only serves deduplication; no old metrics are treated as current query evidence.','Original pre-query snapshot timestamp retained; no current-run market candidates are included.']
INDEX.write_text(json.dumps(old,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
print(json.dumps({'terms':len(terms),'research_records':len(research),'source_files':len(sources),'scanned_files':scanned,'read_errors':len(errors),'history_snapshot_at':old['summary']['history_snapshot_at'],'checks':{s:s in terms for s in ['oura ring 5 sizing kit','oura ring sizing kit','ring sizer','ringconn sizing kit','conversion shoe size chart','shoe size chart conversion','shoe conversion chart']}},ensure_ascii=False))
