import json,datetime as dt,hashlib,csv,collections,sys
from pathlib import Path
from decimal import Decimal
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')
RUN=Path(__file__).resolve().parent
report=json.loads((RUN/'automation-report.json').read_text(encoding='utf-8'))
result=json.loads((RUN/'result.json').read_text(encoding='utf-8'))
records=json.loads((RUN/'final-records.json').read_text(encoding='utf-8'))
obs=json.loads((RUN/'normalized-observations.json').read_text(encoding='utf-8'))
db=Path(result['database']);wb=openpyxl.load_workbook(db,read_only=True,data_only=False)
rows=list(wb['共享查重数据库'].iter_rows(min_row=7,values_only=True));rows=[x for x in rows if x[1]]
assert len(rows)==len({x[1] for x in rows})==1459
new=rows[-149:]
assert all(x[1]==r['direction_key'] and x[2]==r['keyword'] and x[3]==r['chinese'] for x,r in zip(new,records))
for x,r in zip(new,records):
 assert isinstance(x[4],dt.datetime) and isinstance(x[5],dt.datetime)
 assert str(r['monthly_search_volume']) in x[7] and str(r['search_result_top3_pages_new_product_3m_count_share']) in x[7]
 if r['eligible_for_count']:
  assert Decimal(r['monthly_search_volume'])>1000 and Decimal(r['search_result_top3_pages_new_product_3m_count_share'])>15 and x[8]=='待复核'
 assert any(z['keyword']==r['keyword'] and z['node_id']==r['node_id'] and z['page']==r['page'] and z['query_time']==r['query_time'] and z['monthly_search_volume']==r['monthly_search_volume'] and z['search_result_top3_pages_new_product_3m_count_share']==r['search_result_top3_pages_new_product_3m_count_share'] for z in obs)
assert new[10][1].endswith('| wreath hanger') and new[10][3]=='门饰花环挂钩'
assert collections.Counter(x[8] for x in new)=={'待复核':6,'避雷':143}
assert hashlib.sha256(db.read_bytes()).hexdigest()==result['database_sha256_after']
wb.close()
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
report.update(completed_at=now,status='sampled_scope_complete_below_target',imported=149,updated=0,import_skipped=0,written_rows=result['written_rows'],fixed_serials=result['fixed_serials'],database_records_after=1459,database_sha256_after=result['database_sha256_after'],backup=result['backup'],validation={k:result[k] for k in ['unchanged_package_parts','old_xml_rows_unchanged','old_serials_unchanged','all_keys_unique','typed_dates_verified','product_and_supply_sheets_unchanged']},visual_verification=['A1317:K1318','A1464:K1465','A1327:K1328'],scope_stop_reason='本轮选定的93个节点及关键词第1–3页范围已完成；实际达标不足40，不代表全站已无更多方向',non_importable_reason='307个品牌、宽泛意图或具体形态无法可靠确认的词未编造方向键，保留于逐词审计',source_notes=['原始category_keywords响应可能包含暂停字段，本轮仅提取两项所需原指标；未额外调用或计算暂停规则','按产品形态合并近义词，每条指标只属于保留的真实原关键词；不同别名搜索量未相加','关键词发现page=1–3与原字段描述的搜索结果前三页是不同分页概念，均保留原来源','最早一份试查结果未单记请求起始时刻，仅留标准观察；最终导入代表记录均有实际请求起始和接收时间'],next_run='重读当前1459条方向及本轮2148个研究词，跳过历史、别名与排除项；从其他未探索Sorftime US分支重新抽样')
(RUN/'automation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
progress=json.loads((RUN/'progress.json').read_text(encoding='utf-8'));progress.update(found=3,pending_verification=3,failed_numeric=118,excluded=25,remaining=37,imported=149,completed_at=now,next_run=report['next_run'])
(RUN/'progress.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2),encoding='utf-8')
memory=Path(r'C:\Users\27310\.codex\automations\5-20\memory.md')
memo=f'''\n\n# {now}：5-20方向选品自动运行\n- 先读取工作库两张必需表、当前两技能及配套规则和既有调研。写前方向1310条；扩展历史索引30019词。仅Sorftime US；本轮种子746828740，选定旅行、首饰配件、零售陈列、工业材料/机械和浴室分支93个返回节点，不放回打乱并完成关键词1–3页。树22次、category_keywords280次（含初始父节点空页1次），143个正常空页未重试；2519条标准观察、2148个唯一关键词。\n- 严格执行monthly_search_volume>1000与search_result_top3_pages_new_product_3m_count_share>15%；新品销售占比、P1、同形态、评分竞争及趋势均not_run。最终合并新方向149条：达标3、待验证3、数值失败118、规则排除25。目标40未达，尚缺37；仅本轮选定范围完成，不能称全站无更多方向。\n- 达标原词：family passport holder（16683；17.00%）、lab diamond（1577；18.00%）、national park pass sleeve（1027；33.82%）。待验证：2packbag with vacuum（具体真空袋/泵结构不明）、body dryer for bathroom、bathroom wall heater（浴室电器结构、防水与合规资料不足）。历史/明显同义跳过1143词；307个纯品牌、宽词或无可靠具体形态的词不可导入，没有伪造方向键。hot towel warmer、money belt、shoe dryer、foldable shopping bag with wheels等历史形态及近义均跳过。\n- 已按用户授权调用product-database-import，内部预览后导入149条至根目录工作库共享查重数据库行1317–1465，固定序号1311–1459。6条待复核，143条避雷；更新0。当前1459条方向，B键唯一；旧1316个XML行/序号及其余12个ZIP部件不变，产品/供应链表不变，typed日期与原指标来源逐条独立核验通过，首尾及修正区渲染通过。\n- 发现门饰花环挂钩的中文/方向形态误加节日限定，已仅修正本轮第1327行B/D为wreath hanger/门饰花环挂钩，数值失败结论不变。最终SHA256：{result['database_sha256_after']}。\n- 报告：E:/10.5-脚本/output/direction-20261029-1652/automation-report.json；新方向与原因directions-and-reasons.csv；全部2148个查询词与逐词原因queried-keywords-and-reasons.csv；final-records.json、preview.json、result.json；写前快照database-before-import.xlsx。只保存标准方向/所需指标/来源页和紧凑进度，无原始响应、ASIN缓存或工具日志。\n- 下轮重读最新工作库及本轮全部研究词，跳过本轮149组及别名/排除/不可导入研究词，继续其他未探索Sorftime US节点；不重导本批。\n'''
memory.parent.mkdir(parents=True,exist_ok=True)
with memory.open('a',encoding='utf-8') as f:f.write(memo)
print(json.dumps({'completed_at':now,'found':3,'pending':3,'failed_numeric':118,'excluded':25,'imported':149,'database_total':1459,'sha256':result['database_sha256_after'],'verified':True,'memory_updated':str(memory)},ensure_ascii=False))
