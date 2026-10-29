import argparse, csv, json, re, unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = Path(__file__).resolve().parent
M = 'monthly_search_volume'
S = 'search_result_top3_pages_new_product_3m_count_share'
PAUSED = ('new_product_sales_share','p1_prices','p1_same_form_count','rating_competition','keyword_trends')

def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC',str(s or '')).lower()).strip()

def read(name):
    return json.loads((BASE/name).read_text(encoding='utf-8-sig'))

def rows(d):
    if isinstance(d,list): return d
    for key in ('records','groups','candidates','keywords'):
        if isinstance(d.get(key),list): return d[key]
    raise ValueError('No standardized records array')

def number(v):
    try:
        d=Decimal(str(v).replace(',',''))
        return d if d.is_finite() else None
    except (InvalidOperation,ValueError): return None

def gates(r):
    v,s=number(r.get(M)),number(r.get(S))
    if s is not None and not 0 <= s <= 100: s=None
    result={M:'pending' if v is None else ('pass' if v>1000 else 'fail'),S:'pending' if s is None else ('pass' if s>15 else 'fail')}
    why=[]
    for key,threshold in ((M,'1000'),(S,'15%')):
        if result[key]=='pending': why.append(key+'缺失/无效，待验证')
        elif result[key]=='fail': why.append(key+'='+str(r.get(key))+'未严格大于'+threshold)
    return result,'；'.join(why)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--groups',nargs='+',required=True)
    ap.add_argument('--sources',nargs='+',required=True)
    a=ap.parse_args()
    index=defaultdict(list)
    observations=[]
    for filename in a.sources:
        for source in rows(read(filename)):
            if not source.get('keyword'): continue
            r=dict(source); r['_source_file']=filename
            index[norm(r['keyword'])].append(r)
            observations.append(r)
    history=set(map(norm,read('history-index.json')['normalized_terms']))
    semantic={}
    for filename in ('root-audit.json','musical-audit.json'):
        if (BASE/filename).exists():
            for r in read(filename).get('keywords',[]):
                semantic[norm(r['keyword'])]=r
    overrides=read('final-overrides.json') if (BASE/'final-overrides.json').exists() else {}
    skip_keys={norm(k):v for k,v in overrides.get('skip_by_direction_key',{}).items()}
    word_overrides={norm(k):v for k,v in overrides.get('keyword_overrides',{}).items()}
    final=[]; seen={}; group_map={}; checks=[]; skipped_groups=[]
    for filename in a.groups:
        for original in rows(read(filename)):
            r=dict(original)
            key=norm(r.get('direction_key'))
            if not key or not r.get('keyword'): raise ValueError('Missing key/keyword: '+filename)
            if key in skip_keys:
                skipped_groups.append(skip_keys[key]); continue
            core=norm(r['keyword'])
            evidence=[x for x in index[core] if x.get(M)==r.get(M) and x.get(S)==r.get(S) and str(x.get('node_id'))==str(r.get('node_id')) and str(x.get('page'))==str(r.get('page'))]
            if not evidence: raise ValueError('Original metric/page evidence mismatch: '+r['keyword'])
            if r.get('query_date') and not any(x.get('query_date')==r['query_date'] for x in evidence):
                raise ValueError('Attributable time mismatch: '+r['keyword'])
            r['source_skill']='direction-selection V5.0'
            r['source']='direction-selection / Sorftime US category_keywords'
            r['rules_version']='5.0'
            r['metric_scope_note']='两项原指标仅属于该代表关键词；同义词各自指标独立保留，不相加，不重标整个形态。'
            gate,why=gates(r)
            status=str(r.get('admission_status',r.get('screening_status','REVIEW')))
            if status not in ('NOT_ELIGIBLE','NOT_QUALIFIED','REVIEW','EXCELLENT_CASE'): raise ValueError('Unexpected admission status: '+status)
            if status=='EXCELLENT_CASE' and not all(x=='pass' for x in gate.values()): raise ValueError('False numerical pass: '+core)
            if status=='REVIEW' and 'fail' in gate.values():
                status='NOT_QUALIFIED'; r['reason']=why+'；'+str(r.get('reason',''))
            r['admission_status']=status
            r['eligible_for_count']=status=='EXCELLENT_CASE' and all(x=='pass' for x in gate.values())
            r['database_status']='避雷' if status in ('NOT_QUALIFIED','NOT_ELIGIBLE') else '待复核'
            r['gate_results']={**gate,**{p:'not_run' for p in PAUSED}}
            r['candidate_id']=len(final)+1
            r['review_source_file']=filename
            if key in seen: raise ValueError('Cross-branch duplicate key: '+key)
            seen[key]=r
            for alias in [r['keyword']]+r.get('aliases',[]):
                alias_key=norm(alias)
                if alias_key in group_map and group_map[alias_key]['direction_key']!=key:
                    raise ValueError('Cross-branch synonym collision: '+alias_key)
                group_map[alias_key]=r
            final.append(r)
            checks.append({'keyword':r['keyword'],'source_file':evidence[0]['_source_file'],'original_metrics_and_page_match':True,'source_time_match':bool(r.get('query_date'))})
    (BASE/'final-records.json').write_text(json.dumps({'records':final},ensure_ascii=False,indent=2),encoding='utf-8')
    (BASE/'evidence-validation.json').write_text(json.dumps({'checked':len(checks),'checks':checks},ensure_ascii=False,indent=2),encoding='utf-8')
    fields=['keyword',M,S,'admission_status','reason','direction_key','node_id','page','query_date','source_time_basis','source_file']
    audit=[]
    for keyword,rr in sorted(index.items()):
        r=max(rr,key=lambda x:str(x.get('query_date') or ''))
        group=group_map.get(keyword)
        explicit=str(r.get('admission_status',r.get('screening_status',r.get('status',''))))
        gate,why=gates(r)
        if keyword in word_overrides: status,reason=word_overrides[keyword]['status'],word_overrides[keyword]['reason']
        elif keyword in history: status,reason='SKIP_HISTORY','命中本轮开始前已有核心词/标准调研；跳过'
        elif keyword in semantic and semantic[keyword].get('status'):
            status,reason=semantic[keyword]['status'],semantic[keyword].get('reason','')
        elif group:
            status,reason=group['admission_status'],group.get('reason','')
            if status=='NOT_QUALIFIED': reason=why or reason
        elif explicit and r.get('reason'): status,reason=explicit,r['reason']
        elif 'fail' in gate.values(): status,reason='NOT_QUALIFIED',why
        else: status,reason='REVIEW','未形成可确认的新具体方向，历史同义/品牌/形态见分支语义审计；不计目标'
        audit.append({'keyword':r['keyword'],M:r.get(M),S:r.get(S),'admission_status':status,'reason':reason,'direction_key':group['direction_key'] if group else '', 'node_id':r.get('node_id'),'page':r.get('page'),'query_date':r.get('query_date'),'source_time_basis':r.get('source_time_basis',''),'source_file':r['_source_file']})
    with (BASE/'queried-keywords-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(audit)
    with (BASE/'directions-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(final)
    (BASE/'queried-keywords.txt').write_text('\n'.join(x['keyword'] for x in audit)+'\n',encoding='utf-8')
    (BASE/'excluded-from-import.json').write_text(json.dumps(skipped_groups,ensure_ascii=False,indent=2),encoding='utf-8')
    counts=Counter(r['admission_status'] for r in final)
    summary={'direction_groups':len(final),'found':sum(r['eligible_for_count'] for r in final),'pending_verification':counts['REVIEW'],'numeric_failed':counts['NOT_QUALIFIED'],'excluded':counts['NOT_ELIGIBLE'],'historical_or_unclear_groups_not_imported':len(skipped_groups),'unresolved_duplicate_groups':sum(r['status']=='REVIEW_NO_NEW_ENTRY' for r in skipped_groups),'standardized_observations':len(observations),'unique_returned_keywords':len(audit),'source_files':a.sources,'group_files':a.groups,'counts_note':'方向计数按语义归并后的具体方向；返回关键词另作独立清单，不将别名当新增方向。'}
    (BASE/'assembly-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__': main()
