import sys,json,csv,collections,datetime as dt,hashlib,zipfile,io
from pathlib import Path
from decimal import Decimal
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')
run=Path(__file__).resolve().parent
def read(n):return json.loads((run/n).read_text(encoding='utf-8'))
records=read('final-records.json');result=read('result.json');cp=read('normalized-observations.json');summary=read('assembly-summary.json');bad=read('non-importable-keywords.json')
db=Path(result['database']);before=Path(result['backup'])
assert result['database_written'] and result['imported']==len(records)==64
wb=openpyxl.load_workbook(db,read_only=True,data_only=False);ws=wb['共享查重数据库']
keys=[r[1] for r in ws.iter_rows(min_row=7,values_only=True) if r[1]]
assert len(keys)==len(set(keys))==1310
for r,meta in zip(records,result['records']):
 row=list(ws.iter_rows(min_row=meta['row'],max_row=meta['row'],values_only=True))[0]
 assert row[0]==meta['serial'] and row[1]==r['direction_key'] and row[2]==r['keyword']
 assert isinstance(row[4],dt.datetime) and isinstance(row[5],dt.datetime)
 assert 'monthly_search_volume='+json.dumps(r['monthly_search_volume'],ensure_ascii=False) in row[7]
 assert 'search_result_top3_pages_new_product_3m_count_share='+json.dumps(r['search_result_top3_pages_new_product_3m_count_share'],ensure_ascii=False) in row[7]
 if r['eligible_for_count']:
  assert Decimal(r['monthly_search_volume'])>1000 and Decimal(r['search_result_top3_pages_new_product_3m_count_share'])>15 and row[8]=='待复核'
 assert all(r['gate_results'][k]=='not_run' for k in ['new_product_sales_share','p1_price','p1_same_form_count','competition','search_trend'])
wb.close()
with zipfile.ZipFile(before) as a,zipfile.ZipFile(db) as b:
 changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
 assert len(changed)==1 and changed[0].startswith('xl/worksheets/')
