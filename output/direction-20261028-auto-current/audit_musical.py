import collections, datetime as dt, json, re, sys, unicodedata
from decimal import Decimal,InvalidOperation
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8');RUN=Path(r'E:\10.5-脚本\output\direction-20261028-auto-current');v=json.loads((RUN/'musical-standard-records.json').read_text(encoding='utf-8-sig'));raw=v['records'] if isinstance(v,dict) else v;hist=set(json.loads((RUN/'history-index.json').read_text(encoding='utf-8'))['normalized_terms'])
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(s or '')).lower()).strip()
def dec(s):
 try:
  n=Decimal(str(s));return n if n.is_finite() else None
 except (InvalidOperation,ValueError,TypeError):return None
families={
 'tambourine':('手鼓铃鼓',()),'foot tambourine':('脚踩铃鼓',()),'maracas':('沙槌',()),'guira':('刮瓜打击乐器',()),'tambora':('双面桶鼓',()),'shekere':('串珠葫芦沙锤',()),'percussion shaker':('摇奏打击乐器',()),
 'frame drum':('框鼓',()),'shamanic drum':('萨满鼓',()),'bodhran':('爱尔兰博德兰鼓',()),'bodhran tipper':('博德兰鼓棒',()),'dholak':('印度双面手鼓',()),'tabla':('塔布拉对鼓',()),'dhol':('印度双面大鼓',()),
 'cowbell':('牛铃',('cow bells for sporting events',)),'cowbell necklace':('牛铃项链',()),'sports cheering horn':('体育助威喇叭',()),'percussion bell kit':('打击乐钟铃套件',()),'agogo bells':('阿戈戈双铃',()),
 'cymbals':('镲片',('drum cymbals',)),'finger cymbals':('指镲',()),'tingsha bells':('碰铃',()),'traditional dance bells':('传统舞蹈铃铛',()),'hand chimes':('手持音条铃',()),
 'bongo drums':('邦戈鼓',()),'conga drum':('康加鼓',()),'musical spoons':('音乐勺',()),'vibraslap':('颤音打击器',()),'frog guiro':('木蛙刮奏乐器',()),'ghungroo bells':('舞蹈脚铃',()),'waterphone':('水琴',()),'damru':('小型双面鼓',()),'rainstick':('雨声棒',()),
 'rain drum':('雨鼓（具体构造待核）',()),'ocean drum':('海浪鼓',()),'percussion block':('打击乐响木/塑料响块',()),'darbuka':('中东杯鼓',()),'djembe':('非洲金杯鼓',()),'talking drum':('说话鼓',()),'percussion triangle':('三角铁',()),'timbales':('天巴鼓',()),'tom drum':('通鼓',()),'snare drum':('军鼓',('snare drum','marching snare drum'))}
