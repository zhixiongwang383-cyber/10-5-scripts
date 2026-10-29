import json,re,unicodedata
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
root=Path("E:/10.5-脚本/output/direction-20261028-auto-current")
src=json.loads((root/"industrial-records.json").read_text(encoding="utf-8"))
h=json.loads((root/"history-index.json").read_text(encoding="utf-8"))
norm=lambda s:re.sub(r"\s+"," ",unicodedata.normalize("NFKC",str(s or "")).lower()).strip()
hist=set(map(norm,h["normalized_terms"]))
defs={}
rules=[]
def add(g,zh,pattern,excluded=None,risk=None):
 defs[g]={"chinese":zh,"excluded":excluded,"risk":risk}
 rules.append((g,re.compile(pattern,re.I)))
# Most specific forms first; sizes, colors, compatible models remain aliases.
add("halloween decorative cloth","万圣节装饰网布",r"halloween|creepy cloth|spooky (?:cloth|fabric)|black spider web", "明显万圣节专用装饰")
add("gauze textile material","纱布织物原料",r"^(?!.*halloween).*(?:gauze fabric|^black gauze$)")
add("faraday shielding fabric","电磁屏蔽织物",r"faraday fabric",risk="材料屏蔽宣称及使用场景未复核")
add("nonwoven geotextile fabric","无纺土工布",r"non.?woven geotextile")
add("aramid fabric material","芳纶织物材料",r"kevlar fabric",risk="原词含品牌，材料与防护宣称未复核")
add("sheer draping fabric","垂挂薄纱织物",r"sheer fabric for draping")
add("shirt retail display stand","衬衫陈列支架",r"shirt display stand")
add("full size torso doll","全尺寸躯干人偶",r"full size torso doll",risk="陈列/成人/玩具实际用途和年龄定位未确认")
add("detachable garment sleeves","服装可拆卸袖子",r"detachable.*sleeve","传统服装组成/穿着产品")
add("detachable shirt collar","假领/可拆卸衬衫领",r"collar|dick(?:ey|ie|y|ies)|cuellos?|cuello","普通服装领部穿着件")
add("sleeve holding bands","袖口固定带",r"sleeve (?:holder|band|garter)",risk="普通服装配件，未取得差异化证据")
add("shirt stay straps","衬衫固定带",r"shirt stay",risk="普通服装配件，未取得差异化证据")
add("hairdressing training mannequin head","美发训练头模",r"(?:human|real) hair.*mannequin|barber mannequin")
add("eyelash practice mannequin","睫毛练习头模",r"lash mannequin")
add("display mannequin head","陈列人台头模",r"mannequin head|head mannequin")
add("silicone display feet","硅胶仿真脚展示模型",r"silicone feet|fake feet",risk="实际使用场景与材料/年龄用途不明")
add("plastic display hands","塑料手部展示模型",r"plastic hands",risk="具体用途与年龄定位不明")
add("inflatable display mannequin","充气陈列人台",r"inflatable (?:mannequin|body)",risk="陈列/道具实际形态待复核")
add("sewing dress form","缝纫裁衣人台",r"dress form|sewing mannequin|mannequin for sewing|adjustable mannequin|dress mannequin")
add("mannequin support stand","人台支撑底座",r"mannequin stand")
add("retail clothing mannequin","服装陈列人台",r"mannequin|maniqu|manequin|manequins|manikin|manican|dummy prop|fashion mannequin|clothes mannequin|clothing mannequin")
add("electrical outlet leveling spacers","电源插座找平垫片",r"(?:outlet|wall plate|wall socket|receptacle).*(?:spacer|shim|leveling)|(?:spacer|shim).*(?:outlet|wall plate)",risk="电气安装适配性待复核")
add("electrical outlet repair insert","松动插座修复嵌件",r"snug plugs|loose outlet plug fix|outlet plug tightener",risk="修复件具体形态、电气适配与安全分类不明")
add("recessed electrical wall outlet","嵌入式墙面电源插座",r"recessed wall outlet",risk="电气额定值与安全文件不明")
add("electrical box extender","电气接线盒延伸框",r"(?:outlet|electrical) box extender",risk="具体材料与电气安装适配未复核")
add("electrical outlet wall plate","墙面插座盖板",r"outlet plate|outlet wall plate|wall plates for electrical outlets",risk="电气安装适配未复核")
add("tile spacing and leveling supplies","瓷砖间距/找平配件",r"tile.*(?:spacer|leveling)|(?:spacer|leveling).*tile")
add("deck board straightening tool","露台木板校直工具",r"deck board straight")
add("curtain rod spacers","窗帘杆垫距件",r"curtain spacer",risk="具体结构未复核")
add("frame spacing inserts","框架间隔垫件",r"frame spacer",risk="具体框架用途未复核")
add("hardware screw spacers and standoffs","螺钉间隔柱/垫距件",r"standoff|spacers for screws|plastic spacers|nylon spacers")
add("rodent barrier caulk","防鼠封堵胶",r"caulk.*rodent|rodent.*caulk","鼠害控制与化学混合物分类/成分未明")
add("rodent exclusion fill fabric","防鼠封堵纤维材料",r"xcluder.*fabric|excluder.*rodent","鼠害控制用途分类未明")
add("copper mesh packing material","铜网/铜丝团填充材料",r"copper mesh|copper wool|cooper mesh",risk="来源词含鼠害控制用途，分类未复核")
add("mask mesh material","面罩用网布材料",r"mesh for mask|mesh.*mask",risk="面罩用途及是否涉及防护宣称不明")
add("terrarium mesh material","爬宠箱网材",r"terrarium mesh")
add("window weep hole cover","窗户排水孔盖",r"weep hole cover")
add("mesh ventilation cover","网状通风口盖",r"vent.*(?:cover|mesh|screen)|mesh vent",risk="部分词含虫鼠阻隔用途，分类/具体结构未复核")
add("aluminum mesh sheet","铝网材料",r"aluminum.*(?:mesh|screen)")
add("pvc mesh material","PVC网材",r"pvc mesh")
add("stainless steel mesh material","不锈钢网材料",r"stainless steel.*(?:mesh|screen|cloth)")
add("expanded metal mesh sheet","拉伸金属网板",r"expanded.*(?:metal|sheet)|steel mesh sheet")
add("pvc sheet material","PVC板材",r"pvc sheet")
add("wire mesh and hardware cloth","金属丝网/五金网布",r"wire mesh|hardware cloth|chicken wire|steel mesh|metal mesh|metal screen|rodent mesh|mesh wire|mesh.*wire cloth",risk="部分来源词含虫鼠阻隔宣称")
add("self adhesive foam sheet","背胶泡棉片/垫材",r"(?:self adhesive|adhesive).*foam|foam.*adhesive",risk="背胶材料构成未复核")
add("case foam insert","箱包内衬泡棉",r"foam insert")
add("eva craft foam","EVA手工泡棉",r"eva foam|craft foam|foam.*craft|cosplay foam|foam for cosplay")
add("neoprene sheet material","氯丁橡胶片/布",r"neoprene")
add("polyethylene foam sheet","聚乙烯泡棉片",r"polyethylene foam|pe foam")
add("foam board material","泡沫板材",r"foam.*board|board.*foam")
add("roll bar padding","防滚架包覆垫材",r"roll bar padding",risk="车辆适配与安全用途未复核")
add("foam cushioning material","泡棉缓冲片/卷材",r"foam|polyfoam|poron",risk="原料成分/结构与用途未复核")
add("cork sheet and roll material","软木片/卷材",r"cork")
add("wooden dowel rods","木销棒",r"dowel")
add("loose wood tenons","浮动榫/木榫片",r"(?:loose|domino|festool).*tenon")
add("wood leveling shims","木制找平垫片",r"(?:cabinet|wood).*shim|wood wedge")
add("tenon joining tool","榫接工具",r"tenon joiner",risk="具体手动/电动结构不明")
add("timber post base bracket","木立柱底座/固定支架",r"\d+x\d+ post (?:base|anchor|bracket)")
add("timber post cap","木立柱端帽",r"post cap")
add("pergola bracket kit","凉棚连接支架套件",r"pergola.*(?:bracket|kit)",risk="结构承重适配未复核")
add("gpu support bracket","显卡支撑件",r"gpu support")
add("hunting stand support bracket","狩猎台支撑连接件",r"deer stand bracket|shooting-platform",risk="高处承重与狩猎用途安全分类未复核")
add("container roof mounting bracket","集装箱屋顶安装支架",r"shipping container roof bracket",risk="结构承重适配未复核")
add("shipping container","运输集装箱",r"^shipping container$",risk="具体尺寸、交付及形态未复核")
add("raised garden bed","高架种植床",r"^raised bed$",risk="具体材质与结构未复核")
add("fence posts","围栏立柱",r"^fence post$|^t post$")
add("metal u bracket","U形金属支架",r"^u bracket$")
add("gutter mounting clips","雨水槽固定挂钩/夹件",r"gutter (?:hanger|clip)")
add("door barricade brace","门阻挡加固器",r"door barricade|^barricade$",risk="安全用途结构适配未复核")
add("sawhorse bracket","锯马连接支架",r"sawhorse bracket")
add("strut channel mounting hardware","槽钢安装配件",r"unistrut hardware")
add("strut channel","支撑槽钢",r"strut channel")
add("heat set threaded insert tips","热熔螺母安装头",r"heat set insert tips")
add("heat set insert installation tool","热熔螺母安装工具/压具",r"heat.*(?:insert).*?(?:press|tool)|heat insert press",risk="手动/带电工具形态未确认")
add("heat set threaded inserts","热熔螺纹嵌件",r"heat.*insert")
add("3d printer screw kit","3D打印机螺钉套件",r"3d print.*(?:screw|screw kit)")
add("threaded inserts","螺纹嵌件",r"threaded insert|thread repair insert")
add("thread repair kit","螺纹修复套件",r"helicoil|heli coil|thread repair kit")
add("muzzle brake or compensator","枪口制退/补偿装置",r"muzzle brake|linear compensator|compensator","可能涉及受限器材适配，分类与准入未明")
add("threaded adapter fitting","螺纹转换接头",r"thread adapter|thread adapters|to.*(?:adapter|3/4|5/8)|(?:1/2|5/8|3/4).*adapter|suppressor adapter",risk="来源词含suppressor adapter，具体适配用途与机械/受限器材分类未明")
add("thread protector cap","螺纹保护帽",r"thread protector",risk="实际保护对象及适用分类未明")
add("retail price label roll","标价机标签纸卷",r"(?:gun|monarch|perco|dennison).*label|price gun sticker")
add("manual retail tag attacher","服装吊牌打标枪",r"retail tag gun")
add("date label gun","日期标签枪",r"date gun")
add("manual retail price gun","手动标价机",r"label gun|price (?:label |sticker )?gun|etiquetadora")
add("digital price label","电子价签",r"digital price tag",risk="电子/RF构成及文件未明")
add("yard sale sign","庭院售卖标识牌",r"(?:garage|yard|yardsale) sale sign|garage sale sign|yard sale sign")
add("retail price stickers","标价贴纸",r"(?:price|pricing|sale|sales|sold).*(?:sticker|label)|(?:sticker|label).*(?:price|pricing)|garage sale sticker|yard sale sticker")
add("retail price tags","零售价格吊牌",r"(?:price|pricing|sale|sales).*tag|jewelry.*tag|etiquetas para precios|garage sale tag")
add("shopping basket","零售购物篮",r"(?:shopping|grocery).*basket|plastic basket with handles|blue plastic basket")
add("milk crate","塑料周转筐",r"milk crate",risk="普通收纳/周转筐无差异化证据")
add("adjustable appliance roller base","可调家电搬运滚轮底架",r"adjustable appliance roller")
add("caster wheels","家具/家电脚轮",r"caster|castors|appliance wheel|adhesive wheel|mini wheel|table wheel|roller.*appliance|rolling appliance|wheels for (?:table|furniture)|small appliance wheel|rolling wheels",risk="具体承载/安装适配未复核")
add("ball transfer roller","滚珠转运单元",r"ball bearing roller")
add("medal display hanger","奖牌陈列挂架",r"medal")
add("rotating retail display stand","旋转零售展示架",r"rotating display|spinning display|turning display",risk="手动/带电结构不明")
add("tiered display stand","阶梯式展示台",r"tiered display")
add("card display rack","明信片/贺卡陈列架",r"card display|greeting card|postcard display")
add("handbag display stand","手提包展示架",r"purse|bag (?:rack|stand)|tote rack")
add("cotton candy display stand","棉花糖包装展示架",r"cotton candy stand")
add("keychain display holder","钥匙扣陈列架",r"keychain.*display")
add("sticker display stand","贴纸陈列架",r"sticker display stand")
add("shopping bag holder","购物袋支架",r"shopping bag holder",risk="具体零售/收纳用途形态未明")
add("snack display rack","零食陈列架",r"snack|chip rack|candy holder",risk="普通陈列收纳款未取得差异化证据")
add("retail display shelving","零售展示货架",r"retail display shelves|retail display rack|display shelves for vendor|display racks for vendor")
add("table saw stand","台锯支架",r"table saw.*stand|rolling table saw stand")
add("miter saw stand","斜切锯支架",r"miter|mitre|^saw stand$")
add("woodworking outfeed roller stand","木工出料滚轮支架",r"roller|outfeed|table saw extension",risk="承载与安装适配未复核")
add("duct mounting strap","风管固定带",r"duct strapping")
add("strap roller tool","捆扎带滚压工具",r"strap roller tool",risk="具体手动工具形态未复核")
add("replacement fan control knob","风扇替换旋钮",r"fan knobs replacement")
add("spring loaded pull pin","弹簧定位拉销",r"spring loaded pull pin")
add("key blanks","未加工钥匙坯",r"blank keys|key blanks")
add("machine key stock","机械键条",r"key stock")
add("keyhole cover","钥匙孔盖",r"keyhole cover")
groups=defaultdict(list);mapping=[]
for r in src["records"]:
 k=norm(r["keyword"]);g=next((g for g,pat in rules if pat.search(k)),None)
 if k in ["white collar","collars","dickey","mesh","spacers"]:
  g=None
 if g:
  groups[g].append(r)
 else:
  mapping.append({"keyword":r["keyword"],"include_in_database":False,"reason":"历史词" if k in hist else "宽词/纯品牌/规格片段/用途不能唯一确定具体产品形态","node_id":r["node_id"],"page":r["page"]})
