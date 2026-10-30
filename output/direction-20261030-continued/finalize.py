import json,csv,collections,hashlib,datetime as dt,sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
P=Path(__file__).resolve().parent
rs=json.loads((P/'final-records.json').read_text(encoding='utf-8'))
a=json.loads((P/'queried-keywords-and-reasons.json').read_text(encoding='utf-8'))
result=json.loads((P/'result.json').read_text(encoding='utf-8'))
cp=json.loads((P/'checkpoint.json').read_text(encoding='utf-8'))
hist=json.loads((P/'history-index.json').read_text(encoding='utf-8'))
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec='seconds')
counts=collections.Counter(r['admission_status'] for r in rs)
disp=collections.Counter(r['final_disposition'] for r in a)
assert counts['EXCELLENT_CASE']==9 and counts['REVIEW']==15 and len(rs)==95
assert result['imported']==95 and result['database_written']
passed=[r for r in rs if r['eligible_for_count']]
cols=['keyword','chinese','monthly_search_volume','search_result_top3_pages_new_product_3m_count_share','database_status','reason','direction_key']
with (P/'qualified-directions.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(passed)
preview_cols=['候选编号','导入动作','标准方向键','方向原词','中文翻译','调用时间','来源技能/脚本','最近结果','复查状态','重复检查','导入摘要']
with (P/'import-preview.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=preview_cols,extrasaction='ignore');w.writeheader();w.writerows(result['preview'])
report={
 'automation_id':'5-20','completed_at':now,'marketplace':'US','market_data_source':'Sorftime MCP only','rules_version':'direction-selection V5.0 with current user override',
 'target_effective':20,'target_note':'任务开头提40，后段明确持续至20；本轮按后段20执行，均未达到。','qualified':9,'remaining_to_target':11,'pending_verification':15,'numeric_fail_directions':58,'excluded_directions':13,'failed_or_excluded':71,
 'new_direction_records':95,'imported_new_rows':95,'updated_rows':0,'import_stage_skipped':result['skipped_count'],'import_stage_non_importable_direction_records':result['non_importable_count'],
 'history_skipped_families':63,'observed_keywords_history_skipped':disp['历史已研究'],'observed_keywords_without_reliable_direction_key':disp['不可导入'],
 'thresholds':{'monthly_search_volume':{'operator':'>','threshold':'3000'},'search_result_top3_pages_new_product_3m_count_share':{'operator':'>','threshold':'12','scale':'0-100 percent'}},
 'paused_rules':{x:'not_run' for x in ['new_product_sales_share','p1_price','p1_same_form','competition','trend']},
 'sampling':{'continuation_seed':cp['seed'],'continuation_start':cp['continuation_start'],'continuation_nodes':len(cp['planned_nodes']),'continuation_category_tree_calls':14,'continuation_category_keyword_pages':len(cp['pages']),'continuation_pages_status_counts':dict(collections.Counter(x['status'] for x in cp['pages'])),'continuation_standardized_observations':sum(x['count'] for x in cp['pages']),'scope_status':'本次续查预先抽取的83节点及1-3页已完成；不代表全站无更多方向。'},
 'audit_coverage':{'standardized_observations_saved':2634,'unique_observed_keywords_saved':len(a),'early_phase_numeric_observations_recovered_from_actual_chat_tool_results':265,'early_phase_numeric_unique_keywords_recovered':250,'early_phase_full_returned_keyword_list_saved':False,'early_phase_batch_observation_count_from_visible_summaries':8176,'limitations':['前段6个批量查询只输出命中摘要，完整逐词清单未保存；不能声称当前CSV覆盖全部前段返回词。','已恢复265条前段数值命中观察，保留真实原值、node_id/page；仅能注明2026-10-30真实查询日期，逐请求时刻未记录，未补造。','续查249页的2369条观察已完整标准化，含空页的来源范围见checkpoint.json；未落盘原始响应、ASIN缓存或工具日志。','首段用过Sorftime类目名称检索和顶级类目检索寻找节点；未用返回的价格/新品销售等暂停字段作判断，续查仅使用category_tree/category_keywords。']},
 'database':{'path':result['database'],'records_before_latest_append':hist['summary']['database_records'],'records_after_append':1749,'concurrent_additions_before_our_import':124,'written_rows':result['written_rows'],'fixed_serials':result['fixed_serials'],'sha256_after':result['database_sha256_after'],'verification':{'old_xml_rows_unchanged':result['old_xml_rows_unchanged'],'unchanged_package_parts':result['unchanged_package_parts'],'old_serials_unchanged':True,'all_keys_unique':True,'typed_dates_verified':True,'product_and_supply_sheets_unchanged':True,'product_sheet_max_row':313,'all_95_original_metrics_independently_verified':True,'artifact_tool_render_verified':True}},
 'qualified_directions':[{k:r[k] for k in cols} for r in passed],
 'pending_reasons':[{'keyword':r['keyword'],'reason':r['reason']} for r in rs if r['admission_status']=='REVIEW'],
 'failed_or_excluded_reasons':[{'keyword':r['keyword'],'status':r['admission_status'],'reason':r['reason']} for r in rs if r['admission_status'] in {'NOT_ELIGIBLE','NOT_QUALIFIED'}],
 'files':{'qualified_directions':str(P/'qualified-directions.csv'),'all_new_directions_and_reasons':str(P/'directions-and-reasons.csv'),'retained_queried_keywords_and_reasons':str(P/'queried-keywords-and-reasons.csv'),'import_result':str(P/'result.json'),'backup':str(P/'database-before-import.xlsx')}
}
(P/'automation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
# Append only: concurrent automation entries are retained, never overwritten.
memory=Path(r'C:\Users\27310\.codex\automations\5-20\memory.md')
memory.parent.mkdir(parents=True,exist_ok=True)
entry=f'''\n\n# {now}：5-20方向选品本轮及续查闭合\n- 按本轮后段目标20执行，严格monthly_search_volume>3000且search_result_top3_pages_new_product_3m_count_share>12%；只用Sorftime US。结果：9条规则筛选达标且待复核、15条待验证、58条数值失败、13条规则排除；未满20，尚缺11；不是全站耗尽。新品销售、P1、同形态、评分竞争、趋势均not_run。\n- 续查种子{cp['seed']}；category_tree14次；抽取83节点，category_keywords1–3页249次全部完成，2369条标准观察。另从当前聊天实际前段工具命中摘要恢复265条观察；最终保留2634条观察、{len(a)}个唯一词。前段完整返回词清单当时未保存，不能声称当前文件覆盖全部前段词；前段仅日期可归属2026-10-30，未补造单条时刻。\n- 先读原1530条工作库及历史；调研中其他写入新增124条，写前重读最新1654条及35819个历史索引词后再预览。历史同义跳过63组；{disp['不可导入']}个未能可靠生成具体方向键的词仅保留研究处置，不伪造方向。\n- 调用product-database-import流程后按用户持续授权直接导入95条（9达标+15待验证+71避雷），写入根目录E:\\10.5-脚本\\shared-direction-database-us-working.xlsx共享查重数据库行1661–1755、固定序号1655–1749；总方向1749。更新0，导入阶段跳过0、无效方向0。9达标词：{'; '.join(r['keyword'] for r in passed)}。\n- 独占快照/SHA版本检查、备份与原子替换通过；原1660个XML行/序号不变，其余12个ZIP部件字节不变；产品表313行及供应链表不变。新增键唯一、typed日期、95条原指标逐项独立核验及Artifact Tool首/待验证/尾区域渲染通过。写后SHA256={result['database_sha256_after']}。\n- 报告和完整保留范围：E:\\10.5-脚本\\output\\direction-20261030-continued\\automation-report.json；9条清单qualified-directions.csv；95条及原因directions-and-reasons.csv；保留查询词及逐词处置queried-keywords-and-reasons.csv/json；final-records.json、preview.json、result.json、checkpoint.json；写前快照database-before-import.xlsx。\n- 下轮重读最新库和本轮全部研究词，跳过95组、全部别名及所有本轮已研究词；不重导本批。继续其他未探索的Sorftime节点。运行记录完成时间：{now}。\n'''
with memory.open('a',encoding='utf-8') as f:f.write(entry)
print(json.dumps({'completed_at':now,'qualified':9,'pending':15,'failed_or_excluded':71,'imported':95,'unique_saved_keywords':len(a),'unkeyed_keywords':disp['不可导入'],'written_rows':result['written_rows'],'report':str(P/'automation-report.json'),'memory_updated':str(memory)},ensure_ascii=False))