reviews={'sports cheering horn':'助威喇叭未明确手动吹奏、气罐或电子结构；分类/材料待核','percussion bell kit':'钟铃套件具体乐器与构成未明确','rain drum':'雨鼓未明确水触发金属鼓或其他具体构造，不将其统计重标为海浪鼓','waterphone':'材质与水腔构造需后续复核'}
excludes={'cowbell necklace':'普通鞋服装饰配件，当前无差异化证据'}
def family(k,path):
 if re.search(r'\bkids?\b|\bbaby\b|\btoddler\b|ninos|autism',k):return None,'儿童/婴幼儿/自闭症感官用途，适龄及适用测试/安全文件未确认'
 if 'light up' in k or 'electronic' in k:return None,'带电乐器结构及所需电池/运输/电气文件未确认'
 if 'costume' in k:return None,'服装造型/传统服装方向排除'
 if k in ['water bongos','glass bongos']:return None,'跨乐器与吸烟器具等混合意图，不能确立乐器形态'
 if any(s in k for s in ['sound healing instruments','sound therapy instruments','sound bath','ocean sounds','sound wave']):return None,'声音/疗愈/音浴宽词，未建立具体乐器形态'
 if k in ['tambour','tambor','tambores','small drum','hand drum','hand drums','hand drums for adults','drums for adults','wooden drum','tap drums','folk & world hand drums','african drum','african drums','african drums for adults','￼drums','percussion instrument','percussion instruments','percussion','musical instruments','music instruments for adults','musical instruments for adults','instruments for adults','percussion instruments for adults','instrumentos de danza cristiana','weird instruments','unique instruments','tipper','green bell','copper cow','bell kit','niu kako cymbal gigging musicians','tings','sound drum','calming drum','water drum','sound therapy drum','meinl percussion','meinl sonic energy','marathon cheering items','football cheering items','red bells','big bell','more cowbell','cowbell weight','noise makers','noise makers for sporting events','noise makers bulk','football noise makers','loud noise makers','pink noise makers','noisemakers for sporting events','noise makers for football games','football game noise makers','football noise makers for sporting events']:return None,'宽泛乐器/品牌/声音/助威用语或混合形态，不能确立具体方向'
 if 'spoon' in k:return 'musical spoons',None
 if 'vibraslap' in k:return 'vibraslap',None
 if 'frog' in k:return 'frog guiro',None
 if 'ghungroo' in k:return 'ghungroo bells',None
 if 'waterphone' in k:return 'waterphone',None
 if k=='damru':return 'damru',None
 if 'rainstick' in k or 'rain stick' in k:return 'rainstick',None
 if 'agogo' in k:return 'agogo bells',None
 if 'bell kit for percussion'==k:return 'percussion bell kit',None
 if 'horn' in k:return 'sports cheering horn',None
 if 'necklace' in k or 'choker' in k:return 'cowbell necklace',None
 if 'cowbell' in k or 'cow bell' in k or 'campana instrumento' in k:return 'cowbell',None
 if 'cascabeles' in k:return 'traditional dance bells',None
 if 'tingsha' in k or 'healing bells'==k:return 'tingsha bells',None
 if 'finger cymbal' in k or k=='manjira':return 'finger cymbals',None
 if 'hand chimes'==k:return 'hand chimes',None
 if 'cymbal' in k:return 'cymbals',None
 if 'bongo' in k:return 'bongo drums',None
 if 'conga' in k or 'congo' in k:return 'conga drum',None
 if 'dholak' in k or k=='dholki':return 'dholak',None
 if k=='dhol':return 'dhol',None
 if 'tabla' in k:return 'tabla',None
 if 'darbuka' in k or 'doumbek'==k:return 'darbuka',None
 if 'djembe' in k:return 'djembe',None
 if 'talking drum'==k:return 'talking drum',None
 if k in ['triangle','triangles']:return None,'三角形宽词有多种非乐器意图，不能把其统计重标为三角铁'
 if 'triangle instrument' in k or 'triangle musical instrument' in k:return 'percussion triangle',None
 if 'timbal' in k:return 'timbales',None
 if 'tom drum'==k:return 'tom drum',None
 if 'tarolas' in k:return 'snare drum',None
 if 'jam block' in k or 'wood block' in k:return 'percussion block',None
 if 'rain drum' in k:return 'rain drum',None
 if 'ocean' in k or 'wave drum' in k:return 'ocean drum',None
 if 'bodhran tipper'==k:return 'bodhran tipper',None
 if 'bodhran' in k:return 'bodhran',None
 if 'shaman' in k or 'native american drum' in k or 'buffalo drum' in k:return 'shamanic drum',None
 if k=='frame drum':return 'frame drum',None
 if 'meditation drum'==k:return None,'冥想鼓宽词可能含钢舌鼓、框鼓等不同构造，不能直接归并'
 if 'maraca' in k:return 'maracas',None
 if 'guira' in k:return 'guira',None
 if k in ['tambora','tambora dominicana']:return 'tambora',None
 if k=='shekere':return 'shekere',None
 if k=='shaker percussion':return 'percussion shaker',None
 if k=='foot tambourine':return 'foot tambourine',None
 if any(s in k for s in ['tambour','tamborine','tamborin','taborines','pander','pandero']):return 'tambourine',None
 return None,'未明确具体乐器形态，保留审核记录，不建立方向'
