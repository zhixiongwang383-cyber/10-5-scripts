import importlib.util,json,datetime as dt
from pathlib import Path
RUN=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wrapped',RUN.parent/'direction-20261029-1155/import_with_existing_styles.py')
wrapped=importlib.util.module_from_spec(spec);spec.loader.exec_module(wrapped);m=wrapped.m
old=json.loads((RUN/'result.json').read_text(encoding='utf-8'))
db=Path(old['database']);source=(RUN/'database-before-import.xlsx').read_bytes();current=db.read_bytes()
assert m.digest(current)==old['database_sha256_after'],'Concurrent database change'
before=m.workbook_state(source);state=m.workbook_state(current)
records=json.loads((RUN/'final-records.json').read_text(encoding='utf-8'))
hist=set(json.loads((RUN/'history-index.json').read_text(encoding='utf-8'))['normalized_terms'])
now=dt.datetime.now(m.LOCAL)
previews,chosen,skipped,invalid=m.make_preview(records,before,now,hist)
assert len(chosen)==149 and not skipped and not invalid
items=[];changes=[]
for i,rec in enumerate(chosen,1):
 vals=m.values_for(rec,before['max_serial']+i);row=before['last_row']+i
 previous=state['records'][len(before['records'])+i-1]
 diff=[ci for ci,(a,b) in enumerate(zip(vals,previous['values'])) if a!=b]
 if diff:
  assert row==1327 and set(diff)=={1,3},(row,diff)
  changes.append({'row':row,'columns':['B','D'],'reason':'源词未限定节日；名称改为门饰花环挂钩'})
 items.append({'candidate_ids':rec['_input_ids'],'row':row,'serial':vals[0],'keyword':rec['_keyword'],'direction_key':rec['_key'],'values':vals})
assert len(changes)==1
tmp=db.with_name(db.name+'.correction.tmp');assert not tmp.exists()
try:
 m.package(source,tmp,before['sheet_path'],m.append_xml(before,items))
 m.validate(source,tmp,before,items)
 with m.exclusive_snapshot(db) as latest:
  assert m.digest(latest)==m.digest(current),'Concurrent database change'
  m.atomic_replace_existing(tmp,db)
 checks=m.validate(source,db,before,items)
 old.update(checks);old.update(records=items,preview=previews,input_sha256=m.digest((RUN/'final-records.json').read_bytes()),label_corrections=changes,completed_at=now.isoformat())
 m.dump(RUN/'result.json',old)
 preview=dict(old);preview.update(status='preview_only',database_written=False,preview_time=now.isoformat())
 m.dump(RUN/'preview.json',preview)
 m.dump(RUN/'label-correction.json',{'changes':changes,'database_sha256_before_correction':m.digest(current),'database_sha256_after':checks['database_sha256_after']})
 print(json.dumps({'corrected_row':1327,'checks':checks},ensure_ascii=False))
finally:
 if tmp.exists():tmp.unlink()
