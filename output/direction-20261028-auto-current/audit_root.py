"""Audit root's current standardized observations without changing source values."""
import collections, datetime as dt, json, re, sys, unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8');RUN=Path(r'E:\10.5-脚本\output\direction-20261028-auto-current')
source=json.loads((RUN/'root-standard-records.json').read_text(encoding='utf-8-sig'))
raw=source['records'];hist=set(json.loads((RUN/'history-index.json').read_text(encoding='utf-8'))['normalized_terms'])
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(s or '')).lower()).strip()
def dec(v):
 try:
  n=Decimal(str(v));return n if n.is_finite() else None
 except (InvalidOperation,ValueError,TypeError):return None
F={}
def family(name,cn='n.a. — 未提供翻译',history=(),exclusion=None,review=None):
 F[name]={'form':name,'chinese':cn,'history_aliases':list(history),'exclusion':exclusion,'review':review};return name
# Only clear same-form synonyms are consolidated; distinct constructions stay separate.
for name,cn,history in [
 ('manual measuring wheel','手动滚轮测距尺',()),('digital measuring wheel','数字滚轮测距尺',()),
 ('carpentry square fence attachment','木工角尺定位靠山',()),('carpentry square','木工角尺',('carpenter square','combination square','framing square')),
 ('woodworking ruler','木工直尺',('woodworking rulers',)),('spirit level','气泡水平尺',('level','spirit level','torpedo level')),
 ('rifle scope bubble level','瞄准镜气泡水平仪',('rifle scope level',)),('picture hanging level tool','挂画找平工具',('picture hanging tool',)),
 ('string line level','挂线水平泡',('line level',)),('post level','立柱水平尺',()),('laser level mounting pole','激光水平仪支撑杆',('laser level pole stand','laser level tripod')),
 ('angle finder','角度测量器',('angle finder','digital angle finder')),('miter saw protractor','斜切锯角度规',()),('table saw miter gauge','台锯斜切导向规',()),
 ('bevel gauge','活动角度尺',()),('table saw setup gauge blocks','台锯设置量块',('setup blocks',)),('table saw alignment gauge','台锯校准量规',()),
 ('manual plumb bob','手动吊线锤',()),('medical goniometer','医疗关节角度测量器',()),('baseball shaped purse','棒球造型手包',()),
 ('shoe horn','鞋拔',('shoe horn','shoe spoon')),('boot jack','脱靴器',('boot jack',)),('shoe stretcher','扩鞋器',('shoe stretcher','shoe expander')),
 ('boot tray','靴鞋托盘',('boot tray','shoe tray')),('boot shaper holder','靴筒支撑架',('boot shapers','boot shaper')),
 ('shoe size measuring device','脚长鞋码测量尺',('shoe sizer','foot measuring device')),('shoe size conversion chart','鞋码换算表',('conversion shoe size chart',)),
 ('shoe crease protector','鞋头防折撑片',('shoe crease protector','anti crease shoe protector')),('boot toe protector','靴鞋鞋头保护件',('boot toe guard','boot toe protector','toe guards for shoes')),
 ('steel safety toe insert','钢制安全鞋头插片',('steel toe inserts','composite toe inserts')),('thong sandal toe cushion','人字拖夹脚缓冲垫',()),('shoe toe hole repair patch','鞋头破洞修补贴',('shoe repair patch',)),
 ('shoe travel bag','旅行鞋袋',('travel shoe bags',)),('shoe washing bag','洗鞋袋',()),('mesh laundry bag','网状洗衣袋',()),('shoe dryer','鞋靴烘干器',()),
 ('drawstring bag','抽绳袋',()),('packing storage bag','普通收纳袋',()),('handbag dust bag','手提包防尘袋',()),('boot storage bag','靴子收纳袋',()),('disposable shoe cover','鞋套',()),
 ('shoe decorative charms','鞋用装饰挂件',()),('decorative shoe clip','鞋用装饰夹',()),('boot decorative chain','靴子装饰链',()),('resin charms','树脂装饰件',()),
 ('wedding ring set','婚戒套装',('wedding ring sets',)),('white gold ring','白金戒指',()),
 ('bed mattress gap filler','床垫缝隙填充条',('bed gap filler',)),('mattress anti slide gripper','床垫防滑固定件',('mattress slide stopper','non slip mattress gripper')),
 ('mattress retention straps','床垫固定带',('mattress sheet corner holders',)),('bed mattress support','床垫支撑件',('under mattress support','bed slats')),
 ('adjustable bed frame','可调床架',('adjustable bed frame',)),('metal bed frame with headboard','带床头金属床架',('queen size bed frame with headboard','king metal bed frame')),
 ('bed frame side rails','床架侧边连接梁',()),('headboard for adjustable bed','可调床床头板',()),('recliner chair','躺椅',('recliner','manual recliner','power recliner','lift chair')),
 ('recliner pull handle','躺椅拉动把手',('recliner handle replacement','recliner cable replacement')),('recliner power supply','躺椅电源',('recliner power supply','electric recliner power cord')),
 ('recliner replacement spring','躺椅替换弹簧',()),('chair swivel plate','座椅旋转底盘',()),('zero gravity chair replacement cord','零重力椅替换弹力绳',()),
 ('under furniture pet blocker','家具底部宠物阻挡条',('under bed blocker','under couch blocker')),('sectional sofa connectors','组合沙发连接件',('sectional sofa connector','sofa connectors')),
 ('replacement sofa cushion','沙发替换坐垫',('couch cushion replacement','couch cushions','sofa cushion')),('sofa cushion support','沙发坐垫支撑件',('couch cushion support','sofa cushion support')),
 ('sofa cushion stuffing','沙发坐垫填充物',()),('sleeper sofa bed','可拉出式沙发床',('sofa bed','sleeper sofa')),('pet sofa bed','宠物沙发床',('cat bed',)),
 ('lawn chair replacement webbing','草坪椅替换编织带',()),('coffee table','茶几',()),('nesting tables','嵌套组合桌',()),('coffee and end table set','茶几与边桌组合',()),
 ('storage coffee table','带储物空间茶几',()),('nesting ottoman','嵌套脚凳',()),('ottoman footstool','脚凳',()),('side end table','边桌',()),('bedside nightstand','床头柜',('nightstand',)),
 ('console sofa table','沙发后方窄桌',('console table',)),('powered console table','带插座窄桌',()),('record player stand','唱机架',()),('vinyl record storage','黑胶唱片收纳件',()),
 ('bed tray table','床上托盘桌',('bed tray',)),('mini fridge stand','迷你冰箱支架',()),('lift top coffee table','升降台面茶几',()),('freestanding quilt rack','落地被毯展示架',()),
 ('blanket ladder','装饰毯梯',('blanket ladder',)),('folding room divider screen','折叠隔断屏风',()),('room divider curtains','隔断窗帘',()),
 ('ceiling curtain track','顶装窗帘轨道',('ceiling curtain track wall mount','wall mounted curtain track')),('room divider curtain rod','隔断窗帘杆',()),('room divider bookcase','书架隔断',()),
 ('wood decorative wall panel','木质墙面装饰板',('wood panel',)),('desk privacy panel','桌面隐私隔板',()),('retractable privacy screen','伸缩隐私屏风',()),('outdoor privacy screen','户外隐私屏风',()),
 ('entryway storage bench','玄关储物换鞋凳',()),('hall tree coat and shoe rack','衣帽鞋收纳架',()),('shoe storage rack','普通鞋架',()),('shoe storage cabinet','普通鞋柜',()),
 ('storage ottoman bench','储物脚凳',()),('storage chest','储物箱',()),('toy storage chest','儿童玩具收纳箱',()),('bedroom end of bed bench','床尾凳',()),('dining bench','餐凳',()),('breakfast nook table set','早餐角餐桌组合',()),
 ('acoustic guitar','木吉他',()),('classical nylon string guitar','古典尼龙弦吉他',()),('flamenco guitar','弗拉门戈吉他',()),('requinto guitar','高音小吉他',()),('nylon classical guitar strings','古典吉他尼龙琴弦',()),('flute','长笛',('flutes',)),('fishing rod','钓鱼竿',('fishing rod',))]:family(name,cn,history)
