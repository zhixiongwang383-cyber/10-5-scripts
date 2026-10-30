import json,re,csv,sys,unicodedata,datetime as dt
from pathlib import Path
from decimal import Decimal
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
P=Path(__file__).resolve().parent
A=json.loads((P/'keyword-audit.json').read_text(encoding='utf-8'))
H=json.loads((P/'history-index.json').read_text(encoding='utf-8'))
hist=set(H['normalized_terms'])
def norm(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(x or '')).lower()).strip()
def val(x):return Decimal(str(x).replace(',','').rstrip('%'))
# Reviewed product-form families. Related keyword metrics remain attached to
# their own source keyword; no family-level metrics are computed.
T=[]
def form(key,cn,rx,history=(),mode=None,note=''):
    T.append(dict(form=key,chinese=cn,rx=re.compile(rx,re.I),history=list(history),mode=mode,note=note))
form('phone pouch','手机防水袋',r'phone pouch',mode='NOT_ELIGIBLE',note='手机配件硬性禁用。')
form('phone case','手机壳',r'phone case',mode='NOT_ELIGIBLE',note='手机配件硬性禁用。')
form('toilet drain auger','马桶弹簧疏通器',r'toilet.*(snake|auger)|snake for toilet', ['toilet auger','manual toilet auger'])
form('drain snake','管道疏通软轴',r'(drain|sink|shower|plumbing).*(snake|auger)|snake.*(drain|sink)|plastic drain snake', ['hand auger drain snake','drain snake'])
form('chemical drain cleaner','化学管道疏通剂',r'liquid plumber|drain.*(dissolver|gel)|drano.*gel|root killer',mode='NOT_ELIGIBLE',note='明确液体/凝胶/溶解剂或杀根用途，成分、运输和分类资料未确认。')
form('drain hair remover tool','排水口除毛工具',r'drain.*(hair|brush)|hair.*drain|unclog drain tool|drain cleaner tool', ['drain hair remover','drain hair remover tool'])
form('toilet plunger','马桶皮搋子',r'(plunger|plungers|toilet unclogger|destapador de inodoro|toilet clog remover|snake for toilet)', ['toilet plunger'])
form('toilet brush','马桶刷',r'toilet (brush|bowl brush|scrub)|black toilet brush|stainless steel toilet brush', ['toilet brush'])
form('surface cable raceway','墙面电线隐藏槽',r'cable hider|tv (cord|wire).*hider|tv cable hider',mode='PASS',note='被动墙面理线槽形态；原词指标不改作手机配件或特定子款指标。')
form('in-wall cable management kit','墙内穿线套件',r'in wall cable management',mode='REVIEW',note='墙内套件是否包含电源插座/电气件、安装结构与电气分类未确认。')
form('router concealment box','路由器隐藏盒',r'router box hider',mode='NOT_ELIGIBLE',note='通用电子设备收纳盒，未返回结构或用途差异证据，命中普通收纳饱和项。')
form('pet anti-chew cable sleeve','宠物防啃咬电线保护套',r'cord protectors from pets no chew',mode='PASS',note='Cable Sleeves来源的被动防护套；后续确认材料和安装，未确认任何化学防咬涂层。')
form('hydraulic hose protective sleeve','液压软管防护套',r'hydraulic hose protector',mode='PASS',note='Cable Sleeves来源的软管外部防护套；不把原关键词指标改为承压管件指标，后续确认材料耐磨性。')
form('outdoor pet shelter','户外宠物屋',r'(cat|dog).*(house|shelter)|cat houses & condos',mode='PASS',note='猫/犬户外屋同形态合并，保温措辞不拆成独立方向；带电加热词另列，不计入此形态。')
form('pet tent','宠物帐篷',r'^cat tent$',mode='PASS',note='具体宠物帐篷形态；不凭关键词宣称耐候、承重或材质已核验。')
form('pet exercise enclosure','宠物户外围栏',r'cat.*enclosure|outdoor cat enclosure', ['catio outdoor cat enclosure','outdoor cat enclosure'])
form('pet exercise ball','宠物活动球',r'cat.*ball.*outside|cat hamster ball', ['giant hamster ball for cats','hamster ball'])
form('heated pet shelter','加热宠物屋',r'heated.*(cat|dog).*house|(?:cat|dog).*heated.*house|dog house heater',mode='REVIEW',note='加热/带电宠物用品，供电、温控、耐候与运输资料未确认。')
# Ensure explicit powered forms are matched before the generic shelter family.
T.insert(next(i for i,t in enumerate(T) if t['form']=='outdoor pet shelter'),T.pop())
form('dog nail file','宠物磨甲锉',r'^dog nail file$',mode='REVIEW',note='原词未区分手工锉、磨甲板或带电磨甲器；不推断非电动结构。')
form('senior dog toe grips','老年犬趾甲防滑套',r'toe grips for senior dogs',mode='REVIEW',note='趾套结构、适用范围及是否含康复/治疗宣称未确认。')
form('dog scratch board','宠物磨甲板',r'dog.*scratch board', ['dog nail scratch board'])
form('pet grooming table','宠物美容桌',r'grooming table', ['dog grooming table','dog grooming table | 宠物美容桌'])
form('pet grooming hammock','宠物美容吊床',r'(grooming|bathing|bath).*hammock|hammock for grooming', ['dog grooming hammock'])
form('pet nail grinder','宠物电动磨甲器',r'nail grinder|silent groom pro', ['pet nail grinder','dog nail grinder'],mode='REVIEW',note='磨甲器供电、电池和运输资料未确认；保留品牌原词，不生成仿牌建议。')
form('dog recall whistle','召回训练狗哨',r'dog whistle', ['silent dog whistle','dog training whistle'])
form('bread scoring knife','面包割纹刀',r'bread scoring tool|lame bread tool',mode='NOT_ELIGIBLE',note='常规烘焙割纹工具，未返回区别于标准款的结构/用途证据，按基础厨房工具饱和项排除。')
form('egg separator','蛋清蛋黄分离器',r'egg separator',mode='NOT_ELIGIBLE',note='常规基础厨房小工具，未返回差异化结构或未满足用途证据。')
form('basting brush','烘焙刷',r'basting brush',mode='NOT_ELIGIBLE',note='基础厨房刷具，未返回差异化证据。')
form('cake pop roller','棒棒糖蛋糕成型滚压工具',r'cake pop roller',mode='REVIEW',note='滚压结构与食品接触部件材质未确认，不推断硅胶/不锈钢。')
form('pastry airbrush','糕点喷绘工具',r'aerografo para pasteleria',mode='REVIEW',note='喷绘器是否含电动压缩机、电池或色料，以及食品接触用途未确认。')
form('cookie stamp','饼干压花印章',r'cookie stamp', ['cookie stamp'])
form('cookie press','曲奇挤压器',r'cookie press', ['cookie press'])
form('cookie cutter','饼干切模',r'cookie cutter|skull mold|halloween mold|sugar skull mold', ['cookie cutters'],mode='NOT_ELIGIBLE',note='该批匹配款为万圣节/秋季/糖骷髅主题或常规基础模具，未用于达标计数。')
form('cross stitch pattern','十字绣图样',r'cross stitch pattern', ['cross stitch patterns','stamped cross stitch kits','counted cross stitch kits'])
form('cross stitch kit','十字绣材料套装',r'cross stitch|needlepoint kit', ['stamped cross stitch kits','counted cross stitch kits'])
form('sea glass art kit','海玻璃艺术材料套装',r'sea glass art kit|mosaic art kits for adults', ['mosaic kits for adults','sea glass art kit'],mode='REVIEW',note='具体套装内容及是否与历史马赛克材料包重叠待确认。')
form('large-print word-search book','大字版寻词游戏书',r'large print word search books',mode='PASS',note='大字印刷寻词书形态，未见节日/年份限定；后续需自主内容与出版版式复核。')
form('women study bible','女性研读圣经',r'womens study bible|the bible study guide', ['the bible study guide','bible study'])
form('gift tag','礼品标签',r'^gift tags$|christmas gift tags',mode='PASS',note='通用礼品标签；节日及私人定制词单独排除，原词没有确认私人定制或年份。')
form('scythe','手动长柄镰刀',r'^scythe$',mode='PASS',note='Manual Weeders来源的镰刀形态；不从月份推断季节性，后续确认刀刃防护、包装与平台限制。')
form('wheelbarrow','园艺独轮车',r'^wheel barrel$',mode='REVIEW',note='原词wheel barrel位于Gardening Tools来源，尚不能区分成人园艺车与儿童玩具，不改写为已确认成人款。')
form('balance beads','轮胎动平衡珠',r'balance beads',mode='REVIEW',note='车辆适配、材料、安装方法和安全用途未确认。')
form('handheld-game-console case','掌机保护收纳盒',r'rog xbox ally x20 case',mode='REVIEW',note='保留原词x20，型号及设备适配不明确；不擅自纠正型号。')
form('dog bath tub','宠物洗澡盆',r'dog bath tub', ['dog bath tub'])
form('kitchen island','厨房岛台',r'kitchen island', ['kitchen island','kitchen island with storage','kitchen island with seating'])
form('storage dining table','带储物餐桌',r'dining table with storage', ['dining table','expandable dining table'])
form('corner woodworking clamp','木工直角夹',r'corner clamps|corner clamp', ['corner clamps for woodworking','90 degree corner clamps'])
form('ratcheting locking pliers','棘轮锁紧钳',r'ratchet.*plier|ratcheting.*plier|vexxo 8 in 1 pliers', ['ratchet pliers'])
form('magnetic tool mat','磁性工具垫',r'magnetic.*(tool mat|mat for tools)|flexible magnetic tool mat', ['magnetic mat for tools','magnetic tool mat'])
form('whiskey smoker kit','威士忌烟熏套装',r'whiskey smoker kit', ['whiskey smoker kit with ice maker'])
form('night-light projector','星空夜灯投影仪',r'galaxy projector|night light projector|holiday projector|star projector|ocean projector|galaxy night light', ['galaxy night light','projector'],mode='REVIEW',note='电子/光学设备供电与合规资料未确认。')
form('heated chair','加热椅',r'heated.*chair|chairs.*heated', ['heated chair','electric heated chair'])
form('heated seat product','加热座椅/坐垫',r'heated.*seat|heat seat|seat warmer|chair warmer|heated.*pad',mode='REVIEW',note='保留座椅/坐垫混合形态；供电、电池、温控和具体结构未确认，不计数。')
form('stadium seat','体育看台座椅',r'stadium|bleacher', ['stadium seat cushion','thick cushion stadium seats'])
form('travel seat cushion','旅行坐垫',r'travel.*(seat cushion|cushion)|airplane.*seat cushion|seat cushion for airplane', ['airplane seat cushion','travel pillow'],mode='NOT_ELIGIBLE',note='普通坐垫，未返回差异化结构证据。')
form('illuminated magnifier','带灯放大镜',r'lupas con luz de aumento profesional|led illuminated magnifying glass', ['magnifying glass with light'],mode='REVIEW',note='带灯放大镜的供电/电池及具体形态未确认。')
form('magnifying loupe','珠宝放大镜',r'magnif|loupe|lupa para joyero', ['jeweler loupe','magnifying glass'])
form('rolling laundry basket','带轮洗衣篮',r'laundry.*(wheel|rolling|cart)|rolling laundry|hamper.*wheel', ['rolling laundry basket','laundry basket with wheels'],mode='NOT_ELIGIBLE',note='通用收纳篮，无明确差异化证据。')
form('paracord tensioner','伞绳张紧扣',r'paracord tensioner|rope tensioner', ['rope tensioner'],mode='NOT_ELIGIBLE',note='普通露营绳索张紧小配件，未返回结构或未满足用途差异证据，命中普通露营附件饱和项。')
form('parking-lot line striper','停车场划线机',r'striping machine|line striping|paint striping machine|paint striper|line painting machine|line painter|field line painter|court line tape machine',mode='REVIEW',note='机器是否电动、是否捆绑涂料/气雾罐及运输分类未确认。')
form('fantasy-football draft board','梦幻橄榄球选秀板',r'fantasy football draft board',mode='NOT_ELIGIBLE',note='用于赛季选秀的专用板，主要购买目的绑定选秀季。')
form('engraving pen','雕刻笔',r'engrav.*pen|engraver pen', ['engraving pen','engraving pen for metal'],mode='REVIEW',note='雕刻笔的电源、电池、刀头和适用材料未确认。')
form('game-night scorebook','游戏之夜记分册',r'game night score book',mode='PASS',note='通用纸质记分册，原词未见儿童专用或年份/节日限定。')
form('mini iron','迷你熨斗',r'\bmini iron\b',mode='REVIEW',note='加热电器，电源、温控与电气资料未确认。')
form('tablet computer','平板电脑',r'small tablet',mode='REVIEW',note='电池与无线电子设备，规格、运输与FCC资料未确认。')
form('sports referee costume','裁判服装',r'referee.*(costume|shirt)|soccer referee costume|jersey|jerseys|leather hat',mode='NOT_ELIGIBLE',note='传统服装/服装产品硬性排除，儿童服装还存在年龄相关资料缺口。')
form('costume utility belt','角色服饰工具腰带',r'(tactical|utility).*belt|cosplay utility belt',mode='NOT_ELIGIBLE',note='普通角色服装配饰，未返回材料、适配或构造差异证据，按基础服饰饱和项排除。')
form('pet toy leaf blower','儿童吹叶机玩具',r'kids leaf blower',mode='NOT_ELIGIBLE',note='明确儿童专用玩具；儿童产品检测/标签资料未确认。')
form('bat necklace','蝙蝠造型项链',r'bat necklace',mode='NOT_ELIGIBLE',note='常规主题首饰，未返回结构/设计差异证据；不因bat一词直接认定节日用品。')
form('fang costume accessory','假尖牙道具',r'^fangs$',mode='REVIEW',note='口腔接触配件，具体材料、固定方式及是否含胶黏剂未确认。')
# Below are concrete forms that primarily have explicit numerical failures.
basic=[
('glass fusing kiln','玻璃熔融窑炉',r'glass.*kiln|microwave kiln',()),
('glass cabochon','玻璃宝石片',r'glass cabochon',()),
('glass fusing mold','玻璃熔融模具',r'(glass fusing|fused glass) molds',()),
('glass fusing paint','玻璃熔融用颜料',r'glassline paint',()),
('sport playbook notebook','体育战术笔记本',r'playbook',()),
('coaching clipboard','教练战术夹板',r'clipboard|tactics board|hockey dry erase board',()),
('sport scoreboard','体育记分牌',r'scoreboard',()),
('softball lineup card','垒球阵容卡',r'line up cards softball',()),
('baseball dugout organizer','棒球休息区收纳架',r'dugout organizer',()),
('jewelry carving wax','首饰雕刻蜡',r'(modeling|jewelry|sculpting|carving) wax|lost wax casting kit',()),
('helium tank','氦气罐',r'helium.*tank|hellium tanks|elio para globos',()),
('inflation pump','充气泵',r'pump|inflator|inflador de globos|balloon blower|maquina para inflar globos|balloon machine',()),
('pump inflation needle','球类充气针',r'ball.*needles|air pump needles|ball pump needle',()),
('presta valve adapter','法式气嘴转接头',r'presta valve adaptor',()),
('water balloon','水气球',r'water balloons',()),
('balloon tying tool','气球打结器',r'balloon tie tool',()),
('inflatable advertising tube man','充气广告气模',r'inflatable tube man|sky dancer',()),
('cabinet lock','柜锁',r'cabinet lock',()),
('locking hasp and latch','锁扣搭扣',r'latch|\bhasp\b|hardware hasps|lock hinge|hinge lock|box clasp',('hardware latch',)),
('puck lock','圆饼锁',r'puck lock',()),
('lockout padlock','上锁挂牌安全锁',r'loto locks',()),
('clay texture mat','黏土纹理垫',r'texture mats for clay',()),
('sports whistle','体育口哨',r'whistle|wistle',()),
('sports referee flag','裁判旗',r'ref.*flag|football.*flag|penalty flag|volleyball.*flag|flag.*volleyball|line judge flag|cheer flags|soccer flags referee',()),
('sports corner flag','球场角旗',r'soccer corner flag|corner flag',()),
('soccer training pole','足球训练杆',r'soccer.*pole',()),
('portable team bench','便携球队长凳',r'soccer.*bench|team bench|bench chairs for sports|sideline bench',()),
('laundry basket','洗衣篮',r'laundry|hamper|clothes basket|cesta para ropa sucia',()),
('storage basket','收纳篮',r'basket|blanket storage',()),
('beading cord','串珠线绳',r'string|cord|twine|pony bead lacing',('beading cord',)),
('jewelry-making kit','首饰制作材料包',r'kumihimo bracelet kit|necklace making kit|pony beads kit',()),
('clay stamp','黏土印章',r'clay stamp',()),
('jeweler workbench','珠宝工作台',r'jewelers bench',()),
('metal letter stamp','字母数字金属印章',r'letter and number stamps',()),
('jeweler anvil','首饰制作小铁砧',r'jewelry anvil',()),
('fiberglass repair kit','玻璃纤维修补套件',r'fiberglass.*kit|gelcoat repair kit|gel coat.*kit',()),
('fabric repair tape and patch','织物修补贴片/胶带',r'(fabric|vinyl|canvas|nylon|tent|air mattress|clothing|clothes|awning|trampoline|bounce house|down jacket|wader).*(patch|tape|repair)|adhesive patches|adhesive fabric',()),
('fishing rod repair kit','钓竿修补套件',r'fishing rod repair kit',()),
('tent seam sealer','帐篷接缝密封剂',r'tent seam sealer',()),
('waterproofing spray','防水喷剂',r'dwr spray|dwr waterproofing',()),
('traffic and training cone','交通/训练标志锥',r'\bcones?\b|conos|poly spots|disc cones',()),
('agility training pole','敏捷训练杆',r'agility poles',()),
('floor marker','场地地面标记片',r'floor (dots|spots)|spot markers|poly dots|rubber dots|dots for spots',()),
('court floor tile','球场铺地片',r'court.*(tile|flooring)|basketball flooring|pickleball mat',()),
('court line tape and marker','球场标线套件',r'court.*marking kit|pickleball.*(lines|tape)|volleyball lines',()),
('survey stake','测量标记桩',r'survey (markers|stakes)|property.*markers',()),
('trail marker','步道标记牌',r'trail markers',()),
('marking paint','划线标记涂料',r'(striping|field|lot|marking|grass|turf|tree).*paint|paint.*marking|field chalk line marker',()),
('football down marker','橄榄球档数标志牌',r'football down marker',()),
('baseball base plug','棒垒球垒包孔塞',r'baseball base plugs',()),
('beads','串珠工艺珠',r'\bbeads\b|crimp beads|pearls|sequins|pony beads bulk',()),
('long needle-nose pliers','长尖嘴钳',r'long needle nose pliers|flat nose pliers',()),
('jewelry wire cutter','首饰剪线钳',r'flush cutter|wire cutters|jewelry wire cutters',()),
('seat cushion','坐垫',r'cushion|chair pad|chair pillow|seat cushions|sheepskin',()),
('chair cover','椅套',r'chair.*cover|seat covers.*chair',()),
('graphics-card support bracket','显卡防下垂支架',r'gpu.*(bracket|stand)',()),
('gutter screw','雨水槽螺钉',r'gutter screws',()),
('blind valance clip','百叶窗帘头固定夹',r'valance clips',()),
('post spike','立柱地钉',r'post spike',()),
('handrail bracket','扶手支架',r'handrail bracket',()),
('gate kit','门栏套件',r'gate kit',()),
('ironing board','熨衣板',r'ironing.*(board|table)|iron board|mesa.*planchar|burro.*planchar|tabla.*planchar|wall ironing board',()),
('ironing mat and cloth','熨衣垫及隔热布',r'ironing.*mat|pressing cloth',()),
('ring size adjuster','戒指尺寸调节套',r'ring size adjuster',()),
('bead and diamond-art storage organizer','串珠/钻石画收纳盒',r'(bead|diamond|dimond|rhinestone).*(storage|organizer|container|box|case)|beads organizer',()),
('small storage box','小型收纳盒',r'small.*(box|boxes|container|case)|plastic organizer box|craft.*(storage|organizer)|clear tackle box|jewelry storage box',()),
('beading needle','串珠针',r'bead.*needle|needle.*bead|lei.*needle|kandi needle|craft needles|long needles for crafts|big eye needle|spiral eye needle',()),
('bead spinner','串珠器',r'bead.*spinner|bead beader|beading machine|bead stringer',()),
('ball display stand','球类展示支架',r'(football|baseball|basketball|soccer|golf).*?(stand|holder|display|case)|ball (stand|holder|display)',()),
('sports ball storage rack','球类收纳架',r'ball.*(rack|storage)|rack.*ball|sports equipment organizer|golf.*organizer|golf.*storage',()),
('mesh ball bag','网状球袋',r'mesh ball bag|ball bags mesh',()),
('golf ball basket','高尔夫球篮',r'golf ball basket',()),
('volleyball cart','排球球车',r'volleyball cart',()),
('jewelry polishing cloth','珠宝抛光布',r'polish.*cloth|clean.*cloth|jewelry cloth|silver cloth|sunshine cloth|silver clothes',()),
('jewelry polishing chemical','珠宝抛光剂/湿巾',r'polish|tarnish remover|silver wipes|jewelry wipes|silver cleaning|jewelry cleaning wipes|microcrystalline wax|buffing bar',()),
('rock and jewelry tumbler','滚石/珠宝滚筒抛光机',r'tumbler|lapidary|faceting machine|rock polisher|jewelry polisher',()),
('laser engraving machine','激光雕刻机',r'laser|lazer|cnc machine|cnc router machine|engraving machine|engraver machine|wood cutter',()),
('sports scorebook','体育记分册',r'scorebook|score book|basketball stats book|wrestling scorebook',()),
('soccer referee card','足球裁判红黄牌',r'soccer red and yellow cards|volleyball cards',()),
('scorecard holder','记分卡夹',r'scorecard holder',()),
('tennis scorekeeper','网球计分器',r'tennis score keeper',()),
('hardware angle bracket','五金角码/支架',r'bracket|corner braces|mending plates|mounting plate|joist hangers|angle iron|hurricane straps',()),
('bead weaving loom','串珠织机',r'bead.*loom|loom.*bead|loom.*bracelet|bracelet loom|loom kit|small loom|telar para pulseras|kumihimo|macrame board',()),
('clothes folding board','衣物折叠板',r'clothes folding board|laundry folding board',()),
('laundry folding table','叠衣桌',r'laundry.*(table|station)',()),
('ironing-board holder','熨衣板挂架',r'ironing board.*(holder|hanger)|iron holder',()),
('art work mat and tray','工艺工作垫/托盘',r'art mat|craft mats|craft trays|painting station|puzzle sorting trays',()),
('jewelry wire','首饰金属线',r'\bwire\b|\bwires\b',()),
('hole plug and cap','孔塞及端盖',r'plug|hole.*cap|tubing.*cap|bolt covers|jet.*covers|screw covers|rubber end caps',('rubber plugs for holes',)),
('necklace charm','项链/钥匙扣挂饰',r'charms|locket|angel wings necklace|beaded necklace|cord necklace',()),
('kitchen linen set','厨房布艺套装',r'kitchen.*(towel|linen|rug set|mat set|set)|dish.*(towel|cloth)|dishtowels|oven mitt',()),
]
# Specific predicates precede broader ones to avoid mistaking a needle for a
# pump, a polishing cloth for a liquid, or a board holder for an ironing board.
priority=['pump inflation needle','sports corner flag','ironing-board holder','jewelry polishing cloth','rock and jewelry tumbler','beading needle','bead spinner','mesh ball bag','clothes folding board','fabric repair tape and patch','hole plug and cap']
basic.sort(key=lambda z:priority.index(z[0]) if z[0] in priority else len(priority))
for key,cn,rx,aliases in basic:form(key,cn,rx,aliases)

