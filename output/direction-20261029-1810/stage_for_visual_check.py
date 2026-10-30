import importlib.util,json,datetime as dt,sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('style_wrapper',R/'import_with_existing_styles.py')
w=importlib.util.module_from_spec(s);s.loader.exec_module(w);m=w.m
data=m.DEFAULT_DB.read_bytes();before=m.workbook_state(data)
records=json.loads((R/'final-records.json').read_text(encoding='utf-8'))
history=json.loads((R/'history-index.json').read_text(encoding='utf-8-sig'))
preview,chosen,skipped,invalid=m.make_preview(records,before,dt.datetime.now(m.LOCAL),{m.normalized(x) for x in history['normalized_terms']})
assert len(chosen)==124 and not skipped and not invalid
rows=[]
for i,rec in enumerate(chosen,1):
    values=m.values_for(rec,before['max_serial']+i)
    rows.append({'row':before['last_row']+i,'serial':values[0],'values':values,'keyword':rec['_keyword'],'direction_key':rec['_key']})
target=R/'database-pending-preview.xlsx'
m.package(data,target,before['sheet_path'],m.append_xml(before,rows))
checked=m.validate(data,target,before,rows)
checked.update(staged_path=str(target),first_row=rows[0]['row'],last_row=rows[-1]['row'],count=len(rows),source_sha256=m.digest(data))
m.dump(R/'staged-validation.json',checked)
print(json.dumps(checked,ensure_ascii=False))
