"""Current-run wrapper around the inspected, lossless XML append utilities.

Defaults are intentionally this run's explicit files. No previous batch is
re-executed, and the old rule text is replaced by the current 3000 / 12 rules.
"""
import importlib.util,io,json,sys
from pathlib import Path
import openpyxl
ROOT=Path(r'E:\10.5-脚本');RUN=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lossless_direction_import',ROOT/'output/direction-20261028-auto-current/import_run.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old_state=m.workbook_state
def state_with_existing_styles(data):
    state=old_state(data)
    wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=False)
    rows=list(wb['共享查重数据库'].iter_rows())
    fits=[r for r in rows[6:] if r[1].number_format=='General' and all(r[i].alignment.wrap_text for i in (7,9,10)) and all(m.is_date_format(r[i].number_format) for i in (4,5))]
    if not fits:raise ValueError('No existing wrapped style with correct date columns')
    state['styles']=[c._style_id for c in fits[-1][:11]]
    for r in rows[6:]:
        if r[8].value in {'待复核','避雷'} and r[8].number_format=='General' and r[8].alignment.wrap_text:
            state['status_styles'][r[8].value]=r[8]._style_id
    wb.close();return state
m.workbook_state=state_with_existing_styles
def values_for(rec,serial):
    cn=m.clean_text(rec['chinese'])
    stamp=rec['_call_time'].replace(tzinfo=None)
    bits=['Sorftime US category_keywords',f"node_id={rec['node_id']}",f"page={rec['page']}",'category_keywords页码范围=1-3',f"时间精度={rec['timestamp_precision']}",rec['source_time_basis'],'实际查询日='+str(stamp.date()),'本轮仅执行monthly_search_volume>3000及search_result_top3_pages_new_product_3m_count_share>12%；指标仅属原关键词，不相加别名、不重标为子形态。']
    if rec.get('timestamp_precision')!='date_only':bits.insert(1,rec['_call_time'].isoformat())
    else:bits.insert(1,'逐请求时分秒未记录；E/F为仅日期值，不代表午夜调用')
    aliases=[x for x in rec.get('aliases',[]) if x!=rec['_keyword']]
    if aliases:bits.append('同形态/近义归并：'+' / '.join(aliases[:4])+('；完整别名指标见本轮方向记录' if len(aliases)>4 else ''))
    return [serial,rec['_key'],rec['_keyword'],cn,rec['_first_call_time'].replace(tzinfo=None),stamp,rec['_source'],m.metric_result(rec),rec['_database_status'],rec['_reason']+'；'+m.PAUSED,'；'.join(bits)]
m.values_for=values_for
m.RUN=RUN
if __name__=='__main__':
    sys.argv=[sys.argv[0],'--input',str(RUN/'final-records.json'),'--database',str(ROOT/'shared-direction-database-us-working.xlsx'),'--output-dir',str(RUN),'--history-file',str(RUN/'history-index.json'),*sys.argv[1:]]
    m.main()