out=[];skipped=[]
for g,rr in groups.items():
 defn=defs[g]
 matched=[r["keyword"] for r in rr if norm(r["keyword"]) in hist]
 obvious_synonyms={"foam board material":["foam core board"],"wood leveling shims":["wood shims for leveling"],"eva craft foam":["craft foam"]}
 matched += [t for t in obvious_synonyms.get(g,[]) if t in hist]
 canonical_hits=[t for t in hist if t==g or t.startswith(g+" | ")]
 history=bool(matched or canonical_hits)
 numericpass=lambda r:float(r.get("monthly_search_volume") or 0)>1000 and float(r.get("search_result_top3_pages_new_product_3m_count_share") or 0)>15
 representative=sorted(rr,key=lambda r:(numericpass(r),float(r.get("monthly_search_volume") or 0),r.get("query_date") or ""),reverse=True)[0]
 if history:
  skipped.append({"group":g,"chinese":defn["chinese"],"reason":"同义形态组中命中既有历史记录，整组跳过","matched_history_keywords":matched,"matched_history_keys":canonical_hits,"keywords":[r["keyword"] for r in rr]})
  for r in rr:mapping.append({"keyword":r["keyword"],"group":g,"include_in_database":False,"reason":"历史同义方向已研究","source":r})
  continue
 x=dict(representative)
 x["direction_key"]=norm(representative["keyword"])+" | "+g
 x["chinese"]=defn["chinese"];x["aliases"]=[r["keyword"] for r in rr if r is not representative]
 x["source"]="direction-selection / Sorftime US category_keywords";x["source_category_keyword_pages"]="1-3"
 x["database_status"]="待复核";x["eligible_for_count"]=False;x["include_in_database"]=True
 if defn["excluded"]:
  x["admission_status"]="NOT_ELIGIBLE";x["screening_status"]="NOT_ELIGIBLE";x["reason"]=defn["excluded"]
 elif numericpass(representative):
  x["admission_status"]="REVIEW";x["screening_status"]="REVIEW";x["reason"]=defn["risk"] or "具体产品形态与准入资料未充分确认，待验证"
 else:
  x["admission_status"]="NOT_QUALIFIED";x["screening_status"]="NOT_QUALIFIED";x["reason"]="两项数值硬条件至少一项不满足，未因其他信号救回"
 x["risk"]=defn["risk"]
 x["keyword_evidence"]=[{k:r.get(k) for k in ["keyword","monthly_search_volume","search_result_top3_pages_new_product_3m_count_share","node_id","page","query_date","request_started_at","source_time_basis"]} for r in rr]
 out.append(x)
 for r in rr:mapping.append({"keyword":r["keyword"],"group":g,"direction_key":x["direction_key"],"include_in_database":True,"source":r})
payload={"records":out,"summary":{"all_unique_keywords":len(src["records"]),"total_form_groups":len(groups),"importable_groups":len(out),"historical_groups_skipped":len(skipped),"unmapped_or_broad_keywords":sum("group" not in m for m in mapping),"admission_counts":dict(Counter(r["admission_status"] for r in out))},"notes":["数字指标保持代表来源关键词的原字段，不相加，不改写为选定子形态专属统计。","同义形态组内任一历史词命中即整组跳过；颜色/规格/型号变体不另造方向。","首次批次query_date为08:06:13Z响应复核时点，非逐请求调用时间；source_time_basis及导入备注必须保留该区别。","原始响应、ASIN与工具日志未保存。"]}
(root/"industrial-import-records.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"industrial-import-mapping.json").write_text(json.dumps({"mapping":mapping,"historical_groups":skipped},ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({"summary":payload["summary"],"groups":[{"keyword":r["keyword"],"direction_key":r["direction_key"],"status":r["admission_status"],"monthly_search_volume":r["monthly_search_volume"],"new_count":r["search_result_top3_pages_new_product_3m_count_share"]} for r in out],"unmapped_new":[m["keyword"] for m in mapping if "group" not in m and m["reason"]!="历史词"]},ensure_ascii=True))

