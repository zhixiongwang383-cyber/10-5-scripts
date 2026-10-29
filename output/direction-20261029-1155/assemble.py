import sys,json,re,collections,datetime as dt,csv,unicodedata
from pathlib import Path
from decimal import Decimal,InvalidOperation
sys.stdout.reconfigure(encoding='utf-8')
RUN=Path(__file__).resolve().parent
cp=json.loads((RUN/'normalized-observations.json').read_text(encoding='utf-8'))
history=json.loads((RUN/'history-index.json').read_text(encoding='utf-8'))
def norm(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
def spelling(s):
 s=norm(s).replace('insta 360','insta360').replace('go pro','gopro').replace('seatbelt','seat belt').replace('bedskirt','bed skirt').replace('bed skirting','bed skirt').replace('bedskirts','bed skirts').replace('bed side','bedside').replace('night stand','nightstand').replace('barstool','bar stool').replace('beanbag','bean bag').replace('book shelf','bookshelf').replace('shoe rack','shoe organizer').replace('director’s','director').replace("director's",'director')
 return s
FAMILIES=[
 ('inflatable couch','充气沙发',r'inflat(?:able|eable).*\b(?:couch|sofa)|air (?:couch|sofa)|blow up (?:couch|sofa)'),
 ('expandable dining table','可扩展餐桌',r'(?:expand|extend|extension|transform|retract).*dining.*table|dining.*table.*(?:expand|extend|extension|transform)'),
 ('collapsible stool with cushion','带坐垫折叠凳',r'(?:collaps|fold|telescop).*stool.*cushion|cushion.*(?:collaps|fold|telescop).*stool'),
 ('phone accessories','手机及手机配件',r'\b(?:phone|smartphone|cellphone|iphone|magsafe)\b|samsung galaxy|google pixel'),
 ('smartwatch','智能手表及配件',r'smart ?watch|apple watch|galaxy watch|running watch|garmin.*watch|garmin forerunner|coros pace'),
 ('personalized products','私人定制产品',r'\b(?:custom|personalized|personalised|monogram)\b'),
 ('seasonal products','季节节日年份产品',r'christmas|halloween|xmas|thanksgiving|easter|valentine|\bsummer\b|\bwinter\b|\b202[4-9]\b|golf cart heater'),
 ('camera gimbal','手持云台相机',r'(?!(?:.*(?:accessor|case|bag|cover|lens|filter|battery|handle|mount|strap|cage|screen|grip))).*(?:osmo pocket|pocket 4p)'),
 ('smart ring and fitness band','智能戒指及运动手环',r'oura|aura ring|smart ring|whoop|hume band|fitbit|fitness tracker|health tracker'),
 ('heart rate monitor','心率监测设备',r'heart rate monitor'),
 ('electric bicycle','电动自行车',r'\bebike|e-bike|electric bicycl|electric bike'),
 ('electric golf cart','电动高尔夫球车',r'electric golf cart'),
 ('battery pack','电池组',r'\bbattery|batteries\b'),
 ('pregnancy seat belt','孕期汽车安全带调整装置',r'pregnan.*seat belt'),
 ('seat belt extender','汽车安全带延长器',r'seat belt.*extend|extend.*seat belt'),
 ('rower','划船训练器',r'\brower\b|rowing machine'),
 ('car window projector','车窗投影设备',r'car window projector'),
 ('portable tv','便携式电视',r'portable tv|portable television'),
 ('car camera','车载相机',r'360 car camera|car camera|dash ?cam'),
 ('action camera','运动相机',r'^(?:mini camera|action camera|insta360 x\d+|dji action \d+|insta360 luna ultra)$'),
 ('osmo pocket accessories','Osmo Pocket相机配件',r'(?:osmo pocket|pocket [34]p?).*(?:accessor|case|bag|cover|lens|filter|handle|mount|strap|cage|screen|grip)'),
 ('insta360 camera accessories','Insta360相机配件',r'insta360.*(?:accessor|case|bag|cover|lens|filter|mount|strap|grip)'),
 ('gopro camera accessories','GoPro相机配件',r'gopro.*(?:accessor|case|bag|cover|lens|filter|mount|strap|grip)'),
 ('luggage wheel covers','行李箱轮套',r'luggage wheel cover|suitcase wheel cover'),
 ('power lift recliner','电动升降躺椅',r'power lift.*(?:chair|reclin)|lift.*(?:chair|reclin)'),
 ('rocking recliner','摇摆躺椅',r'(?:rocker|rocking).*(?:reclin)|reclin.*rock'),
 ('rocking chair','摇椅',r'(?:rocker|rocking|glider|gliding).*chair|nursery.*(?:reclin|chair)'),
 ('bed skirt','床裙',r'bed skirt|dust ruffle'),
 ('box spring cover','床箱罩',r'box spring cover'),
 ('carry on luggage','登机行李箱',r'carry[ -]?on luggage|cabin luggage|maletas de viaje|luggage|suitcase|maleta'),
 ('garment bag','衣物旅行防尘袋',r'garment bag|suit bag|dress bag|hanging clothes bag'),
 ('briefcase','公文包',r'briefcase|brief case'),
 ('laptop bag','笔记本电脑包',r'laptop bag|computer bag|laptop briefcase'),
 ('running belt','跑步腰包',r'running.*(?:belt|waist)|hydration belt|bib belt|race belt'),
 ('fanny pack','腰包',r'fanny pack|waist pack|belt bag'),
 ('camera case','相机收纳包箱',r'camera.*(?:case|bag|pouch)|(?:case|bag).*camera|camcorder.*(?:case|bag)|photography bag'),
 ('camera lens case','相机镜头收纳包',r'(?:lens|filter).*(?:case|bag|pouch)|(?:case|bag).*lens'),
 ('tripod case','三脚架收纳包',r'tripod.*(?:bag|case)|(?:bag|case).*tripod'),
 ('binocular case and harness','望远镜收纳包及背带',r'binocular.*(?:case|harness|strap)|bino harness|hunting chest pack|bino pack'),
 ('camera strap','相机背带',r'camera strap|camera harness|camera lanyard|camera wrist|neck strap|camera sling'),
 ('camera lens cap','相机镜头盖',r'lens cap|lens cover|lens protector'),
 ('camera shoe cover and mount','相机热靴盖及安装座',r'(?:hot|cold) shoe|shoe mount'),
 ('camera lens filter','相机镜头滤镜',r'\bfilter\b|\bfilters\b|polariz|polarisation|neutral density|black mist'),
 ('camera flash accessories','闪光灯配件',r'flash|speedlite|godox|light diffuser|softbox|diffuser|speedlight'),
 ('camera grip and mount','相机手柄安装支架',r'camera.*(?:grip|mount|cage|bracket|plate)|(?:camera|gimbal).*clip|gimbal grip'),
 ('projector','投影设备',r'projector'),
 ('telescope accessories','望远镜配件',r'telescope|eyepiece|spotting scope|barlow'),
 ('pillow insert','抱枕芯',r'pillow insert|pillow filler|pillow stuffing|cushion insert'),
 ('pillow cover','抱枕套',r'pillow cover|pillow case|pillowcase|cushion cover|almohada'),
 ('pillow and cushion','枕头及抱枕',r'pillow|cushion|couch pillow'),
 ('bed canopy','床幔',r'canopy|bed curtain|mosquito net|bed tent'),
 ('bed frame','床架',r'bed frame|bunk bed|loft bed|platform bed|bed rail'),
 ('murphy bed','壁床',r'murphy bed|wall bed'),
 ('daybed','日间休憩床',r'daybed|day bed'),
 ('bedding cover','床品罩套',r'mattress cover|comforter|bedding|duvet|bedspread|quilt|bed runner|bed scarf|bed sheets'),
 ('collapsible stool with cushion','折叠凳（含带垫关键词）',r'fold.*stool|collaps.*stool|telescop.*stool'),
 ('step stool','脚踏梯凳',r'step stool|stepping stool'),
 ('bar stool','吧台凳',r'bar stool|counter stool'),
 ('footstool and ottoman','脚凳及软墩',r'foot ?stool|foot ?rest|ottoman|\bpouf|\bpuff'),
 ('bean bag chair','豆袋椅',r'bean bag|beanbag|boneless'),
 ('futon and sleeper sofa','沙发床',r'futon|sleeper|sofa bed|pull out.*(?:sofa|couch)|convertible.*(?:sofa|couch)|(?:sofa|couch).*convertible'),
 ('recliner','躺椅',r'recliner|reclining|chaise lounge'),
 ('sofa','沙发',r'\bsofa|\bcouch|loveseat|sectional|sillones'),
 ('bathroom over toilet shelf','马桶上方置物架',r'toilet.*(?:shelf|shelves|storage|cabinet)|(?:over|above|behind).*toilet|bathroom shelf|bathroom shelves'),
 ('nesting tables','套叠桌',r'nesting.*table|table.*nesting'),
 ('dining table set','餐桌椅套装',r'dining.*set|kitchen.*table.*chair|table.*chair.*set'),
 ('dining table','餐桌',r'dining.*table|kitchen table'),
 ('coffee table','茶几',r'coffee table|table de centro'),
 ('side table','边几',r'end table|side table|bedside table|c shaped table|c-shaped table|couch table'),
 ('console table','玄关及沙发背几',r'console table|sofa table|entryway table|entry table'),
 ('folding table','折叠桌',r'folding table|foldable table|tv tray|television tray|tray table'),
 ('game table','游戏棋牌桌',r'poker table|game table|gaming table|chess table|mahjong|card table|foosball|shuffleboard|pool table'),
 ('drafting and craft table','绘图及手工桌',r'drafting table|drawing table|craft table|craft desk|diamond art table|architect.*table'),
 ('desk','书桌办公桌',r'\bdesk|computer table|office table'),
 ('nightstand','床头柜',r'nightstand|bedside cabinet|bedside stand'),
 ('dresser','斗柜',r'dresser|chest of drawer|chests of drawer|chest drawer'),
 ('wardrobe and armoire','衣柜',r'wardrobe|armoire|closet'),
 ('ladder shelf','梯形置物架',r'ladder shelf|ladder shelves|ladder bookshelf|ladder bookcase|blanket ladder'),
 ('bookcase','书架',r'bookcase|bookshelf|bookshelves|book shelf|book shelves'),
 ('display cabinet','玻璃展示柜',r'curio|display cabinet|glass cabinet'),
 ('kitchen pantry','食品及厨房收纳柜',r'pantry|pantries|kitchen cabinet|coffee bar|kitchen hutch'),
 ('kitchen island','厨房岛台',r'kitchen island|island table'),
 ('sideboard and buffet','餐边柜',r'sideboard|buffet'),
 ('storage cabinet','收纳柜',r'cabinet|storage drawers|storage drawer|cupboard|wall hutch'),
 ('mirror','镜子',r'\bmirror'),
 ('makeup vanity','梳妆台',r'vanity|make up table|makeup table'),
 ('office and gaming chair','办公及游戏椅',r'office chair|gaming chair|desk chair|computer chair|task chair'),
 ('director chair','导演椅',r'director.*chair|make ?up chair'),
 ('dining chair','餐椅',r'dining chair|kitchen chair'),
 ('folding chair','折叠椅',r'fold.*chair|chair.*fold'),
 ('accent chair','休闲椅',r'accent chair|armchair|arm chair|living room chair|lounge chair|reading chair'),
 ('bench','长凳',r'\bbench|\bbenches'),
 ('coat and hat rack','衣帽架',r'coat rack|hat rack|hall tree|umbrella holder|coat stand'),
 ('shoe storage','鞋收纳架柜',r'shoe organizer|shoe storage|shoe holder|shoe cabinet'),
 ('room divider','屏风及隔断',r'room divider|folding screen|privacy screen|accordion door|track curtain'),
 ('golf accessories','高尔夫配件',r'\bgolf'),
 ('running and cycling apparel','跑步骑行服装',r'cycling vest|running vest|reflective vest|jersey|pinnies|pinnie|practice vest|team vest'),
 ('running light and headlamp','跑步灯及头灯',r'headlamp|head lamp|running light|flashlight|head torch'),
 ('sports sunglasses','运动太阳眼镜',r'sunglass|sports glasses|running glasses|cycling glasses|goggle'),
 ('stopwatch','秒表',r'stop ?watch|shot timer|race timer'),
 ('duffel and gym bag','运动旅行圆筒包',r'duff[el]{2,3} bag|duffle|duffel|gym bag|sports bag|basketball bag|weekender|overnight bag'),
 ('tote bag','手提袋',r'tote|water bottle bag|yoga bag'),
 ('crossbody and messenger bag','斜挎包',r'crossbody|messenger|shoulder bag|sling bag|ita bag'),
 ('backpack','背包',r'backpack|rucksack|chest pack|hydration pack'),
 ('doormat and rug','门垫及地毯',r'\brug\b|\brugs\b|doormat|door mat|muddy mat'),
 ('trash can','垃圾桶',r'trash ?can|trash bin|wastebasket|waste basket|garbage can'),
 ('furniture set','家具套装',r'furniture set|bedroom set|living room set'),
]
EXTRA=[
 ('drafting and craft table','绘图及手工桌',r'art.*table|table.*art|artist.*table|painting.*table|table.*painting|arts and crafts table'),
 ('director chair','导演椅',r'make ?up.*chair|artist chair'),
 ('bed frame','床架',r'bed nest|bunkie board'),
 ('camera mounting accessories','相机安装附件',r'tripod.*adapter|adapter.*tripod|shoe adapter|tripod.*attachment|anchor links|tripod weight'),
 ('camera mixed accessories','相机混合配件（具体形态待核实）',r'(?:dji|osmo|sony|canon|nikon|instax|insta|luna|camera|fx\d|antigravity|fujifilm|gopro).*(?:accessor|case|grip|bag|lens|filter|mount)|(?:accessor|case|grip|bag|lens|filter|mount).*(?:dji|osmo|sony|canon|nikon|instax|insta|fujifilm)'),
 ('camera equipment','相机设备（具体型号待核实）',r'^(?:sony a\d|nikon z|canon |dji |osmo |instax |fujifilm |gopro )'),
 ('crossbody and messenger bag','斜挎包',r'cross body bag|satchel|attache case'),
 ('duffel and gym bag','运动旅行包',r'draw ?string.*bag|draw string back bag|bag.*drawstring|soccer ball bag|ball bag'),
 ('magnetic gym bottle bag','磁吸健身水瓶包',r'magnetic.*(?:bottle|gym).*bag'),
 ('floor chair','地板椅',r'floor chair|chair.*floor'),
 ('saucer chair','碟形椅',r'saucer chair'),
 ('recliner','躺椅',r'theater seating'),
 ('sofa','沙发',r'settee'),
 ('game table','游戏棋牌桌',r'domino.*table|dominos.*table'),
 ('running and cycling apparel','跑步骑行服装',r'\bvest|pennies|pinnie|jersey'),
 ('rowing oars','船桨',r'\boars?\b|boat paddle'),
 ('printer stand','打印机架',r'printer.*(?:stand|table)'),
 ('tv stand','电视柜架',r'tv stand|television stand|tv console'),
 ('footstool and ottoman','脚凳及软墩',r'ottomon|\bpoof\b'),
 ('wardrobe and armoire','衣柜',r'\barmario|\bropero|muebles? para ropa'),
 ('rocking chair','摇椅',r'\bmecedora|nursery rocker'),
 ('folding chair','折叠椅',r'silla.*plegable'),
 ('coat and hat rack','衣帽架',r'perchero|valet stand|purse rack'),
 ('general storage shelf','储物置物架（子形态待核实）',r'\bshelf|\bshelves|\bshelving'),
 ('general table','桌子（子形态待核实）',r'\btable|\btables\b'),
 ('general chair','椅子（子形态待核实）',r'\bchair|\bchairs\b|\bsillas?\b'),
 ('general stool','凳子（子形态待核实）',r'\bstool|\bstools\b'),
 ('general bag','包袋（子形态待核实）',r'\bbags?\b|bolso'),
 ('general watch and timer','手表及计时器（子形态待核实）',r'\bwatch|\bwatches|\btimer|\bclock'),
 ('sleep and privacy tent','睡眠隐私帐篷（用途待核实）',r'\btent|slumberpod|slumber pod|sleep pod'),
 ('reflective accessory','反光配件',r'reflective sticker|reflector'),
 ('general case and pouch','收纳盒包（子形态待核实）',r'\bcase\b|\bpouch\b'),
 ('general strap','带条（用途待核实）',r'\bstrap|\bstraps\b'),
]
EXTRA += [
 ('ladder','梯子',r'\bladder|\bescalera\b'),
 ('camera lens and hood','相机镜头及遮光罩',r'\blens\b|wide angle|prism lens'),
 ('hydration bladder','饮水背包水袋',r'water bladder|hydration bladder|bite valve'),
 ('bottle and holder','水瓶及固定架',r'water bottle|bottle holder|water carrier|soft flask|cup holder|stanley cup'),
 ('camera cube and wrap','相机内胆包及包布',r'camera cube|camera insert|camera wrap|camera holster|camera organizer'),
 ('sports harness','运动用胸挂及背带',r'\bharness|\bchest rig|\bchest pack|\bchest holster'),
 ('belt','腰带（用途待核实）',r'\bbelt\b'),
 ('sports bib','运动号码布',r'\bbib\b|\bbibs\b|bib board|tryout number'),
 ('sports cone','训练标志锥',r'\bcones\b'),
 ('handball','手球',r'\bhandball'),
 ('electric bike conversion kit','电动自行车改装套件',r'bike.*(?:motor|conversion|kit)|(?:motor|conversion).*bike|hub motor|motor kit|pedal assist bike'),
 ('lights','灯具（供电待核实）',r'\blight|\blights|\bheadlight|\blinterna|\blampara|led bracelet'),
 ('glasses','眼镜（用途待核实）',r'\bglasses|\blentes\b'),
 ('gloves','手套',r'\bglove|\bgloves|\bguantes\b'),
 ('traditional clothing','传统服装鞋类',r'hoodie|\bgown\b|\bdress\b|\bheels\b|\bcoat\b|\bjacket\b|cosplay'),
 ('medical monitor','医疗监测设备',r'\bekg\b|heart monitor|kardia'),
 ('portable fan','便携风扇',r'\bfan\b|\bfans\b'),
 ('mat','垫子（用途待核实）',r'\bmat\b|\bmats\b|\bcarpet|zabuton'),
 ('tray','托盘（用途待核实）',r'\btray\b|\btrays\b'),
 ('storage rack and organizer','收纳架及整理件（子形态待核实）',r'\brack|\borganizer|\bholder|\bstorage\b|\bdrawer|\bcaddy'),
 ('portfolio','文件夹包',r'\bportfolio|\bportafolio'),
 ('blanket','毯子',r'\bblanket\b'),
 ('bed','床（子形态待核实）',r'\bbed\b|\bbeds\b|\bcolchon|\bcamas\b'),
 ('dresser','斗柜',r'cajonera|gavetero|gabetero'),
 ('mirror','镜子',r'\bespejo'),
 ('desk','办公桌',r'\bescritorio'),
 ('sideboard and buffet','餐边柜',r'\bcredenza\b'),
 ('footstool and ottoman','脚凳及软墩',r'\bhassock\b'),
 ('chaise','躺椅',r'\bchaise\b'),
 ('generic furniture','家具（子形态待核实）',r'\bfurniture\b|\bmueble|\bsala\b|\bsalas\b'),
 ('sports electronics','运动电子部件（形态待核实）',r'cadence sensor|power meter|bike computer|chronograph|lap counter|lcd display'),
 ('furniture in Spanish','家具（西语原词形态待核实）',r'\bmesa\b|\bmesas\b|\bmesitas|\btocador\b|\bcomedor\b|\bestante|\brepisas|\bjuego de cuarto|\brecamaras'),
 ('camera hardware','相机五金配件（形态待核实）',r'holster|soft shutter release|hotshoe|head mount|camera belt|binocular.*mount|binocular holder'),
]
FAMILIES+=EXTRA
compiled=[(a,b,re.compile(c)) for a,b,c in FAMILIES]
BRANDS={'gopro','garmin','fitbit','sg','cgk linens','k&f concept','kondor blue','ko','be','mi','puff','basics','coffee','golf','gym','77','pocket wizard','rayhaan aquatica','novasolo furniture'}
def form(s):
 s=spelling(s)
 for key,cn,pattern in compiled:
  if pattern.search(s):return key,cn
 s=re.sub(r'\b(?:white|black|pink|blue|brown|grey|gray|green|red|small|large|mini|king|queen|twin|full|size|inch|inches|xl|xxl|men|women|mens|womens|for|with|the|of|and|set|pack|indoor|outdoor|living|room|bedroom|[0-9]+(?:x[0-9]+)*)\b',' ',s)
 s=re.sub(r'[^a-z\u4e00-\u9fff ]',' ',s);s=' '.join(sorted(set(w.rstrip('s') if len(w)>4 else w for w in s.split())))
 return 'unresolved: '+(s or spelling(s)), 'n.a. — 未提供翻译'
hist_terms={norm(x) for x in history['normalized_terms']}
hist_forms=collections.defaultdict(list)
for x in hist_terms:
 core=x.split('|')[0].strip();f,_=form(core)
 # Broad automatic families do not claim every historical narrow item covers
 # the full family. Exact semantic anchors and known aliases are reviewed below.
 if not f.startswith('unresolved:') and f not in {'phone accessories','smartwatch','personalized products','seasonal products','camera equipment','camera mixed accessories','general storage shelf','general table','general chair','general stool','general bag','general watch and timer','general case and pouch','general strap','sleep and privacy tent'}:hist_forms[f].append(core)
unique=collections.OrderedDict()
for r in cp['observations']:
 k=norm(r.get('keyword'));unique[k]=r
groups=collections.defaultdict(list)
for k,r in unique.items():groups[form(k)[0]].append(r)
def dec(v,percentage=False):
 if v is None or str(v).strip()=='':return None
 try:
  n=Decimal(str(v).replace(',','').rstrip('%').strip())
  if not n.is_finite() or n<0 or percentage and n>100:return None
  return n
 except InvalidOperation:return None
def numeric(r):
 v=dec(r.get('monthly_search_volume'));p=dec(r.get('search_result_top3_pages_new_product_3m_count_share'),True)
 if v is not None and v<=1000:return 'fail',f'monthly_search_volume={r.get("monthly_search_volume")}，不严格大于1000'
 if p is not None and p<=15:return 'fail',f'search_result_top3_pages_new_product_3m_count_share={r.get("search_result_top3_pages_new_product_3m_count_share")}，不严格大于15%'
 if v is None or p is None:return 'pending','必需原字段缺失或无效：'+','.join(k for k,n in [('monthly_search_volume',v),('search_result_top3_pages_new_product_3m_count_share',p)] if n is None)
 return 'pass','两项数值条件均严格通过'
PAUSED={x:'not_run' for x in ['new_product_sales_share','p1_price','p1_same_form_count','competition','search_trend']}
records=[];audit=[];skipped=[];unresolved=[];nonimportable=[]
pass_forms={'inflatable couch','expandable dining table','collapsible stool with cushion'}
pending_reasons={
 'rower':'同词来源为Rowing & Crew Equipment，未确认指室内训练器还是水上划船设备；结构及带电属性不明',
 'seat belt extender':'车辆乘员约束系统用途，未确认适配结构、测试和安全文件',
 'pregnancy seat belt':'孕期乘员约束装置用途，未确认实际结构、适配及安全测试文件',
 'heart rate monitor':'未明确运动记录或医疗监测用途，带电属性及适用文件未确认',
 'car window projector':'车窗投影设备的供电、无线属性和实际全年用途未确认',
 'portable tv':'便携电视的电池、无线属性及所需运输/产品文件未确认',
 'display cabinet':'数值通过词含brottar名称和具体商品描述，品牌/型号或通用形态尚未确认；该词指标不得改称整个展示柜市场指标',
 'car camera':'车载相机的用途、供电及无线属性未明确，安装安全及所需产品文件未确认',
}
hard_reasons={
 'phone accessories':'手机及全部相关配件硬性禁用', 'smartwatch':'智能手表及配件硬性禁用',
 'personalized products':'私人定制产品硬性禁用','seasonal products':'明显季节/节日/年份方向排除',
 'smart ring and fitness band':'带电/无线智能穿戴产品，未选择电子方向且未确认电池、运输及产品文件，按复杂形态默认排除',
 'camera gimbal':'一体式带电相机，电池/无线及运输文件未确认，按复杂形态默认排除',
 'action camera':'带电运动/小型相机，电池/无线及运输文件未确认，按复杂形态默认排除',
 'electric bicycle':'电动自行车的电池、运输和安全文件未确认，按复杂形态默认排除',
 'electric golf cart':'电动车辆的电池、运输和安全文件未确认，按复杂形态默认排除',
 'battery pack':'独立电池组，化学体系、运输及安全文件未确认，按复杂形态默认排除',
 'running and cycling apparel':'传统服装产品硬性禁用',
 'traditional clothing':'传统服装鞋类产品硬性禁用',
 'medical monitor':'医疗监测设备及相关分类/文件未确认，按复杂形态默认排除',
 'electric bike conversion kit':'电动自行车改装组件的电池、运输及安全文件未确认，按复杂形态默认排除',
}
def raw_exclusion(s):
 s=spelling(s)
 if re.search(r'\b(?:kids|kid|children|child|baby|babies|toddler|crib|infant|nursery|youth)\b',s):return '儿童/婴幼儿用途词，所需测试和产品文件未确认，按复杂形态默认排除'
 if re.search(r'\b(?:christmas|halloween|xmas|thanksgiving|easter|valentine|summer|winter|snow|navidad)\b|pumpkin|fall (?:home|decor)|\b202[4-9]\b',s):return '明显季节/节日/年份方向排除'
 return None
for family,rs in sorted(groups.items()):
 # Keep historical terms visible in the query audit, then only consider truly
 # new aliases for a new import. Clear semantic duplicates skip the whole form.
 aliases=[r['keyword'] for r in rs]
 matches=hist_forms.get(family,[])
 if family=='dining table' and 'dining table' in hist_terms:matches=['dining table']
 new=[r for r in rs if norm(r['keyword']) not in hist_terms]
 if matches or not new:
  why='历史精确/近义或形态可能重叠，保守跳过：'+(matches[0] if matches else aliases[0]);skipped.append({'family':family,'aliases':aliases,'reason':why})
  for r in rs:audit.append({**r,'family':family,'status':'HISTORY_SKIP','reason':why})
  continue
 direction_terms=[r for r in new if norm(r['keyword']) not in BRANDS and not re.fullmatch(r'[\d\W_]+',str(r['keyword'])) and len(norm(r['keyword']))>2]
 if family.startswith('unresolved:'):
  why='不可导入：未能建立有证据的具体产品形态及标准方向键；不把品牌、型号、宽词或错配词伪造成新方向'
  for r in rs:
   ng,nr=numeric(r);audit.append({**r,'family':family,'status':'UNMAPPED_KEYWORD','reason':why+'；'+nr})
   nonimportable.append({'keyword':r['keyword'],'numeric_status':ng,'reason':why,'numeric_reason':nr})
  continue
 if not direction_terms:
  why='纯品牌、数字或缺乏可识别产品方向的词；不是可导入方向';skipped.append({'family':family,'aliases':aliases,'reason':why})
  for r in rs:audit.append({**r,'family':family,'status':'NOT_A_DIRECTION','reason':why})
  continue
 usable=[r for r in direction_terms if not raw_exclusion(r['keyword'])]
 passing=[r for r in usable if numeric(r)[0]=='pass']
 missing=[r for r in usable if numeric(r)[0]=='pending']
 pool=passing or missing or usable or direction_terms
 rep=max(pool,key=lambda r:(dec(r.get('monthly_search_volume')) or Decimal(-1),dec(r.get('search_result_top3_pages_new_product_3m_count_share'),True) or Decimal(-1)))
 gate,nreason=numeric(rep)
 if family in hard_reasons or raw_exclusion(rep['keyword']):status='NOT_ELIGIBLE';reason=hard_reasons.get(family) or raw_exclusion(rep['keyword']);eligible=False
 elif gate=='fail':status='NOT_QUALIFIED';reason=nreason;eligible=False
 elif gate=='pending':status='REVIEW';reason=nreason;eligible=False
 elif family in pass_forms:status='EXCELLENT_CASE';reason='规则筛选达标，待复核；月搜索量>1000且同一关键词前三页近3个月新品数占比>15%；指标只属于所列原关键词';eligible=True
 else:status='REVIEW';reason=pending_reasons.get(family,'两项数值通过，但产品形态/禁用或复杂合规边界尚未核实');eligible=False
 cn=next((c for f,c,_ in FAMILIES if f==family),'n.a. — 未提供翻译')
 stamp=dt.datetime.fromisoformat(rep['query_time'].replace(' UTC','+00:00')).astimezone(dt.timezone(dt.timedelta(hours=8))).isoformat()
 record={**rep,'direction_key':norm(rep['keyword'])+' | '+family,'chinese':cn,'query_time':stamp,'request_started_at':stamp,'source_time_basis':'本轮工具时钟记录的请求发起时间；不是Sorftime市场数据统一时点','source_skill':'direction-selection V5.0 / automation 5-20','rules_version':'5.0','admission_status':status,'database_status':'避雷' if status in {'NOT_ELIGIBLE','NOT_QUALIFIED'} else '待复核','eligible_for_count':eligible,'reason':reason,'aliases':[r['keyword'] for r in direction_terms], 'gate_results':{'monthly_search_volume':'pass' if dec(rep.get('monthly_search_volume')) is not None and dec(rep.get('monthly_search_volume'))>1000 else 'pending' if dec(rep.get('monthly_search_volume')) is None else 'fail','search_result_top3_pages_new_product_3m_count_share':'pass' if dec(rep.get('search_result_top3_pages_new_product_3m_count_share'),True) is not None and dec(rep.get('search_result_top3_pages_new_product_3m_count_share'),True)>15 else 'pending' if dec(rep.get('search_result_top3_pages_new_product_3m_count_share'),True) is None else 'fail',**PAUSED},'keyword_metric_scope':'所列原关键词前三页近3个月统计，未重标为任何选定子形态','category_keyword_discovery_page':rep['page'],'search_result_statistic_page_range':'1–3','pages':sorted({r['page'] for r in direction_terms}), 'source_pages':[{'node_id':r['node_id'],'page':r['page']} for r in direction_terms]}
 records.append(record)
 if family.startswith('unresolved:'):unresolved.append({'family':family,'keyword':rep['keyword'],'aliases':aliases,'status':status})
 for r in rs:
  if norm(r['keyword']) in hist_terms:audit.append({**r,'family':family,'status':'HISTORY_SKIP','reason':'历史精确核心词命中'})
  elif norm(r['keyword']) in BRANDS:audit.append({**r,'family':family,'status':'NOT_A_DIRECTION','reason':'纯品牌/数字/不明词，不作为方向导入'})
  elif raw_exclusion(r['keyword']):audit.append({**r,'family':family,'status':'NOT_ELIGIBLE','reason':raw_exclusion(r['keyword'])})
  else:
   ng,nr=numeric(r)
   audit.append({**r,'family':family,'status':status if ng=='pass' or family in hard_reasons else 'NOT_QUALIFIED' if ng=='fail' else 'REVIEW','reason':reason if ng=='pass' or family in hard_reasons else nr})
for i,r in enumerate(records,1):r['candidate_id']=i
def dump(name,obj):(RUN/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
dump('final-records.json',records);dump('history-and-non-direction-skips.json',skipped);dump('unresolved-families.json',unresolved);dump('non-importable-keywords.json',nonimportable)
cols=['keyword','family','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','status','reason','node_id','page','path','query_time']
with (RUN/'queried-keywords-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(audit)
(RUN/'queried-keywords.txt').write_text('\n'.join(sorted(unique)),encoding='utf-8')
summary={'observations':len(cp['observations']),'unique_queried_keywords':len(unique),'new_group_records':len(records),'found':sum(r['eligible_for_count'] for r in records),'pending_verification':sum(r['admission_status']=='REVIEW' for r in records),'numeric_failed':sum(r['admission_status']=='NOT_QUALIFIED' for r in records),'excluded':sum(r['admission_status']=='NOT_ELIGIBLE' for r in records),'skipped_groups':len(skipped),'unresolved_family_count':len(unresolved),'status_counts':dict(collections.Counter(r['admission_status'] for r in records))}
dump('assembly-summary.json',summary)
print(json.dumps({'summary':summary,'nonimportable_keywords':len(nonimportable),'pass_or_pending':[[r['candidate_id'],r['keyword'],r['admission_status'],r['monthly_search_volume'],r['search_result_top3_pages_new_product_3m_count_share'],r['reason']] for r in records if r['eligible_for_count'] or r['admission_status']=='REVIEW']},ensure_ascii=False))