for n in ['digital measuring wheel']:
 F[n]['review']='电子构造、电池及所需运输/合规文件未确认'
F['medical goniometer']['exclusion']='医疗关节活动角度测量器的医疗器械分类/适用要求未确认'
F['shoe dryer']['review']='鞋靴烘干设备的供电/加热构造及所需文件未确认'
for n in ['mesh laundry bag','drawstring bag','packing storage bag','handbag dust bag','boot storage bag','disposable shoe cover','shoe decorative charms','decorative shoe clip','boot decorative chain','shoe washing bag','shoe storage rack','shoe storage cabinet','entryway storage bench','hall tree coat and shoe rack','storage ottoman bench','storage chest','vinyl record storage']:
 F[n]['exclusion']='普通收纳/鞋服配件形态，当前关键词未提供差异化用途或结构证据'
F['toy storage chest']['review']='儿童相关收纳箱适龄、结构安全及适用文件未确认'
F['pet sofa bed']['exclusion']='普通宠物床饱和形态，未见差异化证据'
F['powered console table']['review']='内置电源/插座结构及适用电气文件未确认'
F['bed frame side rails']['form']='bed rails'
F['bed frame side rails']['chinese']='床用边栏（具体形态待核）'
F['bed frame side rails']['review']='原词未区分床架连接梁与床边安全护栏，不能推定具体形态'
F['mattress retention straps']['history_aliases']=[]
F['mattress retention straps']['review']='床垫带未明确是床垫固定带、搬运带或床单角扣带，不能认定同形态'
F['toy storage chest']['exclusion']='儿童玩具收纳箱的适龄、结构安全及适用文件未确认'
F['blanket ladder']['form']='decorative wooden ladder'
F['blanket ladder']['chinese']='木质装饰梯'
# Helpers return family or explicit non-direction reason; no metric gets remapped.
def group(k,path):
 if re.search(r'phone|iphone|smartwatch|apple watch|galaxy watch',k):return None,'手机/智能手表及配件禁用'
 if re.search(r'halloween|christmas|\b202[6-9]\b|\bwinter\b|\bsummer\b',k):return None,'明显季节/节日/年份限定方向'
 if re.search(r'personalized|custom name|custom photo|monogram',k):return None,'私人定制方向禁用'
 if 'Ring Sizers' in path:
  if k=='ring conn':return None,'纯品牌/产品族宽词，不能把其指标重标为被动测码套件'
  if 'wedding ring' in k:return 'wedding ring set',None
  if k=='white gold ring':return 'white gold ring',None
  return None,'智能戒指/测码环历史家族或宽泛形态，需历史精确项核对'
 if 'Shoe Measuring' in path:
  return ('shoe size conversion chart',None) if 'chart' in k else ('shoe size measuring device',None)
 if 'Shoe Horns' in path:
  return ('boot jack',None) if any(s in k for s in ['boot jack','boot remover','cowboy boot remover','boot puller']) else ('shoe horn',None)
 if 'Shoe & Boot Trees' in path:
  if 'spray' in k:return None,'扩鞋喷雾成分/运输分类未知，复杂液体形态默认排除'
  if 'tray' in k:return 'boot tray',None
  if any(s in k for s in ['stretch','expand','widener']):return 'shoe stretcher',None
  if 'holder' in k:return 'boot shaper holder',None
 if 'Toe Guards' in path or 'Crease Protectors' in path:
  if 'cycling' in k:return None,'骑行保暖脚尖套属于传统服装/明显季节用途，排除'
  if any(s in k for s in ['thong','flip flop']):return 'thong sandal toe cushion',None
  if 'hole preventer' in k:return None,'鞋头破洞预防件未明确贴片或撑头形态，不能并入修补贴'
  if 'patch' in k:return 'shoe toe hole repair patch',None
  if any(s in k for s in ['steel toe','composite toe','safety toe']):return 'steel safety toe insert',None
  if any(s in k for s in ['crease','decreaser']):return 'shoe crease protector',None
  return 'boot toe protector',None
 if 'Shoe Bags' in path:
  if k in ['bag','wash bag','washing bag','two pack bag','ghost golf','travel shoes']:return None,'宽泛/品牌/不清晰产品形态，不能确立具体方向'
  if any(s in k for s in ['soccer shoes','hiking boot']):return None,'鞋靴属于传统服装产品禁用'
  if 'salt bags' in k:return None,'盐袋用途/材料及成分未确认，关键词形态不清'
  if 'dryer' in k and 'bag' not in k:return 'shoe dryer',None
  if 'dryer bag' in k:return None,'关键词无法区分加热设备与普通鞋袋，产品形态待核'
  if 'dust' in k:return 'handbag dust bag',None
  if 'underwear' in k:return 'packing storage bag',None
  if 'drawstring' in k:return 'drawstring bag',None
  if 'packing' in k or k=='storage bag':return 'packing storage bag',None
  if 'mesh' in k and 'shoe' not in k:return 'mesh laundry bag',None
  if 'cover' in k:return 'disposable shoe cover',None
  if any(s in k for s in ['washing','wash','laundry','cleaning']):return 'shoe washing bag',None
  if 'boot' in k:return 'boot storage bag',None
  return 'shoe travel bag',None
 if 'Shoe Decoration' in path:
  if any(s in k for s in ['costume','shoes','crocs kids','crocs for kids','croc boots','yellow crocs','purple crocs','spiderman crocs','lightning mcqueen crocs','hello kitty crocs','pokemon crocs','disney crocs','minecraft crocs','crocs spiderman','flip flop']):return None,'传统鞋服/儿童或角色品牌宽词，排除且不构造新形态'
  if 'pom pom' in k:return None,'装饰毛球为历史pom poms明显同义或宽泛材料，不新建方向'
  if 'boot chains'==k:return 'boot decorative chain',None
  if 'shoe clips'==k:return 'decorative shoe clip',None
  if 'resin charms'==k:return 'resin charms',None
  if 'shoe charm' in k or 'croc charm' in k or 'jibbitz' in k or 'charms for crocs' in k:return 'shoe decorative charms',None
  return None,'角色/纯品牌/宽泛装饰词或跨形态用途不明，不确立具体方向'
 if 'Carpentry Squares' in path:
  if 'fence' in k:return 'carpentry square fence attachment',None
  if k=='woodworking ruler':return 'woodworking ruler',None
  return 'carpentry square',None
 if 'Measuring Wheels' in path:
  if k in ['wheeler professional increments accurate readings','land measuring tool']:return None,'无具体产品形态或不完整文案词'
  return ('digital measuring wheel',None) if 'digital' in k else ('manual measuring wheel',None)
 if 'Levels' in path:
  if k in ['水','level 16','stabila','level lock','level lock pro','no dog level']:return None,'纯品牌/混合意图/产品形态不明确，不确立具体方向'
  if 'laser level pole' in k:return 'laser level mounting pole',None
  if 'picture' in k:return 'picture hanging level tool',None
  if 'scope' in k:return 'rifle scope bubble level',None
  if k in ['line level','string level','string line level']:return 'string line level',None
  if k=='post level':return 'post level',None
  if 'angle' in k:return 'angle finder',None
  if 'light up' in k:return None,'带照明水平尺的供电及文件未确认，复杂电子形态排除'
  if 'laser' in k:return 'angle finder',None
  return 'spirit level',None
 if 'Construction Protractors' in path:
  if k in ['hongdui','angle craft','angle','wood finder','level lock pro','smart level','picket master pro','level mate pro']:return None,'品牌/宽泛词/混合用途不明，不确立具体方向'
  if 'goniometer' in k:return 'medical goniometer',None
  if 'baseball purse'==k:return 'baseball shaped purse',None
  if 'mitre saw'==k:return None,'历史miter saw明显同义，不作为新方向'
  if 'miter gauge' in k:return 'table saw miter gauge',None
  if 'miter saw' in k or 'mitre saw' in k:return 'miter saw protractor',None
  if k in ['bevel gauge','t bevel']:return 'bevel gauge',None
  return 'angle finder',None
 if 'Saw Gauges' in path:
  if 'stair' in k:return None,'楼梯定位规/楼梯踏步测量模板历史家族明显同义'
  if 'alignment' in k:return 'table saw alignment gauge',None
  if k in ['table saw gauge','woodworking spacers']:return None,'台锯量规/木工垫块原词未明确构造，不能与校准量规或设置量块直接合并'
  if any(s in k for s in ['block','setup bars','spacers']):return 'table saw setup gauge blocks',None
  return None,'纯品牌或无明确具体量规形态'
 if 'Plumb Bobs' in path:
  if 'sims' in k:return None,'虚拟角色装饰混合意图，不明确为测量工具'
  if k in ['plumb','plumbs']:return None,'宽泛词无确定吊锤形态'
  if 'laser' in k:return None,'激光吊线设备供电及文件未确认，复杂电子形态排除'
  return 'manual plumb bob',None
 if 'Bed Replacement Parts' in path:
  if k=='bedjet':return None,'纯品牌词，不能推定具体配件形态'
  if 'gap filler' in k:return 'bed mattress gap filler',None
  if 'gripper' in k:return 'mattress anti slide gripper',None
  if 'straps' in k:return 'mattress retention straps',None
  if k=='mattress support':return 'bed mattress support',None
  if k=='headboard for adjustable bed':return 'headboard for adjustable bed',None
  if 'rail' in k:return 'bed frame side rails',None
  if 'adjustable' in k:return 'adjustable bed frame',None
  if 'bed frame' in k:return 'metal bed frame with headboard',None
 if 'Recliner Replacement Parts' in path:
  if k in ['standing desk replacement parts','hand chair','zbpower zb-a290020-u']:return None,'泛配件/型号/形态不明，不能确立具体方向'
  if 'power' in k and any(s in k for s in ['pack','supply','cord']):return 'recliner power supply',None
  if 'handle' in k:return 'recliner pull handle',None
  if 'springs' in k:return 'recliner replacement spring',None
  if 'replacement cord' in k:return 'zero gravity chair replacement cord',None
  if 'swivel plate'==k:return 'chair swivel plate',None
  return 'recliner chair',None
 if 'Sofa Replacement Parts' in path:
  if 'blocker' in k or 'stopper' in k:
   if 'countertop' in k:return None,'猫咪台面阻拦产品形态/材料及声光电或化学驱避用途不明确'
   return 'under furniture pet blocker',None
  if 'connector' in k:return 'sectional sofa connectors',None
  if 'stuffing' in k or k=='couch stuffing':return 'sofa cushion stuffing',None
  if 'webbing' in k:return 'lawn chair replacement webbing',None
  if 'pull out sofa' in k:return 'sleeper sofa bed',None
  if 'pet couch'==k:return 'pet sofa bed',None
  if 'support' in k:return 'sofa cushion support',None
  if 'cushion' in k or 'pad' in k:return 'replacement sofa cushion',None
  return None,'沙发配件/维修套装混合形态，具体构成不明'
 if 'Nesting Tables' in path:
  if 'kid friendly' in k:return None,'儿童使用指向及桌体安全证据未确认'
  if 'ottoman' in k:return ('nesting ottoman',None) if 'nesting' in k else ('ottoman footstool',None)
  if 'storage' in k:return 'storage coffee table',None
  if 'nest' in k or 'stackable' in k:return 'nesting tables',None
  if any(s in k for s in ['set','and end','and side','with end','with side']):return 'coffee and end table set',None
  return 'coffee table',None
 if 'End Tables' in path:
  if k in ['furniture','living room furniture','home sofa living room']:return None,'宽泛家具/空间用语，不确立具体方向'
  if k=='cat bed':return 'pet sofa bed',None
  if k=='flute':return 'flute',None
  if 'record player' in k:return 'record player stand',None
  if 'vinyl record storage'==k:return 'vinyl record storage',None
  if 'outlet' in k:return 'powered console table',None
  if 'mini fridge' in k:return 'mini fridge stand',None
  if 'lift top' in k:return 'lift top coffee table',None
  if any(s in k for s in ['bed table','bed desk','tv tray']):return 'bed tray table',None
  if any(s in k for s in ['nightstand','night stand','bedside','bed side','mesa de noche']):return 'bedside nightstand',None
  if any(s in k for s in ['sofa table','console','entry','behind couch','behind the couch']):return 'console sofa table',None
  if 'coffee' in k:return 'coffee table',None
  if 'desk' in k:return None,'小桌/书桌关键词不清，不能确立相同产品形态'
  return 'side end table',None
 if 'Closet Quilt' in path:return ('blanket ladder',None) if 'ladder' in k else ('freestanding quilt rack',None)
 if 'Room Dividers' in path:
  if 'track' in k:return 'ceiling curtain track',None
  if 'curtain rod' in k:return 'room divider curtain rod',None
  if 'curtain' in k or 'cortina' in k:return 'room divider curtains',None
  if 'wall panel' in k:return 'wood decorative wall panel',None
  if 'desk privacy' in k:return 'desk privacy panel',None
  if 'retractable' in k:return 'retractable privacy screen',None
  if 'outdoor' in k or 'outside' in k:return 'outdoor privacy screen',None
  if 'shelf' in k or 'shelves' in k or 'bookcase' in k:return 'room divider bookcase',None
  if k in ['partition','divider','wall curtains']:return None,'宽泛隔断/墙体用语，具体形态未建立'
  if any(s in k for s in ['folding','screen','biombos','accordion','japanese']):return 'folding room divider screen',None
  return None,'隔断宽词未明确屏风、固定墙板、帘或书架形态，不将其指标缩窄为折叠屏风'
 if 'Storage Benches' in path or 'Hall Trees' in path:
  if k=='fishing pole':return 'fishing rod',None
  if k in ['entryway','entry way','bedroom storage','entryway furniture','mud room storage furniture','entryway storage','mudroom storage','entry way decor','recibidor de entrada casa']:return None,'宽泛收纳/空间用语，未建立具体形态'
  if k=='toy storage':return None,'儿童收纳宽词未明确箱体或柜体，不确立具体形态'
  if 'toy' in k:return 'toy storage chest',None
  if k=='breakfast nook':return None,'早餐角为空间宽词，不能推定餐桌套装形态'
  if 'breakfast nook' in k:return 'breakfast nook table set',None
  if 'dining' in k:return 'dining bench',None
  if any(s in k for s in ['end of bed','bedroom bench','bed bench']):return 'bedroom end of bed bench',None
  if 'ottoman' in k:return ('storage ottoman bench',None) if 'storage' in k else ('ottoman footstool',None)
  if any(s in k for s in ['chest','trunk']):return 'storage chest',None
  if 'coat' in k or 'hall tree' in k or 'hooks' in k:return 'hall tree coat and shoe rack',None
  if 'cabinet' in k:return 'shoe storage cabinet',None
  if 'bench' in k or 'mudroom bench' in k:return 'entryway storage bench',None
  if 'shoe' in k or 'zapatera' in k or 'backpack' in k:return 'shoe storage rack',None
  return None,'宽泛家具/收纳用语，具体形态不明'
 if 'Classical & Nylon-String Guitars' in path:
  if 'kids' in k:return None,'儿童用乐器适龄和适用测试文件未确认'
  if k=='cordoba' or re.fullmatch(r'cordoba (c5|mini ii)',k):return None,'纯品牌/型号词，不能独立确定新形态'
  if 'silent' in k:return None,'静音电子吉他供电及文件未确认'
  if 'strings' in k:return 'nylon classical guitar strings',None
  if 'flamenco' in k:return 'flamenco guitar',None
  if 'requinto' in k:return 'requinto guitar',None
  if any(s in k for s in ['class','clasica','nylon','spanish','c40']):return 'classical nylon string guitar',None
  if 'acoustic' in k or 'acustica' in k:return 'acoustic guitar',None
  return None,'吉他宽词/尺寸/品牌未明确木吉他或电吉他，不把其指标缩窄为木吉他'
 return None,'未明确产品形态，保留待复核且不建立可导入新方向'