groups={}; unknown=[]
for r in A:
    k=norm(r['keyword'])
    hit=next((t for t in T if t['rx'].search(k)),None)
    if not hit:
        r['final_disposition']='历史已研究' if k in hist else '不可导入'
        r['final_reason']='历史关键词命中，跳过' if k in hist else '无法可靠归并具体产品形态：可能为宽词、品牌/型号、复合意图或语义不明；未生成方向键。'
        if k not in hist:
            if val(r['monthly_search_volume'])<=3000:r['final_reason']+=' monthly_search_volume='+r['monthly_search_volume']+'，不严格大于3000。'
            if val(r['search_result_top3_pages_new_product_3m_count_share'])<=12:r['final_reason']+=' search_result_top3_pages_new_product_3m_count_share='+r['search_result_top3_pages_new_product_3m_count_share']+'%，不严格大于12%。'
        unknown.append(r);continue
    r['family']=hit['form'];groups.setdefault(hit['form'],{'tax':hit,'rows':[]})['rows'].append(r)

records=[]; skipped=[]
season=re.compile(r'christmas|halloween|thanksgiving|easter|valentine|\bwinter\b|\bsummer\b|\bfall\b|\bholiday\b|\b202[6-9]\b|\b203\d\b|navidad',re.I)
banned=re.compile(r'\b(phone|iphone|smartwatch)\b|apple watch|galaxy watch',re.I)
custom=re.compile(r'personalized|custom names|monogram',re.I)
for family,g in groups.items():
    tax=g['tax'];rows=g['rows'];terms={norm(r['keyword']) for r in rows}|{norm(z) for z in tax['history']}
    hhit=sorted(x for x in terms if x in hist)
    # The specific family label is not itself historical evidence unless it is
    # an actual historical keyword, and aliases remain explicit in the audit.
    if hhit:
        why='历史同形态/同义词命中：'+' / '.join(hhit[:5])
        for r in rows:r['final_disposition']='历史已研究';r['final_reason']=why
        skipped.append({'family':family,'keywords':[r['keyword'] for r in rows],'reason':why});continue
    active=[r for r in rows if not season.search(r['keyword']) and not banned.search(r['keyword']) and not custom.search(r['keyword'])]
    numpass=[r for r in active if val(r['monthly_search_volume'])>3000 and val(r['search_result_top3_pages_new_product_3m_count_share'])>12]
    pool=numpass or active or rows
    rep=max(pool,key=lambda r:(val(r['monthly_search_volume']),val(r['search_result_top3_pages_new_product_3m_count_share']),norm(r['keyword'])))
    kw=rep['keyword'];m=val(rep['monthly_search_volume']);s=val(rep['search_result_top3_pages_new_product_3m_count_share'])
    mode=tax['mode']; reason=tax['note']
    if not active or banned.search(kw) or season.search(kw) or custom.search(kw):
        status='NOT_ELIGIBLE';reason='手机/私人定制/明确节日、季节或年份限定排除；触发词：'+kw
    elif mode=='NOT_ELIGIBLE':status='NOT_ELIGIBLE'
    elif m<=3000 or s<=12:
        status='NOT_QUALIFIED';fails=[]
        if m<=3000:fails.append(f'monthly_search_volume={rep["monthly_search_volume"]}，不严格大于3000')
        if s<=12:fails.append(f'search_result_top3_pages_new_product_3m_count_share={rep["search_result_top3_pages_new_product_3m_count_share"]}%，不严格大于12%')
        reason='；'.join(fails)
    elif mode=='PASS':status='EXCELLENT_CASE'
    else:status='REVIEW';reason=reason or '数值达标，但具体结构、配套内容或适用范围未由关键词接口确认，未计入目标。'
    if not reason:reason='当前两项数值条件通过，待后续复核。'
    date=rep.get('observed_at') or rep.get('query_date')
    # Only the source-provided product word is used for the core keyword. A
    # reviewed family translation does not change the scope of its metrics.
    rec={'direction_key':norm(kw+' | '+family),'keyword':kw,'chinese':tax['chinese'],'specific_product_form':family,'rules_version':'5.0-user-3000-12','marketplace':'US','query_time':date,'timestamp_precision':rep.get('timestamp_precision','request_result_observed_at'),'source_time_basis':rep.get('source_time_note','工具结果返回后记录的UTC执行时刻；不是接口市场快照日期。'),'source':'direction-selection / Sorftime US category_keywords','node_id':rep['node_id'],'page':rep['page'],'page_range':'1-3','category_path':rep['category_path'],'monthly_search_volume':rep['monthly_search_volume'],'search_result_top3_pages_new_product_3m_count_share':rep['search_result_top3_pages_new_product_3m_count_share'],'admission_status':status,'database_status':'避雷' if status in ('NOT_ELIGIBLE','NOT_QUALIFIED') else '待复核','eligible_for_count':status=='EXCELLENT_CASE','reason':reason,'aliases':list(dict.fromkeys(r['keyword'] for r in rows)),'keyword_evidence':rows,'gate_results':{'monthly_search_volume':'not_run' if status=='NOT_ELIGIBLE' else ('pass' if m>3000 else 'fail'),'search_result_top3_pages_new_product_3m_count_share':'not_run' if status=='NOT_ELIGIBLE' else ('pass' if s>12 else 'fail'),'new_product_sales_share':'not_run','p1_price':'not_run','p1_same_form':'not_run','competition':'not_run','trend':'not_run'}}
    records.append(rec)
    for r in rows:
        k=r['keyword'];rm=val(r['monthly_search_volume']);rs=val(r['search_result_top3_pages_new_product_3m_count_share'])
        if season.search(k) or banned.search(k) or custom.search(k):
            own_status='NOT_ELIGIBLE';own_reason='该原词明确命中手机/私人定制/节日季节年份排除：'+k
        elif mode=='NOT_ELIGIBLE':own_status='NOT_ELIGIBLE';own_reason=tax['note']
        elif rm<=3000 or rs<=12:
            own_status='NOT_QUALIFIED';parts=[]
            if rm<=3000:parts.append('monthly_search_volume='+str(rm)+'，不严格大于3000')
            if rs<=12:parts.append('search_result_top3_pages_new_product_3m_count_share='+str(rs)+'%，不严格大于12%')
            own_reason='；'.join(parts)
        else:own_status=status;own_reason=reason
        r['keyword_terminal_status']=own_status
        r['final_disposition']='已归并至新增方向（本词状态='+own_status+'）'
        r['final_reason']=own_reason;r['direction_key']=rec['direction_key']
