"""Use the reviewed lossless importer with existing wrapped direction styles."""
import importlib.util,io
from pathlib import Path
import openpyxl
p=Path(r'E:\10.5-脚本\output\direction-20261029-1810\lossless_importer.py')
spec=importlib.util.spec_from_file_location('lossless_importer',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
original=m.workbook_state
def with_existing_styles(data):
 state=original(data)
 wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=False)
 rows=list(wb['共享查重数据库'].iter_rows())
 candidates=[r for r in rows[6:] if r[1].number_format=='General' and all(r[i].alignment.wrap_text for i in (7,9,10)) and all(m.is_date_format(r[i].number_format) for i in (4,5))]
 if not candidates:raise ValueError('No compatible existing wrapped style row')
 state['styles']=[c._style_id for c in candidates[-1][:11]]
 for r in rows[6:]:
  if r[8].value in {'待复核','避雷'} and r[8]._style_id and r[8].number_format=='General' and r[8].alignment.wrap_text:
   state['status_styles'][r[8].value]=r[8]._style_id
 wb.close()
 return state
m.workbook_state=with_existing_styles
if __name__=='__main__':m.main()