# Prefer a traceable latest observation for each exact keyword.
by=collections.defaultdict(list)
for r in raw:by[norm(r['keyword'])].append(r)
selected={k:sorted(v,key=lambda r:(bool(r.get('query_date')),str(r.get('query_date') or ''),str(r.get('node_id')),int(r.get('page') or 0)))[-1] for k,v in by.items()}
audit=[];groups=collections.defaultdict(list)
for k,r in selected.items():
 a={'keyword':r['keyword'],'monthly_search_volume':r.get('monthly_search_volume'),'search_result_top3_pages_new_product_3m_count_share':r.get('search_result_top3_pages_new_product_3m_count_share'),'node_id':r.get('node_id'),'page':r.get('page'),'query_date':r.get('query_date'),'source_path':r.get('path'),'observations':len(by[k]),'eligible_for_count':False,'group':None,'history_match':None}
 vol=dec(r.get('monthly_search_volume'));share=dec(r.get('search_result_top3_pages_new_product_3m_count_share'))
 fail=[]
 if vol is None or share is None or (share is not None and not 0<=share<=100):a['numeric_status']='pending';a['numeric_reason']='必需字段缺失/无效，保留原值'
 else:
  if vol<=1000:fail.append('monthly_search_volume='+str(r['monthly_search_volume'])+'不严格大于1000')
  if share<=15:fail.append('search_result_top3_pages_new_product_3m_count_share='+str(r['search_result_top3_pages_new_product_3m_count_share'])+'不严格大于15%')
  a['numeric_status']='fail' if fail else 'pass';a['numeric_reason']='；'.join(fail) if fail else '两项数值条件通过'
 if k in hist:
  a.update(status='HISTORY_SKIP',reason='历史标准关键词已研究；不论旧结论跳过',history_match=k,include_in_database=False);audit.append(a);continue
 form,why=group(k,r.get('path',''));a['group']=form
 if form:
  f=F[form];hit=next((v for v in f['history_aliases'] if norm(v) in hist),None)
  if hit:
   a.update(status='HISTORY_SKIP',reason='与已研究具体形态明显同义',history_match=hit,include_in_database=False)
  else:
   a['include_in_database']=bool(r.get('query_date'))
   if not r.get('query_date'):a.update(status='REVIEW',reason='缺少真实可归因调用时间，不可导入')
   elif f['exclusion']:a.update(status='NOT_ELIGIBLE',reason=f['exclusion'])
   elif a['numeric_status']=='fail':a.update(status='NOT_QUALIFIED',reason=a['numeric_reason'])
   elif f['review']:a.update(status='REVIEW',reason=f['review'])
   elif a['numeric_status']=='pending':a.update(status='REVIEW',reason=a['numeric_reason'])
   else:a.update(status='EXCELLENT_CASE — 规则筛选达标，待复核',reason='无历史/禁用命中，两项数值通过',eligible_for_count=True)
   if a['include_in_database']:groups[form].append((r,a))
 else:a.update(status='NOT_ELIGIBLE',reason=why,include_in_database=False)
 audit.append(a)