records.sort(key=lambda r:({'EXCELLENT_CASE':0,'REVIEW':1,'NOT_QUALIFIED':2,'NOT_ELIGIBLE':3}[r['admission_status']],-val(r['monthly_search_volume']),-val(r['search_result_top3_pages_new_product_3m_count_share']),r['direction_key']))
for i,r in enumerate(records,1):r['candidate_id']=i
counts=Counter(r['admission_status'] for r in records)
(P/'final-records.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
(P/'history-groups-skipped.json').write_text(json.dumps(skipped,ensure_ascii=False,indent=2),encoding='utf-8')
(P/'queried-keywords-and-reasons.json').write_text(json.dumps(A,ensure_ascii=False,indent=2),encoding='utf-8')
cols=['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','category_path','final_disposition','final_reason','direction_key']
with (P/'queried-keywords-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(A)
with (P/'directions-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
    cols2=['candidate_id','keyword','chinese','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','admission_status','database_status','reason','direction_key']
    w=csv.DictWriter(f,fieldnames=cols2,extrasaction='ignore');w.writeheader();w.writerows(records)
print(json.dumps({'new_directions':len(records),'counts':counts,'skipped_families':len(skipped),'ungrouped_words':len(unknown),'records':[{'id':r['candidate_id'],'keyword':r['keyword'],'form':r['specific_product_form'],'status':r['admission_status'],'m':r['monthly_search_volume'],'s':r['search_result_top3_pages_new_product_3m_count_share'],'reason':r['reason']} for r in records]},ensure_ascii=False,indent=2))
