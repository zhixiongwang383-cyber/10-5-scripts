import json, sys, re, unicodedata
from pathlib import Path
from decimal import Decimal, InvalidOperation
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
P=Path(__file__).resolve().parent
H=json.loads((P/'history-index.json').read_text(encoding='utf-8'))
def norm(x): return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
hist=set(H['normalized_terms'])
rows=[]
for f in sorted(P.glob('observations*.json')): rows.extend(json.loads(f.read_text(encoding='utf-8')))
def num(x):
    try:
        d=Decimal(str(x).replace(',','').strip().rstrip('%'))
        return d if d.is_finite() else None
    except (InvalidOperation, ValueError):return None
items={}
for r in rows:
    k=norm(r['keyword'])
    if k not in items:items[k]=dict(r,sources=[])
    items[k]['sources'].append({key:r.get(key) for key in ('node_id','page','category_path','observed_at','query_date','timestamp_precision','source_time_note')})
stats=Counter(); hits=[];missing=[]
for k,r in items.items():
    m=num(r.get('monthly_search_volume')); s=num(r.get('search_result_top3_pages_new_product_3m_count_share'))
    if k in hist:status='history_exact'
    elif re.search(r'christmas|halloween|thanksgiving|easter|valentine|\bwinter\b|\bsummer\b|\bfall\b|\b202[6-9]\b|\b203\d\b',k):status='excluded_seasonal'
    elif m is None or s is None or not 0<=s<=100: status='missing';missing.append(r)
    elif m<=3000 or s<=12:status='numeric_fail'
    else:status='numeric_pass_needs_form_review';hits.append(r)
    stats[status]+=1;r['provisional_audit']=status
(P/'keyword-audit.json').write_text(json.dumps(list(items.values()),ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'observations':len(rows),'unique_keywords':len(items),'stats':stats,'new_numeric_hits':[{k:r[k] for k in ('keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page')} for r in hits],'missing':missing},ensure_ascii=False,indent=2))