# Group representatives are actual keyword rows; their metrics remain unmodified.
records=[]
paused={k:'not_run' for k in ['new_product_sales','p1_price','relevance','competition','trend']}
for form,pairs in groups.items():
 rep,aa=max(pairs,key=lambda t:(dec(t[0].get('monthly_search_volume')) or Decimal('-1'),str(t[0].get('query_date') or '')))
 f=F[form];aliases=list(dict.fromkeys(r['keyword'] for r,a in pairs if norm(r['keyword'])!=norm(rep['keyword'])))
 record={k:rep.get(k) for k in ['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','query_date','path','source_time_basis','request_started_at']}
 record.update({'direction_key':norm(rep['keyword'])+' | '+f['form'],'chinese':f['chinese'],'aliases':aliases,'rules_version':'5.0','admission_status':aa['status'],'eligible_for_count':aa['eligible_for_count'],'database_status':'避雷' if aa['status'] in ['NOT_ELIGIBLE','NOT_QUALIFIED'] else '待复核','source_skill':'direction-selection V5.0','source':'Sorftime US category_keywords','source_page':f"category_keywords(node_id={rep.get('node_id')},page={rep.get('page')}); 同一关键词前三页近3个月新品数占比原字段",'page_range':'keyword metric scope: search_result_top3_pages; category keyword discovery pages1-3','reason':aa['reason'],'risk_notes':f['review'],'gate_results':dict(paused,monthly_search='fail' if (dec(rep.get('monthly_search_volume')) or 0)<=1000 else 'pass',new_product_count='fail' if (dec(rep.get('search_result_top3_pages_new_product_3m_count_share')) or 0)<=15 else 'pass'),'metric_scope_note':'两个原指标仅属于代表关键词；aliases不相加、不赋予代表词指标','alias_observations':[{k:r.get(k) for k in ['keyword','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','node_id','page','query_date']} for r,a in pairs if norm(r['keyword'])!=norm(rep['keyword'])]})
 records.append(record)
