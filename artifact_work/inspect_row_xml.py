import zipfile
path=r"E:\10.5-脚本\shared-direction-database-us-working.xlsx"
with zipfile.ZipFile(path) as z:
    data=z.read("xl/worksheets/sheet2.xml").decode()
print(data[:400])
print(data.find('r="7"'), data.find('r="107"'))
for row in (7,107):
    prefix=f'<x:row r="{row}"'
    pos=data.find(prefix)
    print(row,pos,data[pos:pos+180])
