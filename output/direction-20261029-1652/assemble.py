import json,re,csv,unicodedata,collections,datetime as dt
from decimal import Decimal,InvalidOperation
from pathlib import Path
import sys
sys.stdout.reconfigure(encoding='utf-8')
RUN=Path(__file__).resolve().parent
O=json.loads((RUN/'normalized-observations.json').read_text(encoding='utf-8'))
H=json.loads((RUN/'history-index.json').read_text(encoding='utf-8'))
P=json.loads((RUN/'progress.json').read_text(encoding='utf-8'))
F='search_result_top3_pages_new_product_3m_count_share'
def norm(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
def canon(x):
 a=re.sub('[^a-z0-9 ]',' ',norm(x)).split();a=[v for v in a if v not in {'for','of','with','a','the','and'}]
 return ' '.join(sorted(v[:-3]+'y' if len(v)>4 and v.endswith('ies') else v[:-1] if len(v)>3 and v.endswith('s') and not v.endswith('ss') else v for v in a))
HT={norm(t) for t in H['normalized_terms']}; HC={canon(t):t for t in H['normalized_terms'] if canon(t)}
def decimal(x,share=False):
 try:
  if x is None or not re.fullmatch(r'\s*[0-9]+(?:\.[0-9]+)?\s*',str(x)):return None
  v=Decimal(str(x).strip())
  return v if v.is_finite() and (not share or 0<=v<=100) else None
 except InvalidOperation:return None
def dump(name,v):(RUN/name).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
# Patterns describe identifiable source forms. No category-only guess is used for a brand or a broad intent word.
RULES=[
 (r'body.*(?:foot )?dryer|body and foot dryer','bathroom body dryer','浴室身体烘干机'),
 (r'bathroom.*(?:wall )?heater|wall mounted bathroom heater','bathroom wall heater','浴室壁挂加热器'),
 (r'heated? .*robe|heating robe|electric robe','heated bathrobe','加热浴袍'),
 (r'bathrobe','bathrobe garment','浴袍'),
 (r'heated shoes|heated slippers|warm shoes','heated footwear','加热鞋及拖鞋'),
 (r'towel.*warm|towel.*heat|towel.*steam|heated towel|hot towel|towel dryer|towel drying|calentador de toallas|towle warmer','towel warmer','毛巾加热器'),
 (r'blanket warmer|blanket warm|warmer blanket|warm blankets|clothes warmer','blanket warmer','毯子或衣物加热器'),
 (r'2packbag with vacuum','vacuum travel bag unclear configuration','真空旅行收纳袋（结构未核实）'),
 (r'family passport|passport.*family','family passport organizer','家庭多护照收纳夹'),
 (r'national park pass sleeve','national park pass protective sleeve','国家公园通行证保护套'),
 (r'(?:lab|cvd).*(?:diamond)|diamond.*lab','lab grown loose diamond','人工培育裸钻'),
 (r'hidden wallet|money belt|travel money belt|belt wallet|hidden pocket','concealed travel wallet','隐蔽式旅行钱包'),
 (r'neck wallet|passport pouch|passport bag','neck passport pouch','颈挂护照收纳袋'),
 (r'airtag.*passport|passport.*airtag','passport holder with tracker slot','带追踪器槽位的护照夹'),
 (r'passport|porta pasaporte','passport holder','护照夹及保护封套'),
 (r'travel document|birth certificate holder','travel document organizer','旅行证件收纳夹'),
 (r'fingerprint.*lock|fingerprint padlock','fingerprint padlock','指纹挂锁'),
 (r'gun.*lock|gun case lock','firearm safety lock','枪械安全锁'),
 (r'tsa|suitcase lock|luggage lock|candados para maletas','luggage lock','行李箱锁'),
 (r'zipper (?:clips|lock)','zipper security clip','拉链防盗扣'),
 (r'combination.*lock|combo lock|locks with code|pad locks with code|masterlock combination','combination padlock','密码挂锁'),
 (r'padlock|pad lock|locker lock|lock.*key|locks.*key|gym lock|candado|backpack lock|^lock$|^locks$','padlock','挂锁'),
 (r'heim joint','rod end bearing','杆端关节轴承'),
 (r'office chair.*(?:cylinder|piston|shock)|chair (?:cylinder|piston)|gas.*cylinder.*office chair','office chair gas lift cylinder','办公椅气压升降杆'),
 (r'cabinet strut|gas strut.*cabinet','cabinet gas strut','柜门气弹簧支撑杆'),
 (r'compression spring','compression spring','压缩弹簧'),
 (r'torsion spring','torsion spring','扭转弹簧'),
 (r'extension spring|tension spring|springs with hooks','extension spring','拉伸弹簧'),
 (r'constant force spring','constant force spring','恒力弹簧'),
 (r'flat spring steel|spring steel','spring steel strip','弹簧钢带'),
 (r'screen door spring|gate latch spring','screen door return spring','纱门复位弹簧'),
 (r'ar detent|ar takedown|ar rifle|buffer spring','firearm spring or pin','枪械弹簧及销件'),
 (r'bed springs for crafts|springs for crafts','craft spring','工艺用弹簧'),
 (r'key fob spring','key fob spring','钥匙遥控器弹簧'),
 (r'springs for 3d printing','3d printer spring','3D打印机弹簧'),
 (r'spring|resort[eo]','mechanical spring assortment','机械弹簧组合'),
 (r'shoe stretcher|shoe extender','shoe stretcher','撑鞋扩鞋器'),
 (r'shoe.*(?:horn)|shoehorn','shoehorn','鞋拔'),
 (r'boot hook|boot puller','boot puller hook','穿靴拉钩'),
 (r'toe protector|toe guard','boot toe protector','靴头防护盖'),
 (r'boot storage','boot storage organizer','长靴收纳容器'),
 (r'underwear organizer bag','travel underwear organizer bag','旅行内衣收纳袋'),
 (r'reusable shoe covers','reusable shoe cover','可重复使用鞋套'),
 (r'(?:shoe|boot|glove|wader|hat|cleat|sneaker).*(?:dryer|warm)|(?:dryer|drying).*(?:shoe|boot|glove)|peet dryer|secador.*zapato','shoe or boot dryer','鞋靴烘干器'),
 (r'(?:hockey|glove).*(?:drying|rack)','sports gear drying rack','运动装备晾晒架'),
 (r'shoe drying rack|dryer shoes holder|dryer shoe rack','shoe drying rack','鞋类晾晒架'),
 (r'(?:uv|ultraviolet|sanitizer).*shoe|shoe sanitizer','shoe sanitizing device','鞋类消毒设备'),
 (r'deodorizer|turflon|preservative|quick dip|uv light for shoes','chemical or antimicrobial product','化学护理或抗菌产品'),
 (r'(?:no tie|elastic).*(?:shoe|lace)|(?:shoe|lace).*(?:no tie|elastic)','no tie elastic shoelace','免系弹力鞋带'),
 (r'(?:shoe.?lace|shoe lace|shoe string|boot lace|lace shoe)','shoelace','鞋带'),
 (r'glow.*shoe lace','glow shoelace','发光鞋带'),
 (r'lace ribbon|chiffon ribbon|pink ribbon','fabric ribbon','布艺装饰织带'),
 (r'ring.*(?:siz|tight)','ring size adjuster','戒指调节器'),
 (r'pom pom clip','pom pom shoe clip','毛球鞋夹'),
 (r'croc toes','toe shaped shoe charm','脚趾造型鞋饰'),
 (r'tinker bell wings','character costume wings','角色装扮翅膀'),
 (r'wheel.*(?:luggage|samsonite|carry on)|(?:luggage|samsonite).*wheel','luggage replacement wheel','行李箱替换轮'),
 (r'car.?seat.*(?:dolly|roller)','child car seat travel trolley','儿童安全座椅旅行推车'),
 (r'backpack.*(?:trolley|cart|wheel|roller)|(?:trolley|cart|rolling|wheel|roller).*backpack|bag roller attachment|rolling attachment for backpack','backpack wheeled trolley attachment','背包加装拉杆轮架'),
 (r'trolley sleeve','backpack trolley sleeve','背包拉杆箱套带'),
 (r'luggage cart|luggage trolley|rolling luggage cart|^troll[e]?y$|^diablito$|hotel luggage cart','luggage trolley','行李搬运车'),
 (r'foldable trolly bag','folding wheeled shopping bag','折叠带轮购物袋'),
 (r'garment bag','garment travel bag','旅行衣物防护袋'),
 (r'luggage strap|suitcase strap|luggage identifiers','luggage identification strap','行李箱绑带或识别带'),
 (r'luggage cup holder','luggage cup holder','拉杆箱杯托'),
 (r'shoulder strap pad','bag shoulder strap pad','包袋肩带垫'),
 (r'purse strap|bag strap|straps for (?:purses|bags)|strap for crossbody','replacement bag strap','包袋替换肩带'),
 (r'bag handles','replacement bag handle','包袋替换提手'),
 (r'laptop harness','laptop carrying harness','笔记本电脑携带背带'),
 (r'backpack strap','replacement backpack strap','背包替换肩带'),
 (r'belt extender','belt extender','腰带延长扣'),
 (r'coin purse|coin wallet','coin purse','零钱包'),
 (r'neck wallet','neck wallet','颈挂钱包'),
 (r'travel wallet|wallet pouch|waterproof wallet|rfid pouch|kavu wallet|travelon wallet','travel wallet','旅行钱包'),
 (r'money (?:bag|pouch|holder|strap)|belt purse|hip pouch|anti pickpocket bag','travel money pouch','旅行钱袋'),
 (r'boot wallet|pocket bra|medias con bolsillos','wearable hidden money pocket','衣物隐藏钱袋'),
 (r'toiletry bag','toiletry bag','洗漱包'),
 (r'make.?up (?:bag|case)|cosmetic bag|caboodle','cosmetic bag or case','化妆收纳包盒'),
 (r'bible bag','bible carrying bag','圣经携带包'),
 (r'pencil case','pencil case','笔袋'),
 (r'gift bag|goodie bag','gift bag','礼品袋'),
 (r'snack bag','snack bag','零食袋'),
 (r'purse organizer','purse organizer insert','手提包内胆收纳袋'),
 (r'smell proof bag','odor proof bag','防气味收纳袋'),
 (r'smell proof (?:container|box)|stash box','odor proof storage box','防气味收纳盒'),
 (r'(?:vacuum|compression).*bag|bag.*vacuum|bolsas para guardar ropa al vacio','vacuum compression storage bag','真空压缩收纳袋'),
 (r'packing cube|packaging cube','travel packing cube','旅行收纳整理袋'),
 (r'diaper bag organizer','diaper bag organizer pouch','尿布包分装袋'),
 (r'jewelry.*(?:travel|case)|travel jewelry','travel jewelry case','旅行首饰盒'),
 (r'tech pouch','tech accessory pouch','数码配件收纳袋'),
 (r'hard shell zipper case','hard shell zipper case','硬壳拉链收纳盒'),
 (r'clear zipper pouch','clear zipper pouch','透明拉链袋'),
 (r'patio furniture cover','patio furniture cover','户外家具防护罩'),
 (r'hanging closet organizer|hanging closet|hanging clothes storage','hanging closet organizer','衣柜悬挂收纳器'),
 (r'clothes rack|clothing rack|closet racks|rolling closet|coat hanger rack','clothing display rack','衣物展示挂架'),
 (r'hanger storage','hanger storage organizer','衣架收纳器'),
 (r'sweatshirt organizer','sweatshirt closet organizer','卫衣衣柜收纳架'),
 (r'glasses? (?:holder|organizer|stand)|eyeglass storage|organizador de lentes|sunglass|meta glasses display','eyeglass display organizer','眼镜陈列收纳架'),
 (r'clear storage drawer','clear storage drawer','透明收纳抽屉'),
 (r'shower curtain','shower curtain set','浴帘及配套套装'),
 (r'bathroom rug set','bathroom rug set','浴室地垫套装'),
 (r'soap dispenser set','bathroom soap dispenser set','浴室皂液瓶套装'),
 (r'toothbrush holder','toothbrush holder','牙刷架'),
 (r'toilet plunger','toilet plunger and holder','马桶疏通器及底座'),
 (r'toilet (?:bowl scrubber|brush)','toilet brush','马桶刷'),
 (r'bathroom trash','bathroom waste bin','浴室垃圾桶'),
 (r'shower caddy|shower shelv','shower caddy shelf','淋浴置物架'),
 (r'bathroom.*(?:accessor|set)|accesorios para bano','bathroom accessory set','浴室配件套装'),
 (r'bathroom decor|decoraciones para banos','bathroom decorative item unclear','浴室装饰（具体形态未明）'),
 (r'restroom shelv|bathroom shelv','bathroom shelf','浴室置物架'),
 (r'(?:shower|ducha|regadera).*(?:head|filter|softener)|showerhead|filtro para ducha|duchas para shower','shower head or filter','淋浴花洒及过滤配件'),
 (r'shower head holder','shower head holder','花洒支架'),
 (r'shower hose','shower hose','淋浴软管'),
 (r'shower faucet','shower faucet','淋浴龙头'),
 (r'command|3m hooks|adhesive hook|sticky hook','adhesive hanging hook','粘贴挂钩'),
 (r'suction.*hook','suction cup hook','吸盘挂钩'),
 (r'wreath.*hanger|hanger.*wreath|garland hanger','wreath hanger','门饰花环挂钩'),
 (r'razor holder','shower razor holder','淋浴剃须刀架'),
 (r'towel (?:rack|holder|hook)|towel racks|towel hooks|hand towel holder','bathroom towel rack or hook','浴室毛巾架或挂钩'),
 (r'coat hook|hat hook|key hook|bathroom hook|^hooks?$|hooks for hanging','wall hanging hook','墙面挂钩'),
 (r'shower hook','shower hook','淋浴挂钩'),
 (r'cake (?:dowel|topper stick)|dowels.*cake|sticks.*cake|palitos|popotes para pasteles','cake support dowel','蛋糕支撑棒及插牌棒'),
 (r'acrylic plant stake','acrylic plant support stake','亚克力植物支撑棒'),
 (r'(?:fiberglass|glow).*rod','cable pulling rod','穿线棒'),
 (r'shower bar replacement|acrylic curtain rod','acrylic curtain rod','亚克力帘杆'),
 (r'glass rod|glass tubing','glass rod or tube','玻璃棒管'),
 (r'delrin','acetal plastic rod','聚甲醛塑料棒'),
 (r'acrylic.*(?:rod|stick|dowel)|clear.*dowel','acrylic rod','亚克力棒'),
 (r'dowel|plastic (?:rod|stick)|clear stick|bendable rod','plastic dowel or rod','塑料棒及销棒'),
 (r'floral.*(?:tube|pick)|flower.*(?:tube|water pick)|water picks for flowers','floral water tube','鲜花保水管'),
 (r'single rose sleeve','single rose sleeve','单支玫瑰包装套'),
 (r'poster tube','poster storage tube','海报收纳管'),
 (r'clear tube|plastic tube|tubes with|storage tube','plastic storage tube','塑料收纳管'),
 (r'styrene rod','styrene plastic rod','聚苯乙烯棒'),
 (r'square tubing','plastic square tubing','塑料方管'),
 (r'uhmw|hdpe strip|2x4 plastic lumber|solid plastic block|flat plastic strip|abs flat','engineering plastic bar','工程塑料条块'),
 (r'hinge.*(?:shim|spacer)','door hinge shim','门铰链垫片'),
 (r'toilet leveling shim','toilet leveling shim','马桶调平垫片'),
 (r'shim.*leveling','plastic leveling shim','塑料调平垫片'),
 (r'wall.*protect.*(?:film)|wall protector|electrostatic wall','wall protective sheet or film','墙面保护片膜'),
 (r'boat shrink wrap','boat shrink wrap film','船用热收缩膜'),
 (r'drop cloth|painters plastic|plastic.*painting','painting protection drop film','油漆施工遮蔽膜'),
 (r'plastic sheeting|plastic roll|roll.*plastic|polyethylene sheeting|sheet plastic|construction plastic','plastic sheeting roll','塑料薄膜卷材'),
 (r'parafilm','laboratory sealing film','实验室封口膜'),
 (r'polycarbonate|greenhouse panel','polycarbonate panel','聚碳酸酯板材'),
 (r'acrylic mirror','acrylic mirror sheet','亚克力镜面板'),
 (r'acrylic|plexi.?glass|plexi glass|acrilico|clear acrylic','acrylic sheet','亚克力板'),
 (r'abs.*sheet|abs plastic|^abs$','abs plastic sheet','ABS塑料板'),
 (r'hdpe.*(?:sheet|cutting)|^hdpe$','hdpe plastic sheet','HDPE塑料板'),
 (r'pvc sheet','pvc sheet','PVC塑料板'),
 (r'corrugated plastic|coroplast','corrugated plastic sheet','塑料中空板'),
 (r'acetate|transparency sheet','transparent acetate film','透明醋酸片材'),
 (r'moldable plastic|worbla','thermoplastic craft sheet','热塑性工艺片材'),
 (r'plastic sheet|clear plastic sheet|thin plastic sheet','plastic sheet unspecified resin','塑料片材（树脂未指定）'),
 (r'hat organizer|hat rack','hat display organizer','帽子陈列收纳架'),
 (r'trophy shelf','trophy display shelf','奖杯展示架'),
 (r'table displays for vendor events','vendor event tabletop display','摊位桌面展示架'),
 (r'chip organizer','snack bag display organizer','零食袋陈列架'),
]
RULES=[(re.compile(p,re.I),f,cn) for p,f,cn in RULES]
GEM={'ruby':'红宝石','opal':'欧泊','sapphire':'蓝宝石','emerald':'祖母绿','diamond':'天然钻石','moldavite':'捷克陨石','alexandrite':'变石','tanzanite':'坦桑石','blue topaz':'蓝色托帕石','moonstone':'月光石','turquoise':'绿松石','moissanite':'莫桑石','yag':'钇铝石榴石'}
SATURATED={'cosmetic bag or case','gift bag','toiletry bag','purse organizer insert','travel packing cube','vacuum compression storage bag','clothing display rack','hanging closet organizer','bathroom accessory set','bathroom waste bin','bathroom shelf','adhesive hanging hook','suction cup hook','wall hanging hook','shoelace','travel wallet','plastic storage tube','snack bag','eyeglass display organizer'}
SOFT={'bathroom body dryer':'浴室用带电烘干设备，具体电气结构、防水等级和适用合规资料未返回', 'bathroom wall heater':'浴室加热设备，安装方式、电气防水及适用合规资料未返回', 'vacuum travel bag unclear configuration':'原词含2packbag及vacuum，无法确认手动真空袋、配泵套装或具体结构，不推断电池属性'}
HISTORY_EQUIVALENTS={'shoe or boot dryer':['shoe dryer'],'clothing display rack':['clothes rack','garment rack'],'plastic leveling shim':['plastic shims for leveling'],'toilet leveling shim':['toilet shims'],'folding wheeled shopping bag':['foldable shopping bag with wheels'],'zipper security clip':['zipper clips anti theft'],'wall protective sheet or film':['wall protector'],'travel packing cube':['compression packing cubes'],'mechanical spring assortment':['spring kit']}
def form_for(k,cat):
 if re.search(r'bathroom decor|decoraciones para banos',k) and not re.search(r'accessor|set|curtain|rug|dispenser',k):return None,None
 if k in {'diamond naturals','soul gem','green makeup','proof wallet','carryproof wallet','carry proof wallet'}:return None,None
 for rx,f,cn in RULES:
  if rx.search(k):return f,cn
 if cat=='Loose Gemstones':
  for word,cn in GEM.items():
   if word in k:return word+' loose gemstone',cn+'裸石'
  if re.search('cabochon',k):return 'cabochon gemstone','弧面宝石'
  if re.search('gemstone|gem stone|uncut gem|raw gem',k):return 'loose gemstone assortment','散装宝石材料'
  if re.search('craft gem|diamonds for crafts|nail stones|soul gem',k):return 'decorative craft gem','装饰工艺仿宝石'
  if re.search('rocks for tumbling|polished stone|raw crystal|stone.*jewelry',k):return 'decorative craft stone','工艺装饰石料'
 return None,None
def preexclude(k,f):
 if re.search(r'\b(?:christmas|halloween|grinch|autumn|fall bathroom|winter|summer|ski boot|snow|dated|202[4-9])\b',k):return '明显季节、节日或年份限定用途：'+k
 if re.search(r'personalized|custom.*(?:name|size)|cut to size',k):return '私人定制尺寸或个性化产品：'+k
 if re.search(r'\b(?:iphone|smartphone|cellphone|apple watch|smartwatch|phone case)\b',k):return '手机/智能手表及相关配件硬性禁用：'+k
 if f in {'heated bathrobe','bathrobe garment','heated footwear'} or re.search(r'\b(?:jeans|red shoes|converse shoes|hunting boot|lace flats|lace boots)\b',k):return '传统服装或鞋履产品硬性禁用：'+k
 if re.search(r'kids|children|child car seat|diaper|tinker bell',k) or f in {'child car seat travel trolley','character costume wings'}:return '儿童用品或儿童安全相关形态，年龄定位/CPC及安全资料未确认'
 if f in {'chemical or antimicrobial product','shoe sanitizing device','firearm spring or pin','firearm safety lock'}:return '复杂合规形态，成分/抗菌声明或相关准入和运输资料未确认：'+f
 if f in SATURATED:return '普通同质化基础收纳、挂架或配件形态，当前返回未提供明确差异化证据'
 return None
def numerical(d):
 m=decimal(d.get('monthly_search_volume'));s=decimal(d.get(F),True)
 g={'monthly_search_volume':'pending' if m is None else 'pass' if m>1000 else 'fail','new_product_count_share':'pending' if s is None else 'pass' if s>15 else 'fail'}
 why=[]
 if m is None:why.append('monthly_search_volume缺失或无效')
 elif m<=1000:why.append('monthly_search_volume='+str(d['monthly_search_volume'])+'，未严格大于1000')
 if s is None:why.append(F+'缺失或无效')
 elif s<=15:why.append(F+'='+str(d[F])+'，未严格大于15%')
 return g,why
unique=collections.OrderedDict()
for d in O:unique.setdefault(norm(d['keyword']),[]).append(d)
audit=[];groups=collections.defaultdict(list);unresolved=[];skip_terms=[]
for k,observations in unique.items():
 d=dict(max(observations,key=lambda x:x['query_time']));d['source_locations']=[{'node_id':x['node_id'],'page':x['page'],'path':x['path'],'query_time':x['query_time'],'monthly_search_volume':x['monthly_search_volume'],F:x[F]} for x in observations]
 d['metric_conflict']=len({(str(x.get('monthly_search_volume')),str(x.get(F))) for x in observations})>1
 f,cn=form_for(k,d['category']);g,why=numerical(d)
 match=k if k in HT else HC.get(canon(k))
 if not match and f=='towel warmer':match='hot towel warmer'
 if not match and f=='concealed travel wallet':match='money belt for travel（隐蔽旅行钱包存在近义重叠，未确认独立形态）'
 if not match and f=='shoe stretcher':match='shoe stretcher'
 if not match:
  match=next((s for s in HISTORY_EQUIVALENTS.get(f,[]) if s in HT),None)
 # A known equivalent keyword or material form from historical research is sufficient to skip.
 if not match and f and (norm(f) in HT or canon(f) in HC):match=norm(f) if norm(f) in HT else HC[canon(f)]
 d.update(form=f,chinese=cn,gate_results=g)
 if match:
  d.update(disposition='历史/明显同义跳过',reason='命中历史方向或词形：'+match,history_match=match);skip_terms.append(d)
 elif not f:
  d.update(disposition='不可导入',reason='原词为品牌、宽泛意图或无法可靠确认具体产品形态；不猜造标准方向键');unresolved.append(d)
 else:
  ex=preexclude(k,f)
  if ex:d.update(admission_status='NOT_ELIGIBLE',reason=ex)
  elif 'fail' in g.values():d.update(admission_status='NOT_QUALIFIED',reason='；'.join(why))
  elif 'pending' in g.values():d.update(admission_status='REVIEW',reason='；'.join(why))
  elif d['metric_conflict']:d.update(admission_status='REVIEW',reason='同一关键词不同来源页的两项原指标冲突，不能选择性认定通过')
  elif f in SOFT:d.update(admission_status='REVIEW',reason=SOFT[f])
  else:d.update(admission_status='EXCELLENT_CASE',reason='两项严格硬门槛均通过；规则筛选达标，待复核')
  d['disposition']=d['admission_status'];groups[f].append(d)
 audit.append(d)
records=[]
rank={'EXCELLENT_CASE':0,'REVIEW':1,'NOT_QUALIFIED':2,'NOT_ELIGIBLE':3}
for f,ds in groups.items():
 # Select a real eligible core keyword for this form; never add search volumes or transfer its share to another term.
 # Within one keyword, the latest actual response is retained above. Aliases keep all original metrics in the audit.
 timed=[x for x in ds if x.get('request_started_at')]
 if not timed:
  for x in ds:x['disposition']='不可导入';x['reason']='未单独记录实际请求时刻，只有结果归档时间；保留观察但不写入数据库';unresolved.append(x)
  continue
 d=min(timed,key=lambda x:(rank[x['admission_status']],-(decimal(x['monthly_search_volume']) or Decimal(-1)),x['keyword']))
 rec=dict(d);rec['direction_key']=norm(d['keyword'])+' | '+f
 rec['aliases']=sorted({x['keyword'] for x in ds});rec['rules_version']='5.0';rec['eligible_for_count']=d['admission_status']=='EXCELLENT_CASE'
 rec['source']='direction-selection V5.0 / Sorftime US category_keywords';rec['source_skill']='direction-selection V5.0'
 rec['database_status']='待复核' if d['admission_status'] in {'EXCELLENT_CASE','REVIEW'} else '避雷'
 rec['gate_results'].update({x:'not_run' for x in ['new_product_sales_share','p1_price','relevance','competition','recent_growth','annual_growth','growth_persistence']})
 rec['page_range']='1–3（类目关键词发现分页；原指标自身为同一关键词搜索结果前三页统计）'
 rec['reason']+='；指标仅属于原关键词'+d['keyword']+'，未移用为合并别名或子形态的指标'
 rec['candidate_id']=len(records)+1
 rec['alias_evidence']=[{x:v.get(x) for x in ['keyword','monthly_search_volume',F,'node_id','page','query_time','admission_status','reason']} for v in ds]
 records.append(rec)
 for x in ds:x['merged_direction_key']=rec['direction_key'];x['group_source_keyword']=rec['keyword']
records.sort(key=lambda x:(rank[x['admission_status']],-(decimal(x['monthly_search_volume']) or Decimal(-1)),x['direction_key']))
for i,r in enumerate(records,1):r['candidate_id']=i
dump('final-records.json',records);dump('non-importable-keywords.json',unresolved)
dump('keyword-dispositions.json',audit)
def csvout(name,rows,cols):
 with (RUN/name).open('w',encoding='utf-8-sig',newline='') as out:
  w=csv.DictWriter(out,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
cols=['keyword','chinese','monthly_search_volume',F,'disposition','reason','merged_direction_key','group_source_keyword','node_id','page','path','query_time','metric_conflict']
csvout('queried-keywords-and-reasons.csv',audit,cols)
csvout('directions-and-reasons.csv',records,['candidate_id','keyword','chinese','direction_key','monthly_search_volume',F,'admission_status','database_status','reason','node_id','page','query_time'])
(RUN/'queried-keywords.txt').write_text('\n'.join(x['keyword'] for x in audit)+'\n',encoding='utf-8')
counts=collections.Counter(r['admission_status'] for r in records)
report={'run_time':dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(),'rules_version':'5.0','marketplace':'US','seed':P['seed'],'target':40,'found':counts['EXCELLENT_CASE'],'pending_verification':counts['REVIEW'],'failed_numeric':counts['NOT_QUALIFIED'],'excluded':counts['NOT_ELIGIBLE'],'failed_or_excluded':counts['NOT_QUALIFIED']+counts['NOT_ELIGIBLE'],'remaining':max(0,40-counts['EXCELLENT_CASE']),'new_direction_records':len(records),'historical_or_synonym_keywords_skipped':len(skip_terms),'non_importable_keywords':len(unresolved),'unique_queried_keywords':len(unique),'normalized_observations':len(O),'sampled_nodes_completed':93,'calls':P['calls'],'paused_rules':'not_run','scope':'本轮选定的93个返回节点及第1–3页已完成；不是全站穷尽，也不是全市场均匀随机样本','database':'E:/10.5-脚本/shared-direction-database-us-working.xlsx','counts_unit':'达标/待验证/失败/排除按合并后的新方向；历史跳过及不可导入按唯一关键词，互不相加','passed':[r for r in records if r['eligible_for_count']],'pending':[r for r in records if r['admission_status']=='REVIEW'],'files':{'directions':str(RUN/'directions-and-reasons.csv'),'all_queried_keywords_and_reasons':str(RUN/'queried-keywords-and-reasons.csv')}}
dump('automation-report.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in {'passed','pending','files'}},ensure_ascii=False))
print(json.dumps({'passed':[(r['keyword'],r['monthly_search_volume'],r[F]) for r in report['passed']],'pending':[(r['keyword'],r['reason']) for r in report['pending']],'unresolved_count':len(unresolved),'unresolved_numeric_pass':[x['keyword'] for x in unresolved if all(v=='pass' for v in x['gate_results'].values())]},ensure_ascii=False))