counts=collections.Counter(a['status'] for a in audit);rs=collections.Counter(r['admission_status'] for r in records)
result={'summary':{'source_rows':len(raw),'unique_keywords':len(selected),'history_term_count':len(hist),'source_missing_query_date_rows':sum(not r.get('query_date') for r in raw),'audit_status_counts':dict(counts),'new_direction_groups':len(records),'new_group_status_counts':dict(rs),'found':sum(r['eligible_for_count'] for r in records),'pending_verification':sum(r['admission_status']=='REVIEW' for r in records),'failed_or_excluded_groups':sum(r['admission_status'] in ['NOT_ELIGIBLE','NOT_QUALIFIED'] for r in records),'database_written':False,'metrics_preserved':True},'keywords':audit,'notes':['数值失败按代表原词记录；同义各词原指标在alias_observations分别保留，不合计或转移。','历史命中优先跳过；电子/儿童/医学等状态并非违规结论。','纯品牌/宽泛词及无法确认具体形态的项有审核记录但不建立数据库方向。','首20条缺真实调用时间未推补；仅有另一真实来源时按对应真实来源选取。']}
(RUN/'root-audited-records.json').write_text(json.dumps({'records':records},ensure_ascii=False,indent=2),encoding='utf-8')
(RUN/'root-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result['summary'],ensure_ascii=False))
for r in records:print(r['keyword']+' | '+r['direction_key']+' | '+r['admission_status'])
