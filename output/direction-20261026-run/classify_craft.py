import json,re,unicodedata
from pathlib import Path
p=Path(__file__).parent
j=json.loads((p/'craft-office-checkpoint.json').read_text(encoding='utf-8'))
h=json.loads((p/'history.json').read_text(encoding='utf-8'))
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
hist=set(map(norm,h['normalized_terms']))
season=re.compile(r'\b(christmas|halloween|easter|thanksgiving|valentine|winter|summer|202[4-9])\b',re.I)
phone=re.compile(r'\b(phone|iphone|smartphone|smartwatch|apple watch|galaxy watch)\b',re.I)
custom=re.compile(r'\b(personalized|personalised|custom|monogram)\b',re.I)
child=re.compile(r'\b(kids|kid|children|child|baby|toddler)\b',re.I)
complex_form=re.compile(r'\b(resin|ink|glue|glaze|paint|spray|dye|powder|oil|cream|battery|wireless|bluetooth)\b',re.I)
recs=[];seen=set()
for r in j['records']:
    k=norm(r['keyword']);r['rules_version']='5.0';r['database_status']='待复核';r['direction_key']=k+' | '+k;r['eligible_for_count']=False
    r['gate_results']={'monthly_search_volume':'not_run','new_product_count_share':'not_run','sales_share':'not_run','price':'not_run','relevance':'not_run','competition':'not_run','trend':'not_run'}
    if k in seen:r.update(admission_status='DUPLICATE_IN_RUN',reason='本轮同核心词重复返回')
    elif k in hist:r.update(admission_status='HISTORY_SKIP',reason='历史标准键/核心关键词/别名已研究')
    elif season.search(k):r.update(admission_status='NOT_ELIGIBLE',reason='明显季节/节日/年份方向')
    elif phone.search(k):r.update(admission_status='NOT_ELIGIBLE',reason='手机/智能手表及相关配件硬性禁用')
    elif custom.search(k):r.update(admission_status='NOT_ELIGIBLE',reason='私人定制产品硬性禁用')
    elif child.search(k):r.update(admission_status='NOT_ELIGIBLE',reason='儿童/婴幼儿用品CPC等合规未确认')
    elif complex_form.search(k):r.update(admission_status='REVIEW',reason='成分/电气及运输合规分类待核实')
    else:
        try:v=float(r['monthly_search_volume']);valid_v=v>=0
        except (TypeError,ValueError):v=None;valid_v=False
        try:s=float(r['search_result_top3_pages_new_product_3m_count_share']);valid_s=0<=s<=100
        except (TypeError,ValueError):s=None;valid_s=False
        r['gate_results']['monthly_search_volume']='pass' if valid_v and v>1000 else ('fail' if valid_v else 'pending')
        r['gate_results']['new_product_count_share']='pass' if valid_s and s>15 else ('fail' if valid_s else 'pending')
        if valid_v and v<=1000:r.update(admission_status='NOT_QUALIFIED',reason='monthly_search_volume未严格大于1000')
        elif valid_s and s<=15:r.update(admission_status='NOT_QUALIFIED',reason='search_result_top3_pages_new_product_3m_count_share未严格大于15%')
        elif not valid_v or not valid_s:r.update(admission_status='REVIEW',reason='必需原字段缺失/无效，不补算')
        else:r.update(admission_status='REVIEW',reason='两项数值已达标，等待本轮具体形态和历史同义复核',numeric_pass=True)
    seen.add(k);recs.append(r)
out={**j,'records':recs,'summary':{}}
for r in recs:out['summary'][r['admission_status']]=out['summary'].get(r['admission_status'],0)+1
(p/'craft-office.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'summary':out['summary'],'numeric_candidates':[r for r in recs if r.get('numeric_pass')]},ensure_ascii=False))
