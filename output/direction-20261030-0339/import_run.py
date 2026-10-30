import json, csv, shutil, hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from copy import copy
from openpyxl import load_workbook

out=Path(r'E:\10.5-脚本\output\direction-20261030-0339')
workbook=Path(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx')
backup=out/'database-before-import.xlsx'
shutil.copy2(workbook, backup)
run_dt=datetime(2026,10,30,3,39,4)
run_iso='2026-10-30T03:39:04+08:00'
source='Sorftime US category_keywords'
threshold_note='本轮用户覆盖：monthly_search_volume>3000 且 search_result_top3_pages_new_product_3m_count_share>12%；新品销售占比、P1、评分竞争、趋势均not_run。'

def rec(keyword, chinese, node, page, path, msv, share, avg, status, reason, key=None, source_page=None):
    if key is None: key=f'{keyword} | {chinese}'
    return {
      'standard_direction_key': key.lower(), 'keyword':keyword, 'chinese':chinese,
      'node_id':node, 'page':page, 'page_range':'1-3', 'path':path,
      'monthly_search_volume':str(msv), 'new_product_count_share':str(share),
      'average_price':str(avg), 'query_time':run_iso, 'source':source,
      'admission_status':status, 'database_status':('待复核' if status=='REVIEW' else ('避雷' if status in ('NOT_ELIGIBLE','NOT_QUALIFIED') else '待复核')),
      'reason':reason, 'gate_results':{'monthly_search_volume':'pass' if float(msv)>3000 else 'fail','new_product_count_share':'pass' if float(share)>12 else 'fail','new_product_sales_share':'not_run','p1_price':'not_run','p1_same_form':'not_run','competition':'not_run','trend':'not_run'},
      'eligible_for_count': status=='PASS'
    }

R=[]
# 8 numeric-pass, deduped and surviving exclusion/compliance screen
R += [
 rec('angel wings wall decor','天使翅膀墙面装饰','3736091',3,'Home Decor / Wall Art / Tapestries',19479,15,17.47,'PASS','两项数值通过；全年装饰形态，未命中硬性禁用。','angel wings wall decor | decorative wall wings'),
 rec('pinecones for crafts','手工用松果材料','8149151011',3,'Home Decor / Vase Fillers',20557,15,16.32,'PASS','两项数值通过；通用手工材料，未见明确节日限定。','pinecones for crafts | natural pine cone craft supplies'),
 rec('grave decorations for cemetery','墓地/墓园装饰','3745451',3,'Home Decor / Vases',34122,13,20.42,'PASS','两项数值通过；纪念装饰形态，未见明确节日/年份限定。','grave decorations for cemetery | cemetery grave decorations'),
 rec('oil change ramps','换油坡道','256393011',2,'Industrial & Scientific / Material Handling / Material Handling Ramps',13138,14.63,39.09,'PASS','两项数值通过；汽车维修坡道，需后续核实承重与安全资料。','oil change ramps | automotive service ramps'),
 rec('vehicle ramps','车辆坡道','256393011',2,'Industrial & Scientific / Material Handling / Material Handling Ramps',11675,16.18,39.09,'PASS','两项数值通过；车辆装卸/维修坡道，需后续核实承重与安全资料。','vehicle ramps | automotive loading ramps'),
 rec('hydraulic car ramps','液压汽车坡道','256393011',2,'Industrial & Scientific / Material Handling / Material Handling Ramps',8357,13.64,0,'PASS','两项数值通过；液压承重设备，后续需核实结构、承重与运输。','hydraulic car ramps | hydraulic automotive ramps'),
 rec('mailbox covers magnetic standard size','标准尺寸磁吸邮箱罩','9628874011',1,'Patio, Lawn & Garden / Outdoor Décor / Mailbox Covers',29776,13,12.83,'PASS','两项数值通过；标准尺寸适配，不是私人定制；需确认材质与安装。','mailbox covers magnetic standard size | magnetic standard-size mailbox cover'),
 rec('parcel box','包裹投递箱','671804011',3,'Patio, Lawn & Garden / Patio Furniture & Accessories / Deck Boxes',9142,14,75.60,'PASS','两项数值通过；具体户外包裹收纳形态，需核实尺寸、耐候与安装。','parcel box | outdoor parcel delivery box'),
]
# 19 numeric-pass but REVIEW for unresolved electrical/food-contact/child/safety form
R += [
 rec('food steamer','食物蒸锅/蒸汽锅','289831',1,'Kitchen & Dining / Cookware / Steamer Cookware',41820,15.49,27.31,'REVIEW','数值通过；电动/手动结构与食品接触材质未由接口明确，待合规核实。','food steamer | countertop food steamer'),
 rec('idli maker','伊德利蒸煮模具/制作器','289831',2,'Kitchen & Dining / Cookware / Steamer Cookware',26258,18.84,27.31,'REVIEW','数值通过；具体是否电器及食品接触材质不明，待核实。','idli maker | idli cooking maker'),
 rec('idli cooker','伊德利蒸煮锅','289831',3,'Kitchen & Dining / Cookware / Steamer Cookware',12938,15.48,27.31,'REVIEW','数值通过；食品接触材质与结构不明，待核实。','idli cooker | idli cooking pot'),
 rec('microwave cooker','微波炉烹饪器具','289831',3,'Kitchen & Dining / Cookware / Steamer Cookware',3485,15,76.24,'REVIEW','数值通过；微波/食品接触适配与材质资料缺失，待核实。','microwave cooker | microwave cooking vessel'),
 rec('digital picture frames with large display','大屏数字相框','525460',2,'Camera & Photo Products / Digital Picture Frames',32692,12.50,88.61,'REVIEW','数值通过；带电/无线电子产品，电池、FCC/运输资料未核实。','digital picture frames with large display | large-display digital photo frame'),
 rec('digital picture frames with wi-fi','Wi‑Fi数字相框','525460',3,'Camera & Photo Products / Digital Picture Frames',30802,14.67,0,'REVIEW','数值通过；无线电子合规与电池资料未核实。','digital picture frames with wi-fi | wi-fi digital photo frame'),
 rec('projector','投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',1054436,22,173.20,'REVIEW','数值通过；带电电子设备，FCC/电源/运输资料未核实。','projector | video projector'),
 rec('mini projector','迷你投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',212887,17,173.20,'REVIEW','数值通过；带电电子设备，FCC/电源/运输资料未核实。','mini projector | compact video projector'),
 rec('projector with wifi and bluetooth','Wi‑Fi蓝牙投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',200967,22,173.20,'REVIEW','数值通过；无线电子设备，FCC/电源/运输资料未核实。','projector with wifi and bluetooth | wi-fi bluetooth projector'),
 rec('outdoor projector','户外投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',116357,20,173.20,'REVIEW','数值通过；带电电子设备，户外防护与合规资料未核实。','outdoor projector | outdoor video projector'),
 rec('portable projector','便携式投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',103098,18,173.20,'REVIEW','数值通过；带电/可能含电池，运输与FCC资料未核实。','portable projector | portable video projector'),
 rec('4k projector','4K投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',97544,20,173.20,'REVIEW','数值通过；带电电子设备，合规资料未核实。','4k projector | 4k video projector'),
 rec('projector for bedroom','卧室投影仪','300334',1,'Office Products / Office Electronics / Video Projectors',86729,20,17.55,'REVIEW','数值通过；带电电子设备，合规资料未核实。','projector for bedroom | bedroom video projector'),
 rec('digital photo album','数字照片相册','525460',3,'Camera & Photo Products / Digital Picture Frames',14232,12.20,88.61,'REVIEW','数值通过；带电电子设备，产品结构与无线/电源资料未核实。','digital photo album | electronic digital photo album'),
 rec('popcorn pens','爆米花造型笔/马克笔','12896731',1,'Arts, Crafts & Sewing / Painting, Drawing & Art Supplies / Drawing Markers',129772,54,0,'REVIEW','数值通过；液体/儿童使用与具体产品形态不明，待核实。','popcorn pens | popcorn-shaped marker pens'),
 rec('heated desk pad','加热桌垫','1069538',2,'Office Products / Office & School Supplies / Desk Pads & Blotters',30805,13.92,31.80,'REVIEW','数值通过；加热电器，电气安全与运输资料未核实。','heated desk pad | electric heated desk pad'),
 rec('copper water bottle','铜制水瓶','3395091',1,'Kitchen & Dining / Drinkware / Water Bottles',212057,14,22.67,'REVIEW','数值通过；食品接触材质/涂层与合规资料未核实。','copper water bottle | copper drinking water bottle'),
 rec('stroller bag','婴儿车收纳/旅行包','15743211',3,'Clothing, Shoes & Jewelry / Luggage & Travel Gear / Travel Duffel Bags',54999,13,65.14,'REVIEW','数值通过；婴童相关配件，结构与儿童安全资料未核实。','stroller bag | stroller travel bag'),
 rec('electric scaffolding lift platform','电动脚手架升降平台','553490',1,'Tools & Home Improvement / Building Supplies / Scaffolding Equipment',4313,12.68,315.93,'REVIEW','数值通过；重型带电设备，承重、电气与运输合规资料未核实。','electric scaffolding lift platform | powered scaffolding lift platform'),
]
# 12 hard exclusions + 1 numeric failure; concrete keys only
R += [
 rec('halloween baking molds','万圣节烘焙模具','289700',3,'Kitchen & Dining / Bakeware / Muffin & Cupcake Pans',28487,13,0,'NOT_ELIGIBLE','数值通过但命中节日限定（Halloween），不计目标。','halloween baking molds | Halloween baking molds'),
 rec('digital calendar','数字日历','525460',1,'Camera & Photo Products / Digital Picture Frames',355491,17,29.72,'NOT_ELIGIBLE','数值通过但属于日期/日历型年份限定方向，且电子结构待核实。','digital calendar | electronic digital calendar'),
 rec('digital calendar no subscription','无订阅数字日历','525460',3,'Camera & Photo Products / Digital Picture Frames',29367,22,12.59,'NOT_ELIGIBLE','数值通过但属于日历/年份限定方向，且电子结构待核实。','digital calendar no subscription | no-subscription digital calendar'),
 rec('cardboard cutter for kids','儿童纸板切割器','12898921',1,'Arts, Crafts & Sewing / Scrapbooking Tools',80320,19,21.24,'NOT_ELIGIBLE','数值通过但明确面向儿童，儿童产品安全资料未确认。','cardboard cutter for kids | kids cardboard cutter'),
 rec('sticker box','贴纸收纳盒','262669011',1,'Arts, Crafts & Sewing / Scrapbooking Storage Products',147889,16,9.09,'NOT_ELIGIBLE','数值通过但为无明显差异化的通用收纳盒，命中饱和形态排除。','sticker box | sticker storage box'),
 rec('witch bells','女巫铃/女巫风铃','553806',2,'Patio, Lawn & Garden / Outdoor Décor / Wind Chimes',25828,14,22.23,'NOT_ELIGIBLE','数值通过但主要购买意图为万圣节/节日主题，排除。','witch bells | witch-themed wind bells'),
 rec('vacuum for car','车载吸尘器','553022',1,'Tools & Home Improvement / Power Tools & Hand Tools / Wet-Dry Shop Vacuums',41307,13,66.28,'NOT_ELIGIBLE','数值通过但为通用汽车清洁配件，命中默认饱和形态排除；电气结构亦未核实。','vacuum for car | car vacuum cleaner'),
 rec('cauldron mister','大锅雾化器','13400901',1,'Patio, Lawn & Garden / Outdoor Décor / Outdoor Fountain Accessories',10814,20,27.88,'NOT_ELIGIBLE','数值通过但cauldron主题具有明显万圣节/节日用途，且电气结构不明。','cauldron mister | cauldron mister fountain accessory'),
 rec('small fog machine for cauldron','大锅小型烟雾机','13400901',1,'Patio, Lawn & Garden / Outdoor Décor / Outdoor Fountain Accessories',6947,18,56.57,'NOT_ELIGIBLE','数值通过但cauldron主题具有明显万圣节/节日用途，且电气结构不明。','small fog machine for cauldron | small cauldron fog machine'),
 rec('coach tote bag','Coach托特包','15743241',2,'Clothing, Shoes & Jewelry / Luggage & Travel Gear / Travel Tote Bags',78446,13,24.89,'NOT_ELIGIBLE','数值通过但为品牌词/传统服装配件方向，不建立无品牌新方向。','coach tote bag | branded coach tote bag'),
 rec('fake belly','假孕肚/假肚子道具','2477385011',2,'Clothing, Shoes & Jewelry / Luggage & Travel Gear / Fashion Waist Packs',61416,20,28.07,'NOT_ELIGIBLE','数值通过但为服装/角色道具形态，且季节/角色使用明显，排除。','fake belly | fake pregnancy belly costume'),
 rec('padme costume accessories','Padme服装配件','2477385011',2,'Clothing, Shoes & Jewelry / Luggage & Travel Gear / Fashion Waist Packs',55577,19,14.64,'NOT_ELIGIBLE','数值通过但为角色服装配件/品牌角色词，排除。','padme costume accessories | Padme costume accessories'),
 rec('digital picture frames load from phone','可从手机上传照片的数字相框','525460',3,'Camera & Photo Products / Digital Picture Frames',16610,11.69,88.61,'NOT_QUALIFIED','月搜索量通过但前三页近3个月新品数占比11.69%不严格大于12%，数值失败；电子结构亦未核实。','digital picture frames load from phone | phone-upload digital photo frame'),
]
assert len(R)==40, len(R)
# Normalize and compare with current DB
wb=load_workbook(workbook)
ws=wb['共享查重数据库']
existing={str(ws.cell(r,2).value).strip().lower() for r in range(7,ws.max_row+1) if ws.cell(r,2).value}
for r in R:
    r['duplicate_check']='新增' if r['standard_direction_key'] not in existing else '已存在'
# preview before write
preview={'run_time':run_iso,'cutoff':'2026-10-29T03:39:04+08:00','source':source,'thresholds':{'monthly_search_volume':'>3000','new_product_count_share':'>12%'},'selection_authorization':'导入本轮全部有明确方向键的新增记录（用户已授权自动任务导入）','records':R,'counts':{'queried_direction_records':40,'numeric_pass':27,'eligible_after_dedupe_exclusion':8,'pending_verification':19,'failed_or_excluded':13,'target':40}}
(out/'preview.json').write_text(json.dumps(preview,ensure_ascii=False,indent=2),encoding='utf-8')
# candidate/reason CSV
with (out/'directions-and-reasons.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['standard_direction_key','keyword','chinese','monthly_search_volume','new_product_count_share','node_id','page','path','admission_status','database_status','duplicate_check','reason'])
    for r in R: w.writerow([r['standard_direction_key'],r['keyword'],r['chinese'],r['monthly_search_volume'],r['new_product_count_share'],r['node_id'],r['page'],r['path'],r['admission_status'],r['database_status'],r['duplicate_check'],r['reason']])
# queried keyword/scope log (compact, no raw responses)
queried='''Sorftime US category_tree/category_keywords only. Every category_keywords query used page 1, 2, and/or 3; no MJJL/1688/web/P1/trend/new-product-sales calls.\nRun batch close: 2026-10-30 03:39:04 Asia/Shanghai.\n\nScanned node/page scopes (selected): 289831,289700,3736091,8149151011,3745451,525460,300334,12898921,262669011,12896731,1069538,3395091,553806,256393011,553022,15707531,9628874011,13400901,15743211,15743241,2477385011,671804011,3480724011,553490,6909200011 plus category_tree expansions for arts-crafts, kitchen, industrial, office-products, lawn-garden, pet-supplies, sporting-goods, hi, musical-instruments, home-garden, photo, automotive, appliances, fashion.\n\nNumerical-hit keywords retained in this run (40 direction records):\n''' + '\n'.join(f"{i+1}. {r['keyword']} | msv={r['monthly_search_volume']} | new_share={r['new_product_count_share']} | node={r['node_id']} | page={r['page']} | status={r['admission_status']}" for i,r in enumerate(R)) + '''\n\nObserved and skipped before import: steam juicer (synonym/history: steam juice extractor), dumpling box (history), sea glass (history), fake ice/fake ice cubes (history), mini pie molds (history/seasonal), halloween/Christmas/fall mailbox-cover variants (seasonal), jiffy steamer/keevly cardboard cutter/ryobi vacuum/coach and Padme brand terms (brand or non-importable), galaxy projector/proyector/ceiling projector synonyms, plus normal empty category pages.''' 
(out/'queried-keywords.txt').write_text(queried,encoding='utf-8')
(out/'final-records.json').write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
# import selected new rows only; copy style from last existing data row
start_row=ws.max_row+1
serial=max(int(ws.cell(r,1).value) for r in range(7,ws.max_row+1) if isinstance(ws.cell(r,1).value,(int,float)))
written=[]; skipped=[]
for idx,r in enumerate(R):
    if r['duplicate_check']!='新增': skipped.append(r); continue
    row=start_row+len(written); serial+=1
    vals=[serial,r['standard_direction_key'],r['keyword'],r['chinese'],run_dt,run_dt,'direction-selection V5.0',f"monthly_search_volume=\"{r['monthly_search_volume']}\"; search_result_top3_pages_new_product_3m_count_share=\"{r['new_product_count_share']}\"; status={r['admission_status']}; {threshold_note}",r['database_status'],r['reason']+' 暂停字段=not_run。',f"Sorftime US；{run_iso}（本轮批次闭合时间，单条请求时刻未由接口返回）；path={r['path']}；node_id={r['node_id']}；page={r['page']}；page_range=1-3。"]
    for c,v in enumerate(vals,1): ws.cell(row,c).value=v
    # copy style and row height from previous row
    src=ws.max_row-1 if ws.max_row>7 else 7
    for c in range(1,ws.max_column+1):
        ws.cell(row,c)._style=copy(ws.cell(src,c)._style)
        if ws.cell(src,c).has_style:
            ws.cell(row,c).number_format=ws.cell(src,c).number_format
    ws.row_dimensions[row].height=ws.row_dimensions[src].height
    written.append({'candidate':R.index(r)+1,'standard_direction_key':r['standard_direction_key'],'row':row,'serial':serial,'status':r['database_status']})
# preserve freeze panes, save
wb.save(workbook)
# verify reopen
wb2=load_workbook(workbook,read_only=True,data_only=False)
ws2=wb2['共享查重数据库']
keys=[str(ws2.cell(r,2).value).strip().lower() for r in range(7,ws2.max_row+1) if ws2.cell(r,2).value]
assert len(keys)==len(set(keys)), 'duplicate B keys'
assert ws2.max_row >= start_row+len(written)-1
# ensure product sheet still present
assert '产品库_ASIN模板' in wb2.sheetnames
result={'run_time':run_iso,'workbook':str(workbook),'written':written,'skipped_existing':skipped,'counts':{'new_rows':len(written),'updated':0,'skipped_existing':len(skipped),'non_importable':0,'numeric_pass':27,'eligible_after_dedupe_exclusion':8,'pending_verification':19,'failed_or_excluded':13,'target':40,'remaining_to_target':32},'verification':{'direction_rows':ws2.max_row-6,'unique_direction_keys':len(set(keys)),'product_sheet_max_row':wb2['产品库_ASIN模板'].max_row,'sha256':hashlib.sha256(workbook.read_bytes()).hexdigest()}}
(out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
report={'run_time':run_iso,'rules_version':'5.0','threshold_override':'>3000 and >12%','source':'Sorftime US only','target':40,'found_numeric_pass':27,'found_after_history_exclusion_and_rule_screen':8,'pending_verification':19,'failed_or_excluded':13,'imported_new_rows':len(written),'skipped_history_or_non_importable':'记录于queried-keywords.txt，未进入40条导入集','queried_scope_file':str(out/'queried-keywords.txt'),'preview_file':str(out/'preview.json'),'result_file':str(out/'result.json'),'notes':['未调用新品销售占比、P1价格、P1同形态、评分竞争、搜索趋势。','新品数占比保留Sorftime原字段；导入记录F/K注明本轮批次闭合时间，单条请求时刻未由接口返回。','达到40目标未完成；当前通过查重、排除和两项硬条件的方向为8条，剩余32条。']}
(out/'automation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'written':len(written),'skipped':len(skipped),'rows':(start_row,start_row+len(written)-1),'sha256':result['verification']['sha256']},ensure_ascii=False))
