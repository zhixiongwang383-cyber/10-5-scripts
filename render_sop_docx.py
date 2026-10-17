from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(r"E:/10.5-脚本/outputs/Amazon_精铺_领星ERP本地工作流包_20261017")
md_path = ROOT / "01_FBA采购发货SOP.md"
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.65); sec.bottom_margin = Inches(0.65); sec.left_margin = Inches(0.7); sec.right_margin = Inches(0.7)

def set_run(run, size=9.5, bold=False, color="000000"):
    run.font.name = "Microsoft YaHei"; run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size); run.bold = bold; run.font.color.rgb = RGBColor.from_string(color)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = tcPr.find(qn("w:shd"))
    if shd is None: shd = OxmlElement("w:shd"); tcPr.append(shd)
    shd.set(qn("w:fill"), fill)

def border(cell, color="D9E1F2"):
    tcPr = cell._tc.get_or_add_tcPr(); borders = tcPr.first_child_found_in("w:tcBorders")
    if borders is None: borders = OxmlElement("w:tcBorders"); tcPr.append(borders)
    for edge in ("top","left","bottom","right","insideH","insideV"):
        el = borders.find(qn("w:"+edge))
        if el is None: el = OxmlElement("w:"+edge); borders.append(el)
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "6"); el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)

def add_para(text, style=None, space_after=4):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after); p.paragraph_format.line_spacing = 1.12
    r = p.add_run(text); set_run(r)
    return p

def add_table(rows):
    if not rows: return
    cols = max(len(r) for r in rows)
    t = doc.add_table(rows=1, cols=cols); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = "Table Grid"
    for j, val in enumerate(rows[0]):
        c=t.rows[0].cells[j]; c.text=""; p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        r=p.add_run(val); set_run(r,8.2,True,"FFFFFF"); shade(c,"1F4E78"); border(c)
    for ri,row in enumerate(rows[1:], start=1):
        cells=t.add_row().cells
        for j in range(cols):
            val = row[j] if j < len(row) else ""
            c=cells[j]; c.text=""; p=c.paragraphs[0]; p.paragraph_format.space_after=Pt(0)
            r=p.add_run(val); set_run(r,8.0); border(c)
            if ri % 2 == 0: shade(c,"F7FAFC")
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    doc.add_paragraph().paragraph_format.space_after = Pt(1)

styles=doc.styles
styles["Normal"].font.name="Microsoft YaHei"; styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"),"Microsoft YaHei"); styles["Normal"].font.size=Pt(9.5)
for name,size in [("Title",20),("Heading 1",14),("Heading 2",11.5),("Heading 3",10.5)]:
    st=styles[name]; st.font.name="Microsoft YaHei"; st._element.rPr.rFonts.set(qn("w:eastAsia"),"Microsoft YaHei"); st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor(0,0,0)

p=doc.add_paragraph(style="Title"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run("FBA采购发货标准作业流程"); set_run(r,20,True)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run("领星ERP执行底座与本地Codex工作包"); set_run(r,12,True,"1F4E78")
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run("版本 1.0  |  2026年10月17日"); set_run(r,9)
doc.add_paragraph()
add_para("本SOP适用于从产品筛选、供应商核价、采购下单、ERP收货、质检、装箱、FBA货件交接到物流收货核对的本地协同流程。领星ERP保存实际执行记录，本地模板保存计划、审批、版本、证据和差异报告。")
add_para("使用时请先阅读工作包根目录的 00_README_使用说明.md，再打开 04_FBA采购发货人工填写模板.xlsx。")
doc.add_page_break()

lines=md_path.read_text(encoding="utf-8-sig").splitlines()
i=0; in_code=False; code=[]; table=[]
while i < len(lines):
    line=lines[i]
    if line.startswith("# "):
        i+=1; continue
    if line.startswith("```"):
        if not in_code:
            in_code=True; code=[]
        else:
            p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(0.2); p.paragraph_format.space_after=Pt(4)
            for c_line in code:
                r=p.add_run(c_line+"\n"); set_run(r,8.2); r.font.name="Consolas"; r._element.rPr.rFonts.set(qn("w:eastAsia"),"Consolas")
            in_code=False
        i+=1; continue
    if in_code:
        code.append(line); i+=1; continue
    if line.startswith("|"):
        row=[x.strip() for x in line.strip().strip("|").split("|")]
        if all(set(x) <= set("-:") for x in row):
            i+=1; continue
        table.append(row); i+=1
        if i>=len(lines) or not lines[i].startswith("|"):
            add_table(table); table=[]
        continue
    if line.startswith("### "):
        p=doc.add_paragraph(style="Heading 3"); r=p.add_run(line[4:]); set_run(r,10.5,True); i+=1; continue
    if line.startswith("## "):
        p=doc.add_paragraph(style="Heading 2"); r=p.add_run(line[3:]); set_run(r,11.5,True); i+=1; continue
    if line.startswith("- "):
        p=doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after=Pt(2); r=p.add_run(line[2:]); set_run(r); i+=1; continue
    if re.match(r"^\d+\. ", line):
        p=doc.add_paragraph(style="List Number"); p.paragraph_format.space_after=Pt(2); r=p.add_run(re.sub(r"^\d+\. ","",line)); set_run(r); i+=1; continue
    if line.strip(): add_para(line)
    else: doc.add_paragraph().paragraph_format.space_after=Pt(1)
    i+=1

for section in doc.sections:
    p=section.footer.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run("FBA采购发货SOP  |  版本1.0  |  2026-10-17"); set_run(r,8,False,"666666")
doc.core_properties.title="FBA采购发货标准作业流程"; doc.core_properties.subject="领星ERP与本地Codex工作包"; doc.core_properties.author="Codex"
doc.save(ROOT/"01_FBA采购发货SOP.docx")
print(ROOT/"01_FBA采购发货SOP.docx")