by=collections.defaultdict(list)
for r in raw:by[norm(r['keyword'])].append(r)
audit=[];groups=collections.defaultdict(list)
for k,obs in by.items():
 r=max(obs,key=lambda r:(str(r.get('query_date') or ''),int(r.get('page') or 0)))
 vol=dec(r.get('monthly_search_volume'));share=dec(r.get('search_result_top3_pages_new_product_3m_count_share'));fail=[]
 if vol is not None and vol<=1000:fail.append('monthly_search_volume='+str(r['monthly_search_volume'])+'不严格大于1000')
 if share is not None and share<=15:fail.append('search_result_top3_pages_new_product_3m_count_share='+str(r['search_result_top3_pages_new_product_3m_count_share'])+'不严格大于15%')
 a={key:r.get(key) for key in ['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','query_date','path','source_time_basis','request_started_at']};a.update(observations=len(obs),group=None,history_match=None,eligible_for_count=False,numeric_status='pending' if vol is None or share is None else 'fail' if fail else 'pass',numeric_reason='；'.join(fail))
 if k in hist:a.update(status='HISTORY_SKIP',reason='历史关键词已研究，不论旧结论跳过',history_match=k,include_in_database=False)
 else:
  f,why=family(k,r.get('path',''));a['group']=f
  hit=next((h for h in families[f][1] if h in hist),None) if f else None
  if hit:a.update(status='HISTORY_SKIP',reason='与历史具体乐器形态明显同义',history_match=hit,include_in_database=False)
  elif not f:a.update(status='NOT_ELIGIBLE',reason=why,include_in_database=False)
  else:
   if f in excludes:a.update(status='NOT_ELIGIBLE',reason=excludes[f])
   elif fail:a.update(status='NOT_QUALIFIED',reason='；'.join(fail))
   elif f in reviews or a['numeric_status']=='pending':a.update(status='REVIEW',reason=reviews.get(f,'必需字段缺失/无效'))
   else:a.update(status='EXCELLENT_CASE — 规则筛选达标，待复核',reason='两个数值门槛通过且无排除命中',eligible_for_count=True)
   a['include_in_database']=bool(r.get('query_date'))
   if a['include_in_database']:groups[f].append((r,a))
 audit.append(a)
records=[]
for f,pairs in groups.items():
 r,a=max(pairs,key=lambda t:(dec(t[0].get('monthly_search_volume')) or Decimal('-1'),str(t[0].get('query_date'))));aliases=list(dict.fromkeys(o['keyword'] for o,b in pairs if norm(o['keyword'])!=norm(r['keyword'])));rec={k:r.get(k) for k in ['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','query_date','path','source_time_basis','request_started_at']}
 rec.update(direction_key=norm(r['keyword'])+' | '+f,chinese=families[f][0],aliases=aliases,rules_version='5.0',admission_status=a['status'],eligible_for_count=a['eligible_for_count'],database_status='避雷' if a['status'] in ['NOT_ELIGIBLE','NOT_QUALIFIED'] else '待复核',source_skill='direction-selection V5.0',source='Sorftime US category_keywords',source_page=f"category_keywords(node_id={r.get('node_id')},page={r.get('page')}); 同一关键词前三页近3个月新品数占比原字段",page_range='keyword metric scope: search_result_top3_pages; category keyword discovery pages1-3',reason=a['reason'],risk_notes=reviews.get(f),gate_results={**{k:'not_run' for k in ['new_product_sales','p1_price','relevance','competition','trend']},'monthly_search':'fail' if (dec(r.get('monthly_search_volume')) or 0)<=1000 else 'pass','new_product_count':'fail' if (dec(r.get('search_result_top3_pages_new_product_3m_count_share')) or 0)<=15 else 'pass'},metric_scope_note='代表原词指标不赋予别名，各词指标不相加',alias_observations=[{key:o.get(key) for key in ['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','query_date']} for o,b in pairs if norm(o['keyword'])!=norm(r['keyword'])])
 records.append(rec)
summary={'source_rows':len(raw),'unique_keywords':len(by),'history_term_count':len(hist),'audit_status_counts':dict(collections.Counter(a['status'] for a in audit)),'new_direction_groups':len(records),'new_group_status_counts':dict(collections.Counter(r['admission_status'] for r in records)),'found':sum(r['eligible_for_count'] for r in records),'pending_verification':sum(r['admission_status']=='REVIEW' for r in records),'failed_or_excluded_groups':sum(r['admission_status'] in ['NOT_QUALIFIED','NOT_ELIGIBLE'] for r in records),'database_written':False,'metrics_preserved':True}
(RUN/'musical-audited-records.json').write_text(json.dumps({'records':records},ensure_ascii=False,indent=2),encoding='utf-8');(RUN/'musical-audit.json').write_text(json.dumps({'summary':summary,'keywords':audit,'notes':['仅本轮真实标准观察；别名按具体乐器形态归并；各词两原指标与真实来源单独保留。','泛词、儿童、服装、带电或跨器具混合意图仅记录审核，不推造具体形态。']},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False));print('groups='+', '.join(r['keyword'] for r in records))
