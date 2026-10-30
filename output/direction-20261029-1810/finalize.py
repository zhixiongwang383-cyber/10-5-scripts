import collections,datetime as dt,hashlib,json,sys,zipfile,re
from decimal import Decimal
from pathlib import Path
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')
R=Path(__file__).resolve().parent
F='search_result_top3_pages_new_product_3m_count_share'
def read(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read('automation-report.json');result=read('result.json');records=read('final-records.json');obs=read('normalized-observations.json');stage=read('staged-validation.json')
assert result['status']=='imported' and result['imported']==len(records)==124
db=Path(result['database']);backup=Path(result['backup'])
assert sha(db)==result['database_sha256_after']==stage['database_sha256_after']
with zipfile.ZipFile(backup) as before,zipfile.ZipFile(db) as after:
    changed=[n for n in before.namelist() if before.read(n)!=after.read(n)]
    assert changed==['xl/worksheets/sheet1.xml']
    old_rows=re.findall(rb'<row\b[^>]*(?:/>|>.*?</row>)',before.read(changed[0]),re.S)
    new_rows=re.findall(rb'<row\b[^>]*(?:/>|>.*?</row>)',after.read(changed[0]),re.S)
    assert new_rows[:len(old_rows)]==old_rows and len(new_rows)-len(old_rows)==124
wb=openpyxl.load_workbook(db,read_only=True,data_only=False)
sheet=wb['共享查重数据库'];rows=[x for x in sheet.iter_rows(min_row=7,values_only=True) if x[1]]
assert len(rows)==1654 and len({x[1] for x in rows})==1654
new=rows[-124:]
assert [x[0] for x in new]==list(range(1531,1655))
evidence={(o['keyword'],o['monthly_search_volume'],o[F],o['node_id'],o['page'],o['query_time']) for o in obs}
for row,rec in zip(new,records):
    assert row[1]==rec['direction_key'] and row[2]==rec['keyword'] and row[3]==rec['chinese']
    assert isinstance(row[4],dt.datetime) and isinstance(row[5],dt.datetime)
    assert row[8]==rec['database_status']
    assert (rec['keyword'],rec['monthly_search_volume'],rec[F],rec['node_id'],rec['page'],rec['query_time']) in evidence
    assert str(rec['monthly_search_volume']) in row[7] and str(rec[F]) in row[7]
    assert '>3000' in row[10] and '>12%' in row[10]
    assert all(rec['gate_results'][k]=='not_run' for k in ('new_product_sales_share','p1_price','p1_same_form','competition','trend'))
    if rec['admission_status']=='NOT_QUALIFIED':assert Decimal(rec['monthly_search_volume'])<=3000 or Decimal(rec[F])<=12
    if rec['eligible_for_count']:assert Decimal(rec['monthly_search_volume'])>3000 and Decimal(rec[F])>12
assert collections.Counter(x[8] for x in new)=={'避雷':122,'待复核':2}
product_rows=wb['产品库_ASIN模板'].max_row
wb.close()
visual={}
for label in ('first','last'):
    visual[label]={'actual_png':str(R/f'actual-{label}.png'),'identical_to_visually_reviewed_staging':sha(R/f'actual-{label}.png')==sha(R/f'staged-{label}.png')}
    assert visual[label]['identical_to_visually_reviewed_staging']
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
report.update(status='sampled_scope_complete_below_target_imported',completed_at=now,imported=124,updated=0,import_skipped=0,database_written=True,written_rows=result['written_rows'],fixed_serials=result['fixed_serials'],database_records_after=len(rows),product_sheet_max_row=product_rows,database_sha256_after=sha(db),backup=str(backup),validation={k:result[k] for k in ('unchanged_package_parts','old_xml_rows_unchanged','old_serials_unchanged','all_keys_unique','typed_dates_verified','product_and_supply_sheets_unchanged')},visual_verification=visual,stop_reason='本轮已完成选定节点/分页的局部抽样与复核，未找到20个同时通过查重、排除及两项硬条件的新方向；不能据此声称全站无更多方向',lock_resolution='用户先关闭工作库页面；确认editor_sdk.exe仍持锁后，用户明确允许结束该后台进程。仅结束身份复核后的PID 25684，释放锁后完成原子替换。',next_run='重读当前1654条方向及本轮2163个查询词，跳过新增124组、全部别名及不可导入研究词；从其他未探索Sorftime US叶节点开始，不重导本批。')
(R/'automation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(R/'automation-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
progress=read('progress.json');progress.update(status=report['status'],found=0,pending_verification=2,failed_numeric=105,excluded=17,imported=124,completed_at=now,next_run=report['next_run'])
(R/'progress.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2),encoding='utf-8')
memo=Path(r'C:\Users\27310\.codex\automations\5-20\memory.md');memo.parent.mkdir(parents=True,exist_ok=True)
text=f'''\n\n# {now}：10/29 18:10检查点续跑并闭合入库\n- 续读并保存本聊天真实Sorftime US检查点（起点2026-10-29T10:08:41.952Z）；10/30恢复时先重读最新根目录工作库1530条方向及已有调研，扩展历史索引33982词，避免重复导入同期其他批次。\n- 本轮仅两项严格硬门槛：monthly_search_volume>3000，search_result_top3_pages_new_product_3m_count_share>12%；新品销售占比、P1价格/同形态、评分竞争和趋势均not_run。市场查询仅Sorftime category_tree/category_keywords，没有MJJL、1688或网页替代。\n- 累计保留2231条标准观察、2163个不同关键词、373个可追溯来源页；记录关键词请求396次，包含23页本地64KB整理失败后的重获。中断批次可能另有未保留请求，不把396称为全部实际请求精确总数。只落盘方向层所需原指标/来源页与紧凑进度，无原始响应或ASIN缓存。\n- 完成所选家居、庭院、工业、艺术手工、办公及续查摄影/乐器/理发工具分支的关键词第1—3页。按标准键、核心词、明显同义形态复核后：新达标0/20，待验证2（e ink display：裸屏/整机与供电无线结构未明；womens trimmer：电动/电池及对应资料未返）；数值失败105，排除17。空调宽词、车载摄像头雨罩、数码相框等归历史覆盖，未当作新方向。1609个关键词历史/近义跳过；119个纯品牌、宽泛意图或无法建立具体形态的词不可导入，完整原因在逐词CSV。\n- 按用户自动授权调用product-database-import，内部预览124条新增、0跳过、0不可导入后写入当前工作库共享查重数据库行1537–1660，固定序号1531–1654；122条避雷、2条待复核。当前总1654条方向；产品库_ASIN模板仍{product_rows}行，产品/供应链表均未改。\n- 写入初期因WorkBuddy editor_sdk.exe PID 25684持锁被Windows拒绝；允许只读查看器的锁模式仍无法取得。用户先确认关闭工作库页面，再明确授权结束该后台进程后释放锁，未擅自结束其他WPS/WorkBuddy进程。\n- 原子写入前后SHA256检查、写前快照、独立openpyxl/ZIP核验通过：旧1536个XML行/旧序号不变，其余12个包部件字节不变，新增B键唯一，E/F typed日期、两项原指标及实际源词/node/page/接收时间逐条匹配。实际保存文件渲染A1537:K1538、A1659:K1660，像素与已目视核验暂存图一致。写后SHA256：{sha(db)}。\n- 输出：E:/10.5-脚本/output/direction-20261029-1810/automation-report.json、final-records.json、directions-and-reasons.csv、queried-keywords-and-reasons.csv、queried-keywords.txt、preview.json、result.json；写前快照database-before-import.xlsx。database-pending-preview.xlsx仅内部可视核验暂存，已与最终文件hash核对，不是其他默认工作库。\n- {report['next_run']}\n'''
with memo.open('a',encoding='utf-8') as f:f.write(text)
print(json.dumps({k:report[k] for k in ('completed_at','found','pending_verification','failed_numeric','excluded','imported','written_rows','database_records_after','database_sha256_after')},ensure_ascii=False))
