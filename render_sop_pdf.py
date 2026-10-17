from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    LongTable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)


def register_font() -> str:
    candidates = [
        Path(r"C:\Windows\Fonts\Deng.ttf"),
        Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            pdfmetrics.registerFont(TTFont("CJK", str(candidate)))
            return "CJK"
    raise FileNotFoundError("No Chinese font found in C:\\Windows\\Fonts")


def clean_inline(text: str) -> str:
    text = re.sub(r"!\[([^]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    return html.escape(text)


def table_cells(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def is_separator(line: str) -> bool:
    cells = table_cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells)


def make_table(rows: list[list[str]], font: str):
    if not rows:
        return Spacer(1, 2)
    col_count = max(len(row) for row in rows)
    normalized = [row + [""] * (col_count - len(row)) for row in rows]
    data = []
    for r, row in enumerate(normalized):
        cells = []
        for cell in row:
            style = ParagraphStyle(
                "table",
                fontName=font,
                fontSize=7.2 if r else 7.4,
                leading=9.2,
                textColor=colors.white if r == 0 else colors.HexColor("#243447"),
            )
            cells.append(Paragraph(clean_inline(cell), style))
        data.append(cells)
    available = 180 * mm
    widths = [available / col_count] * col_count
    # Give the first column a little more room for common checklists and object names.
    if col_count >= 3:
        widths[0] = available * 0.22
        remaining = available - widths[0]
        widths[1:] = [remaining / (col_count - 1)] * (col_count - 1)
    table = LongTable(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F7FAFC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F7FAFC"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C9D6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def build(pdf_path: Path, markdown_path: Path) -> None:
    font = register_font()
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "title", parent=styles["Title"], fontName=font, fontSize=22, leading=28,
        textColor=colors.HexColor("#163A5F"), alignment=TA_CENTER, spaceAfter=9 * mm,
    )
    subtitle = ParagraphStyle(
        "subtitle", parent=styles["Normal"], fontName=font, fontSize=10, leading=15,
        textColor=colors.HexColor("#52606D"), alignment=TA_CENTER, spaceAfter=12 * mm,
    )
    h1 = ParagraphStyle(
        "h1", parent=styles["Heading1"], fontName=font, fontSize=15, leading=19,
        textColor=colors.HexColor("#163A5F"), spaceBefore=8 * mm, spaceAfter=3 * mm,
    )
    h2 = ParagraphStyle(
        "h2", parent=styles["Heading2"], fontName=font, fontSize=12.5, leading=16,
        textColor=colors.HexColor("#1F4E78"), spaceBefore=5 * mm, spaceAfter=2 * mm,
    )
    h3 = ParagraphStyle(
        "h3", parent=styles["Heading3"], fontName=font, fontSize=10.5, leading=14,
        textColor=colors.HexColor("#334E68"), spaceBefore=3 * mm, spaceAfter=1 * mm,
    )
    body = ParagraphStyle(
        "body", parent=styles["BodyText"], fontName=font, fontSize=9.4, leading=14,
        textColor=colors.HexColor("#243447"), alignment=TA_LEFT, spaceAfter=2.2 * mm,
    )
    bullet = ParagraphStyle(
        "bullet", parent=body, leftIndent=5 * mm, firstLineIndent=-3.5 * mm, bulletIndent=0,
        spaceAfter=1.4 * mm, wordWrap="CJK",
    )
    code = ParagraphStyle(
        "code", parent=body, fontName=font, fontSize=8.2, leading=11.5,
        backColor=colors.HexColor("#F3F6F9"), borderColor=colors.HexColor("#D9E2EC"),
        borderWidth=0.4, borderPadding=5, spaceBefore=2 * mm, spaceAfter=3 * mm,
    )

    doc = SimpleDocTemplate(
        str(pdf_path), pagesize=A4, rightMargin=15 * mm, leftMargin=15 * mm,
        topMargin=16 * mm, bottomMargin=15 * mm, title="FBA采购发货标准作业流程",
        author="Codex",
    )

    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    story = []
    in_code = False
    code_lines: list[str] = []
    i = 0
    first_h1 = True
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            if in_code:
                story.append(Paragraph(html.escape("\n".join(code_lines)).replace("\n", "<br/>"), code))
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            text = clean_inline(heading.group(2))
            if level == 1 and first_h1:
                story.append(Spacer(1, 16 * mm))
                story.append(Paragraph(text, title))
                story.append(Paragraph("Amazon US 精铺采购、FBA发货与物流跟踪作业手册", subtitle))
                story.append(HRFlowable(width="100%", thickness=1.2, color=colors.HexColor("#4C7EA8"), spaceAfter=5 * mm))
                first_h1 = False
            else:
                story.append(Paragraph(text, {1: h1, 2: h2, 3: h3}[level]))
            i += 1
            continue
        if line.strip() == "---":
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#CBD5E0"), spaceBefore=2 * mm, spaceAfter=2 * mm))
            i += 1
            continue
        if line.lstrip().startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            rows = [table_cells(line)]
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|") and lines[i].strip():
                rows.append(table_cells(lines[i]))
                i += 1
            story.append(make_table(rows, font))
            story.append(Spacer(1, 3 * mm))
            continue
        list_match = re.match(r"^\s*[-*]\s+(.*)$", line)
        if list_match:
            story.append(Paragraph("- " + clean_inline(list_match.group(1)), bullet))
            i += 1
            continue
        ordered = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
        if ordered:
            story.append(Paragraph(f"{ordered.group(1)}. {clean_inline(ordered.group(2))}", bullet))
            i += 1
            continue
        if not line.strip():
            story.append(Spacer(1, 1.4 * mm))
        else:
            story.append(Paragraph(clean_inline(line), body))
        i += 1

    def footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#718096"))
        canvas.drawString(15 * mm, 8 * mm, "FBA采购发货工作包 | 领星ERP + 本地人工回执")
        canvas.drawRightString(A4[0] - 15 * mm, 8 * mm, f"第 {doc_obj.page} 页")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: render_sop_pdf.py INPUT.md OUTPUT.pdf")
    build(Path(sys.argv[2]), Path(sys.argv[1]))