columns=['candidate_id','keyword','chinese','direction_key','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','admission_status','database_status','reason','node_id','page','path','query_time']
with (run/'directions-and-reasons.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');w.writeheader();w.writerows(records)
with (run/'non-importable-keywords.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['keyword','numeric_status','reason','numeric_reason']);w.writeheader();w.writerows(bad)
with (run/'queried-keywords-and-reasons.csv').open(encoding='utf-8-sig',newline='') as f:
 audit=list(csv.DictReader(f))
assert len(audit)==4452 and len({r['keyword'] for r in audit})==4452
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
qualified=sorted([r for r in records if r['eligible_for_count']],key=lambda r:(-Decimal(r['monthly_search_volume']),-Decimal(r['search_result_top3_pages_new_product_3m_count_share']),r['direction_key']))
report={'automation_id':'5-20','completed_at':now.isoformat(),'rules_version':'5.0','status':'TARGET_SHORTFALL_IMPORTED','target':40,'found':3,'remaining':37,'pending_verification':8,'numeric_failed':43,'excluded':10,'failed_or_excluded':53,'non_importable_keywords':len(bad),'imported':64,'updated':0,'database':str(db),'database_written':True,'written_rows':result['written_rows'],'fixed_serials':result['fixed_serials'],'database_directions_after':1310,'observations':len(cp['observations']),'unique_queried_keywords':4452,'keyword_call_count':cp['keyword_call_count'],'category_tree_call_count':cp['tree_call_count'],'capture_note':cp['capture_note'],'scope':'Sorftime US；Luggage & Travel Gear、Bedding、Shoe/Jewelry/Watch Accessories、Camera/Photo Accessories、Furniture、Sports Apparel & Equipment返回分支的选定节点与分页。并非全站均匀随机样本。','stop_reason':'本轮预选节点及可用分页已完成，实际仅3个新增方向达标；不将未探索类目解释为无合格方向。','seed':cp['seed'],'qualified':qualified,'pending': [r for r in records if r['admission_status']=='REVIEW'],'keyword_audit_status_counts':dict(collections.Counter(r['status'] for r in audit)),'database_sha256_after':hashlib.sha256(db.read_bytes()).hexdigest(),'verification':{'keys_unique':True,'typed_dates':True,'old_xml_rows_preserved':1252,'non_direction_package_parts_unchanged':12,'products_and_supply_unchanged':True,'existing_wrapped_styles_reused':True,'rendered_new_rows_checked':True,'source_metrics_and_paused_fields_independently_verified':True},'files':{'directions':str(run/'directions-and-reasons.csv'),'queried_keywords':str(run/'queried-keywords-and-reasons.csv'),'non_importable':str(run/'non-importable-keywords.csv'),'preview_and_import':str(run/'result.json')}}
(run/'automation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
memory=Path(r'C:\Users\27310\.codex\automations\5-20\memory.md');memory.parent.mkdir(parents=True,exist_ok=True)
note=f'''\n\n# {now.strftime('%Y-%m-%d %H:%M:%S')} Asia/Shanghai：5-20方向选品自动运行\n- 运行开始工具时钟 {cp['started_at']}；本轮完成记录时间 {now.isoformat()}。先读当前技能、工作库两张必需表和既有调研；写前方向1246条、历史索引26126词，当前根目录工作库为唯一写入目标。\n- 仅Sorftime US category_tree/category_keywords；种子{cp['seed']}，类目树{cp['tree_call_count']}次、关键词{cp['keyword_call_count']}次（含本地归一化失败后的27页重新获取；有2个共享节点随不同路径被重复请求，后续按节点/页去重）。5558条标准化观察、4452个唯一关键词。原始响应、ASIN、暂停规则均未存/未调用；只保留所需方向层字段、原指标及来源页。\n- 两项严格门槛>1000与>15%，新品销售占比、P1、同形态、评分竞争和趋势均not_run。归并/历史及可能重叠保守查重后，达标3、待验证8、数值失败43、排除10；目标40未达，尚缺37。本轮预选节点分页范围已完成，不能据此说全站无更多方向。\n- 达标原词：inflatable couch（108461；16.00%）、expandable dining table（37400；16.00%）、collapsible stool with cushion（6312；17.00%）。仍待复核，不代表ASIN/利润可做性。\n- 303个纯品牌/型号、宽词或未能可靠建立具体形态的词未生成方向键，列不可导入，不伪造方向；全部词及处置/失败原因在CSV。所有已建立有效标准方向记录共64条均按用户自动授权导入（3达标+8待验证+53失败/排除），失败/排除状态为避雷，其余待复核。\n- 成功追加工作库共享查重数据库行1253–1316、序号1247–1310。当前方向1310条；仅方向表XML改变，旧1252个XML行/序号不变，其他12个ZIP部件不变，产品/供应链表不变，键全唯一，typed日期及真实两项原字段独立核验通过。当前库旧末行文本样式误套日期且未换行，本轮仅新增行复用库内既有换行样式，历史未改；首末新增区Artifact Tool渲染复核通过。\n- 写后SHA256：{report['database_sha256_after']}。最终报告：{run/'automation-report.json'}；方向及原因：{run/'directions-and-reasons.csv'}；4452个查询词和逐条处置：{run/'queried-keywords-and-reasons.csv'}；不可导入词：{run/'non-importable-keywords.csv'}；写前快照database-before-import.xlsx。\n- 下轮重新读取最新库与本轮结果，跳过本轮64组及别名/排除和不可导入研究词，继续未探索的Sorftime US节点；不要重导本批。\n'''
with memory.open('a',encoding='utf-8') as f:f.write(note)
print(json.dumps({k:report[k] for k in ['status','found','pending_verification','failed_or_excluded','non_importable_keywords','imported','database_directions_after','keyword_call_count','category_tree_call_count','completed_at']},ensure_ascii=False))
