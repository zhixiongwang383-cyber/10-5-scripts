import re, zipfile
p=r"E:\10.5-脚本\artifact_work\product-db-before-margin-cleanup-20261008.xlsx"
with zipfile.ZipFile(p) as z:
    s=z.read("xl/worksheets/sheet2.xml").decode()
    for cell in ("AK9","AN9"):
        m=re.search(rf'<x:c r="{cell}"[^>]*>.*?</x:c>',s,re.DOTALL)
        print(cell,m.group(0)[:700] if m else None)
    for name in z.namelist():
        if name.startswith("xl/drawings/") and name.endswith(".xml"):
            d=z.read(name).decode()
            print(name,d[:500])
            print("anchors",len(re.findall(r"<[^>]*oneCellAnchor",d)))
