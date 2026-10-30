import collections,csv,datetime as dt,json,re,sys,unicodedata
from decimal import Decimal,InvalidOperation
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
RUN=Path(__file__).resolve().parent
F='search_result_top3_pages_new_product_3m_count_share'
def norm(x): return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
def canon(x):
    words=re.sub('[^a-z0-9 ]',' ',norm(x)).split()
    return ' '.join(sorted(w[:-3]+'y' if len(w)>4 and w.endswith('ies') else w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith('ss') else w for w in words if w not in {'for','of','with','a','the','and'}))
def dump(name,obj): (RUN/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def number(x,share=False):
    try:
        if x is None or not re.fullmatch(r'\s*\d+(?:\.\d+)?\s*',str(x)): return None
        v=Decimal(str(x).strip())
        return v if v.is_finite() and (not share or 0<=v<=100) else None
    except InvalidOperation:return None
H=json.loads((RUN/'history-index.json').read_text(encoding='utf-8-sig'))
HT={norm(x) for x in H['normalized_terms']}
HC={canon(x):x for x in H['normalized_terms'] if canon(x)}
O=json.loads((RUN/'normalized-observations.json').read_text(encoding='utf-8'))
P=json.loads((RUN/'progress.json').read_text(encoding='utf-8'))
# Each entry maps a recognisable product phrase to one physical form. A class
# label alone never turns a brand, model, or vague buyer intent into a product.
RULES=[
 (r'car.*camera.*(?:protector|cover|shield|guard)|(?:rear|rearview|rear.view|back.?up).*camera.*(?:cover|shield|guard|protector)|(?:rain|hood).*back.?up camera','car camera rain shield','汽车摄像头防雨保护罩'),
 (r'camera umbrella|umbrella for camera','camera umbrella','摄影相机防雨伞'),
 (r'(?:camera|dslr).*(?:rain cover|waterproof cover)|(?:rain cover|waterproof cover).*camera','camera rain cover','相机防雨套'),
 (r'ring (?:camera|doorbell).*cover|security camera cover|outdoor camera cover','security camera weather cover','安防摄像头遮雨罩'),
 (r'osmo.*accessor|action.*accessor.*kit','action camera accessory kit','运动或手持相机配件套装'),
 (r'luna ultra telephoto lens','camera telephoto accessory lens','相机增距附件镜头'),
 (r'(?:\d+mm )?lens cap','camera lens cap','相机镜头盖'),
 (r'(?:^| )e.?ink display','e ink display','电子墨水显示屏'),
 (r'(?:digital|electronic).*(?:frame|album)|(?:frame|portaretrato|porta retrato).*digital','digital picture frame','数码相框'),
 (r'(?:picture|photo).*frame|(?:^| )picture frames?$','picture frame','实体相框'),
 (r'mini projector for tracing','tracing projector','描图投影仪'),
 (r'patio enclosure','patio enclosure curtain','庭院围合帘'),
 (r'curtains?|cortinas','window curtain','窗帘'),
 (r'window (?:cling|sticker|decal)','window cling','静电窗贴'),
 (r'(?:halloween|christmas|thanksgiving|ghost|bat).*sticker','decorative sticker','装饰贴纸'),
 (r'hanging bats','hanging bat decoration','悬挂蝙蝠装饰'),
 (r'trick or treat sign','trick or treat sign','万圣节讨糖标牌'),
 (r'(?:banner)','decorative banner','装饰横幅'),
 (r'garden flag (?:holder|stand)|mini flag (?:holder|stand)|flag stand','flag stand','旗帜支架'),
 (r'flag ?pole','flag pole','旗杆'),
 (r'\bflags?\b|banderas','flag','旗帜'),
 (r'scarecrow','scarecrow decoration','稻草人装饰'),
 (r'outside.*(?:air conditioner|ac unit|hvac).*cover|(?:air conditioner|ac unit|hvac).*cover','outdoor air conditioner cover','室外空调机保护罩'),
 (r'^ac unit$','air conditioner','空调机'),
 (r'privacy.*(?:screen|fence)|fence.*privacy|fence cover|balcony.*screen|patio.*screen','outdoor privacy screen','户外隐私遮挡网'),
 (r'(?:dog|pet).*fenc|fenc.*(?:dog|pet)','pet garden fence','庭院宠物围栏'),
 (r'dog (?:crates|crate)','dog crate','狗笼'),
 (r'dog gate','dog gate','宠物门栏'),
 (r'dog playpen','dog playpen','宠物活动围栏'),
 (r'no dig fence','no dig garden fence','免挖庭院围栏'),
 (r'chicken wire','chicken wire mesh','六角鸡网'),
 (r'picket fenc','picket fence','尖桩庭院围栏'),
 (r'pool fence','pool safety fence','泳池防护围栏'),
 (r'snow fence','snow fence','挡雪围栏'),
 (r'fenc','garden fence','庭院围栏'),
 (r'(?:garden|metal).*edging','landscape edging','园艺围边'),
 (r'artificial grass','artificial grass turf','人造草坪'),
 (r'fake ivy|^ivy$|grass wall|green wall decor','artificial ivy wall','仿真绿植墙'),
 (r'lattice panels','outdoor lattice panel','户外格栅板'),
 (r'flower wall','artificial flower wall','仿真花墙'),
 (r'cat.*christmas tree','cat resistant christmas tree','防猫圣诞树'),
 (r'acrylic yarn','acrylic yarn','腈纶毛线'),
 (r'mohair yarn','mohair yarn','马海毛毛线'),
 (r'cotton yarn','cotton yarn','棉线'),
 (r'chenille yarn','chenille yarn','雪尼尔毛线'),
 (r't.?shirt yarn|tshirt yarn','t shirt yarn','布条毛线'),
 (r'chunky yarn|thick yarn|bulky yarn|blanket yarn|baby yarn|thick and quick','bulky blanket yarn','粗号织毯毛线'),
 (r'worsted.*yarn','worsted yarn','中粗毛线'),
 (r'sock yarn','sock yarn','织袜毛线'),
 (r'crochet thread','crochet thread','钩编线'),
 (r'\byarn\b','knitting and crochet yarn','针织钩编毛线'),
 (r'^raffia$','raffia craft fiber','拉菲草手工材料'),
 (r'knit blanket','knitted blanket','针织毯'),
 (r'\bt.?shirt\b|\btshirt\b','t shirt garment','T恤服装'),
 (r'bracelets?','bracelet','手链'),
 (r'black poster board','black poster board','黑色展示海报板'),
 (r'foam paper','foam craft sheet','手工泡沫片'),
 (r'monitor.*(?:paper|document|clip)|(?:paper|document).*monitor|computer.*sticky|sticky.*computer|sticky.*screen','monitor document and note holder','显示器文件便签夹'),
 (r'trailer document holder','trailer document holder','拖车文件存放筒'),
 (r'clipboard.*stand|standing clipboard','standing clipboard','立式写字夹板'),
 (r'paper stand|document.*(?:stand|holder)|desk.*document|typing stand|copy ?holder|paper holder|stand for papers','desktop typing document stand','桌面打字文稿支架'),
 (r'yellow folder','document folder','文件夹'),
 (r'kick ?block','bass drum stopper','底鼓防滑挡块'),
 (r'drum (?:rug|carpet|mat)','drum rug','架子鼓防滑地毯'),
 (r'sound.*(?:rug|floor mat)','sound dampening floor mat','吸音地垫'),
 (r'white out|write out','correction pen','涂改笔'),
 (r'cub(?:icle|ical).*shade|desk shade for cubicle','cubicle light shade','办公隔间遮光罩'),
 (r'cub(?:icle|ical).*shel|shel.*cubicle','cubicle shelf','办公隔间挂架'),
 (r'cub(?:icle|ical).*(?:hook|hanger)|hook.*cubicle|push pin hook','cubicle hook','办公隔间挂钩'),
 (r'cub(?:icle|ical).*(?:clip|pin)|bulletin board clip','cubicle clip','办公隔间夹扣'),
 (r'cubicle picture frame','cubicle picture frame','办公隔间相框'),
 (r'cubicle (?:door|wall|desk)$|^cubicles?$|^office cubicle$','office cubicle panel','办公隔间隔板'),
 (r'cub(?:icle|ical).*organiz|cubicle storage','cubicle organizer','办公隔间收纳架'),
 (r'(?:on a call|do not disturb).*sign|busy flag','desk availability sign','桌面工作状态标牌'),
 (r'(?:battery|electric).*pencil sharpener','electric pencil sharpener','电动卷笔刀'),
 (r'(?:eye|lip|makeup).*sharpener|sharpener.*(?:lip|eye)','cosmetic pencil sharpener','化妆笔削笔器'),
 (r'sharpener|sharpner','pencil sharpener','卷笔刀'),
 (r'(?:jumbo|small) pencils|pencils for classroom','writing pencil','书写铅笔'),
 (r'cello.*string','cello string','大提琴琴弦'),
 (r'viola.*string','viola string','中提琴琴弦'),
 (r'violin.*string|(?:^| )e string violin','violin string','小提琴琴弦'),
 (r'violin.*bow.*hair','violin bow hair','小提琴弓毛'),
 (r'pinky holder.*violin','violin bow pinky support','小提琴弓小指辅助托'),
 (r'cello.*bow','cello bow','大提琴琴弓'),
 (r'viola.*bow','viola bow','中提琴琴弓'),
 (r'violin.*bow|[34]/4 violin bow','violin bow','小提琴琴弓'),
 (r'guitar bow','guitar bow','吉他琴弓'),
 (r'(?:rosen|resin|rosin).*violin|violin resin','violin rosin','小提琴松香'),
 (r'\bviolin\b|violen','violin instrument','小提琴'),
 (r'\bcello\b|cellos','cello instrument','大提琴'),
 (r'\bviola\b|violas','viola instrument','中提琴'),
 (r'drum ?stick.*holder','drumstick holder','鼓棒收纳架'),
 (r'chicken drumstick','chicken drumstick food','食用鸡腿'),
 (r'dandiya sticks','dandiya dance sticks','丹迪亚舞棍'),
 (r'electric drums|electronic drum set','electronic drum equipment','电子鼓设备'),
 (r'air drumstick|aeroband drumstick','air drumsticks','空气电子鼓棒'),
 (r'drum.*stick.*tape','drumstick grip tape','鼓棒防滑带'),
 (r'drumsticks?|drum sticks|snare sticks|rhythm sticks','drumstick','鼓棒'),
 (r'drum.*mallet','drum mallet','打击乐槌'),
 (r'bass drum beater','bass drum beater','底鼓鼓槌'),
 (r'drum ?head|drum head','drumhead','鼓皮'),
 (r'\bcongas\b','conga drum','康加鼓'),
 (r'womens.*(?:trimmer|shaver)|female shaver|bikini.*(?:trimmer|razor)|personal shaver.*women|personal shaver$','womens personal trimmer','女士身体修剪器'),
 (r'split end.*trimmer|split ends hair trimmer','split end hair trimmer','分叉发梢修剪器'),
 (r'electric.*razor|electric shaver|shavers? electric|afeitadora electrica|shaving machines','electric shaver','电动剃须刀'),
 (r'hair clippers?|clippers.*(?:men|hair)|barber clippers|hair trimmer|trimmers for men|mustache trimmer|face trimmer|facial hair trimmer|maquina.*(?:pelo)|cortadora de pelo|mens trimmers','hair clipper and trimmer','电动理发及修剪器'),
 (r'razor.*(?:case|cover)|travel.*razor holder|razor holder.*travel','travel razor case','旅行剃须刀保护套'),
 (r'(?:barber|clipper|hair.*stylist|hairdresser|shear|scissor).*(?:case|bag|backpack|bookbag|box)|malet[ai]n? .*barber|barber bookbag','barber tool carrying case','理发工具收纳包'),
 (r'clipper holder','hair clipper holder','理发器支架'),
 (r'portable barber station','portable barber workstation','便携理发工作台'),
 (r'small.*pouch.*purse|small clear pouch','small zipper pouch','小号拉链收纳袋'),
 (r'thinning shear.*dogs','pet thinning shears','宠物毛发打薄剪'),
 (r'thinning shear|thinning scissor|texturizing shear','hair thinning shears','理发打薄剪'),
 (r'mustache scissors|beard scissors','beard grooming scissors','胡须修剪剪刀'),
 (r'razor comb|hair razors for cutting','razor hair cutting comb','剃刀式理发梳'),
 (r'hair.*scissor|hair.*shear|scissor.*hair|shear.*hair|haircut scissors|barber scissor|barber shear|tijeras para cortar cabello','hair cutting shears','理发剪刀'),
 (r'grooming scissors|scissors for grooming','small grooming scissors','小号美容修剪剪刀'),
 (r'hair.*(?:kit|tools)|haircut kit|barber (?:kit|set)|shaving kit|mens grooming kit|mens shaving kit','hair cutting tool kit','理发工具套装'),
 (r'beard bib','beard trimming bib','修胡须接发围布'),
 (r'neck strips barber','barber neck strip','理发护颈纸'),
 (r'(?:bass )?clarinet stand','clarinet stand','单簧管支架'),
 (r'flute.*(?:piccolo )?stand','flute stand','长笛支架'),
 (r'piccolo stand','piccolo stand','短笛支架'),
 (r'oboe stand','oboe stand','双簧管支架'),
 (r'ocarina stand','ocarina stand','陶笛支架'),
 (r'bobby pin.*(?:holder|organiz)|magnetic bobby pin','bobby pin holder','发夹收纳座'),
 (r'paper ?clip.*(?:holder|dispens|organiz)|paper clip holder','paper clip holder','回形针收纳座'),
 (r'(?:strong|heavy duty|magnet).*clips|magnetic paper clip','magnetic clip','磁吸夹子'),
 (r'binder clip holder','binder clip holder','长尾夹收纳座'),
 (r'craft paper roll holder','craft paper roll holder','手工纸卷支架'),
 (r'sticky note.*(?:holder|dispens|organiz)|(?:post ?it|notepad|pop up note).*?(?:holder|dispens|organiz)|pen and sticky note holder|note holder','sticky note holder and dispenser','便签纸座及抽取盒'),
 (r'sticky notes?|post it notes for dispenser|post it dispenser notes|desk notes','sticky note paper','便签纸'),
 (r'bookmark pen holder','bookmark pen holder','书签笔套'),
 (r'gold pen holder|pencil holder|pen holder|pencil cup|pen organizer','pen holder','桌面笔筒'),
 (r'pencil case|pencil bag|pencil box|pen case','pencil case','文具笔袋'),
 (r'pencil grips?|apple pencil grip','pencil grip','握笔套'),
 (r'apple pencil case','stylus storage case','触控笔收纳盒'),
 (r'magnetic dry erase marker','magnetic dry erase marker','磁吸白板笔'),
 (r'badge reel accessories','badge reel accessory','证件易拉扣配件'),
 (r'makeup brush organizer','makeup brush organizer','化妆刷收纳架'),
 (r'art supply organizer','art supplies organizer','绘画工具收纳架'),
 (r'locker organizer','locker organizer','储物柜收纳架'),
 (r'gold pen|^pen$','writing pen','书写笔'),
 (r'loud bell|bell with handle|bell ringer|desk bells','service call bell','桌面服务铃'),
 (r'pocket protector','pocket protector','口袋护笔套'),
 (r'silver bars','silver bullion bar','银条'),
 (r'crystal (?:ball|sphere|globe)|glass ball|fake crystal ball','decorative crystal sphere','装饰水晶球'),
 (r'crystal paperweight|paper ?weights?','paperweight','镇纸'),
 (r'angel snow globe','angel snow globe','天使雪景球'),
 (r'desk magnifier','desktop magnifier','桌面放大镜'),
 (r'human heart model','anatomical heart model','心脏解剖模型'),
 (r'glass sculptures','glass sculpture','玻璃雕塑'),
 (r'crystal elephant','crystal elephant figurine','水晶大象摆件'),
 (r'(?:vot|ballot).*box','ballot box','投票箱'),
 (r'cash.*box|money.*(?:lock|drop).*box|locking cash box|pay here cash box','cash collection lock box','现金收款锁箱'),
 (r'donation.*(?:box|jar|bin)','donation collection box','捐款收集箱'),
 (r'key drop box','key drop box','钥匙投递箱'),
 (r'prayer box','prayer message box','祈祷留言盒'),
 (r'box with slot|acrylic money box|clear money box','collection slot box','投递收集盒'),
 (r'clear lock box|wall mounted lock box|small money box','small lock box','小型锁箱'),
 (r'wall grid panel','wall grid display panel','墙面网格展示板'),
 (r'costume','costume garment','装扮服装'),
 (r'clarinet.*ligature|alto sax ligature','woodwind ligature','木管乐器束圈'),
 (r'(?:sax|saxophone|bari|baritone).*harness','saxophone harness','萨克斯背带'),
 (r'(?:sax|saxophone|bari).*strap|strap for alto saxophone','saxophone neck strap','萨克斯挂带'),
 (r'clarinet.*strap','clarinet neck strap','单簧管挂带'),
 (r'bassoon seat strap','bassoon seat strap','巴松座椅固定带'),
 (r'trombone case strap','trombone case strap','长号箱背带'),
 (r'cymbal strap','cymbal strap','镲片手带'),
 (r'(?:baritone|bass) saxophone|^bari sax$|^saxaphone$','saxophone instrument','萨克斯管'),
 (r'stamp.*(?:dispenser|holder)|postage stamp dispenser','postage stamp dispenser','卷式邮票抽取盒'),
 (r'(?:forever|postage).*stamp|roll of stamps|stamp rolls|stamps roll','postage stamp','邮票'),
]
COMPILED=[(re.compile(rx),form,cn) for rx,form,cn in RULES]
def form_for(k):
    for rx,form,cn in COMPILED:
        if rx.search(k):return form,cn
    return None,None
def history_match(k):
    if norm(k) in HT:return norm(k)
    return HC.get(canon(k)) if canon(k) else None
seasonal=re.compile(r'halloween|christmas|thanksgiving|trick or treat|oktoberfest|veterans day|independence day|\bfall\b|\bsummer\b|\bwinter\b|snow fence|otono|scarecrow|pumpkin|hanging bats|ghost sticker')
phone=re.compile(r'\biphone\b|\bphone\b|smart ?watch|apple watch|galaxy watch')
custom=re.compile(r'\bcustom\b|personalized|monogram')
children=re.compile(r'\bkids?\b|\bchildren\b|\bgirls\b')
groups=collections.defaultdict(list);dispositions=[];unknown=[]
unique={}
for o in O:
    k=norm(o['keyword'])
    if k not in unique or o.get('query_time','')>=unique[k].get('query_time',''):unique[k]=o
for k,o in unique.items():
    form,cn=form_for(k)
    hm=history_match(k)
    if k=='flag football':form,cn=None,None
    if not form:
        reason='历史标准词/规范化近义命中：'+str(hm) if hm else '关键词未可靠指向具体产品形态；不以品牌、型号或宽泛意图编造方向键'
        status='HISTORY_SKIPPED' if hm else 'NON_IMPORTABLE'
        a={**o,'disposition':status,'reason':reason,'history_match':hm}
        dispositions.append(a)
        if not hm:unknown.append(a)
        continue
    # A holiday-specific form remains distinct and can never rescue the same
    # seasonal direction by removing its holiday wording.
    holiday=next((x for x in ('halloween','christmas','thanksgiving','oktoberfest','veterans day','independence day','fall','summer','winter') if re.search(r'\b'+x+r'\b',k)),None)
    group=(holiday+' ' if holiday else '')+form
    if custom.search(k):group='custom '+group
    if children.search(k):group='children '+group
    groups[group].append({**o,'form':form,'chinese':cn,'history_match':hm,'normalized_keyword':k})
records=[];history_groups=[]
for group,items in groups.items():
    hm=next((x['history_match'] for x in items if x['history_match']),None) or history_match(group)
    # Prefer the actual phrase naming the physical form; otherwise keep the
    # highest-search real source phrase. Never sum overlapping keyword metrics.
    representative=max(items,key=lambda x:(number(x['monthly_search_volume']) or Decimal(-1),x.get('query_time','')))
    aliases=sorted({x['keyword'] for x in items})
    if group=='air conditioner':hm=hm or 'ac unit为宽泛空调词，覆盖现有portable air conditioner/分体空调；缺少可证明不同新形态的证据'
    if hm:
        reason='同一产品形态的核心词/别名命中历史：'+str(hm)
        history_groups.append({'form':group,'aliases':aliases,'history_match':hm})
        for x in items:dispositions.append({**x,'disposition':'HISTORY_SKIPPED','reason':reason,'direction_group':group})
        continue
    r=dict(representative);r.pop('normalized_keyword',None);r.pop('history_match',None)
    volume=number(r['monthly_search_volume']);share=number(r[F],True)
    words=' / '.join(aliases);k=norm(words)
    gates={'monthly_search_volume':'pending' if volume is None else 'pass' if volume>3000 else 'fail',F:'pending' if share is None else 'pass' if share>12 else 'fail','new_product_sales_share':'not_run','p1_price':'not_run','p1_same_form':'not_run','competition':'not_run','trend':'not_run'}
    exclude=None
    if seasonal.search(k):exclude='明显季节、节日或年份限定用途；触发词见本方向原词/别名'
    elif custom.search(k):exclude='私人定制产品硬性禁用'
    elif phone.search(k):exclude='手机或智能手表相关配件硬性禁用'
    elif group.endswith(('t shirt garment','costume garment')):exclude='服装形态命中传统服装产品排除'
    elif children.search(k):exclude='明确儿童定位；年龄分级及所需安全资料未确认，按前置规则排除'
    elif group=='chicken drumstick food':exclude='食用肉类形态；食品分类、运输及相应资料未确认'
    review=None
    if group in {'womens personal trimmer','hair clipper and trimmer','split end hair trimmer','electric shaver','electronic drum equipment','air drumsticks','tracing projector','e ink display','air conditioner','digital picture frame'}:
        review='带电/电池、无线或加热/制冷等具体结构及对应资料未确认；仅有关键词层证据'
    elif group=='action camera accessory kit':review='型号配件套装的具体组件及手机/带电混合用途未返回，不能把宽泛套装视为已确认单一形态'
    elif group=='car camera rain shield':review='原关键词未明确保护膜/保护罩结构、适配安装位置及对成像视野的影响；同类词不替代原词的形态证据'
    elif group=='anatomical heart model':review='教学模型的年龄定位与是否涉及儿童或医疗用途未确认'
    elif group=='hair cutting tool kit':review='套装是否含电动理发器/电池及其具体组件未返回'
    if group=='e ink display':review='未明确是裸屏元件还是显示整机，供电、无线功能及对应产品资料未返回，不能认定形态和合规路径已确认'
    elif group=='womens personal trimmer':review='未返回是否电动/电池供电、充电结构及对应电池/电器资料；不能仅凭修剪器关键词确认可做形态'
    if exclude:status='NOT_ELIGIBLE';reason=exclude
    elif gates['monthly_search_volume']=='fail' or gates[F]=='fail':
        status='NOT_QUALIFIED';reason='；'.join((['monthly_search_volume='+str(r['monthly_search_volume'])+'，未严格大于3000'] if gates['monthly_search_volume']=='fail' else [])+([F+'='+str(r[F])+'，未严格大于12%'] if gates[F]=='fail' else []))
    elif volume is None or share is None:status='REVIEW';reason='必需原字段缺失、无效或越界，保持缺失状态'
    elif review:status='REVIEW';reason=review
    else:status='EXCELLENT_CASE — 规则筛选达标，待复核';reason='两项严格门槛>3000且>12%通过；当前关键词层证据未命中历史或明确排除，仍待复核'
    prefix={'halloween':'万圣节','christmas':'圣诞节','thanksgiving':'感恩节','fall':'秋季','summer':'夏季','winter':'冬季'}
    for en,zh in prefix.items():
        if group.startswith(en+' '):r['chinese']=zh+r['chinese'];break
    if group.startswith('custom '):r['chinese']='私人定制'+r['chinese']
    elif group.startswith('children '):r['chinese']='儿童用'+r['chinese']
    reason+='；指标仅属于保留的Sorftime原关键词，不相加、不重标为合并形态或其他别名的指标'
    r.update(direction_key=norm(r['keyword'])+' | '+group,aliases=aliases,alias_evidence=[{q:x[q] for q in ('keyword','monthly_search_volume',F,'node_id','page','query_time')} for x in items],source='Sorftime US category_keywords / direction-selection V5.0',source_skill='direction-selection V5.0（本轮用户阈值覆盖）',rules_version='5.0-user-override-3000-12',query_date=r['query_time'],database_status='避雷' if status.startswith('NOT_') else '待复核',admission_status=status,reason=reason,eligible_for_count=status.startswith('EXCELLENT_CASE'),gate_results=gates,include_in_database=True)
    records.append(r)
    for x in items:dispositions.append({**x,'disposition':status,'reason':reason,'direction_group':group,'direction_key':r['direction_key'],'representative_keyword':r['keyword']})
records.sort(key=lambda x:(not x['eligible_for_count'],x['admission_status'], -(number(x['monthly_search_volume']) or Decimal(-1)),x['direction_key']))
for i,r in enumerate(records,1):r['candidate_id']=i
dump('final-records.json',records);dump('keyword-dispositions.json',dispositions);dump('non-importable-keywords.json',unknown);dump('history-groups.json',history_groups)
def write_csv(name,rows,fields):
    with (RUN/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
write_csv('directions-and-reasons.csv',records,['candidate_id','keyword','chinese','direction_key','monthly_search_volume',F,'admission_status','database_status','reason','node_id','page','path','query_time'])
write_csv('queried-keywords-and-reasons.csv',dispositions,['keyword','monthly_search_volume',F,'disposition','reason','direction_group','direction_key','node_id','page','path','query_time'])
(RUN/'queried-keywords.txt').write_text('\n'.join(sorted(unique)),encoding='utf-8')
counts=collections.Counter(r['admission_status'] for r in records)
report={'status':'final_dedup_review_before_import','target':20,'found':sum(r['eligible_for_count'] for r in records),'pending_verification':counts['REVIEW'],'failed_numeric':counts['NOT_QUALIFIED'],'excluded':counts['NOT_ELIGIBLE'],'new_direction_records':len(records),'history_keyword_skips':sum(x['disposition']=='HISTORY_SKIPPED' for x in dispositions),'non_importable_keywords':len(unknown),'unique_queried_keywords':len(unique),'normalized_observations':len(O),'retained_source_pages':len(P['queried_pages']),'recorded_keyword_requests':P['keyword_calls'],'request_count_note':'含23页本地整理失败后的重获；中断批次可能有未保留请求，不声称是全部实际请求的精确总数','database_records_before':H['summary']['database_records'],'history_term_count':len(HT),'thresholds':{'monthly_search_volume':'>3000',F:'>12%'},'paused_fields':'not_run','source':'Sorftime US category_tree/category_keywords only','query_keyword_file':str(RUN/'queried-keywords-and-reasons.csv'),'scope':'已完成本轮选定家居、庭院、工业、办公、艺术手工及续查摄影/乐器/办公/理发工具节点的关键词第1—3页；局部抽样不代表全站穷尽','completed_review_at':dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()}
report['remaining']=20-report['found'];dump('automation-report.json',report)
print(json.dumps(report,ensure_ascii=False))
print('REVIEW/PASS:',json.dumps([{'keyword':r['keyword'],'form':r['form'],'status':r['admission_status'],'m':r['monthly_search_volume'],'s':r[F],'reason':r['reason']} for r in records if r['admission_status']=='REVIEW' or r['eligible_for_count']],ensure_ascii=False))
