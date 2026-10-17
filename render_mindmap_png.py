from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


COLORS = [
    ("#DFF3E4", "#2F855A"),
    ("#E8E1F8", "#6B46C1"),
    ("#DCEBFA", "#2B6CB0"),
    ("#FDE8CF", "#C05621"),
    ("#D7F0F1", "#137C8B"),
    ("#DCEBFA", "#2C5282"),
    ("#FDE2E2", "#C53030"),
    ("#E9EDF2", "#4A5568"),
]


def parse_mindmap(path: Path) -> tuple[str, list[tuple[str, list[str]]]]:
    lines = [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    root = "Amazon精铺采购发货"
    branches: list[tuple[str, list[str]]] = []
    current = None
    for raw in lines:
        indent = len(raw) - len(raw.lstrip())
        value = raw.strip()
        if value == "mindmap":
            continue
        if indent == 2 and value.startswith("root"):
            m = re.search(r"root\(\((.*?)\)\)", value)
            if m:
                root = m.group(1)
        elif indent == 4:
            current = value
            branches.append((current, []))
        elif indent >= 6 and current is not None:
            branches[-1][1].append(value)
    return root, branches


def font(path_candidates: list[str], size: int):
    for p in path_candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    raise FileNotFoundError("Chinese font not found")


def text_width(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    if text_width(draw, text, fnt) <= max_width:
        return [text]
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        if current and text_width(draw, candidate, fnt) > max_width:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def rounded_box(draw, xy, fill, outline, radius=24, width=3):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_centered(draw, lines, box, fnt, fill):
    x1, y1, x2, y2 = box
    line_h = fnt.size + 10
    total_h = len(lines) * line_h - 10
    y = y1 + (y2 - y1 - total_h) / 2
    for line in lines:
        w = text_width(draw, line, fnt)
        draw.text(((x1 + x2 - w) / 2, y), line, font=fnt, fill=fill)
        y += line_h


def build(input_path: Path, output_path: Path) -> None:
    root, branches = parse_mindmap(input_path)
    font_paths = [r"C:\Windows\Fonts\Deng.ttf", r"C:\Windows\Fonts\NotoSansSC-VF.ttf", r"C:\Windows\Fonts\simhei.ttf"]
    title_font = font(font_paths, 52)
    root_font = font(font_paths, 36)
    branch_font = font(font_paths, 30)
    child_font = font(font_paths, 24)
    small_font = font(font_paths, 22)

    width, height = 3600, 2400
    img = Image.new("RGB", (width, height), "#F8FAFC")
    draw = ImageDraw.Draw(img)
    draw.text((140, 70), "Amazon精铺采购发货工作流总览", font=title_font, fill="#163A5F")
    draw.text((145, 142), "领星ERP执行 + Codex本地计划 + 人工回填闭环", font=small_font, fill="#52606D")
    draw.line((140, 205, width - 140, 205), fill="#B7C9D6", width=3)

    cx, cy = width // 2, 1240
    root_box = (cx - 330, cy - 100, cx + 330, cy + 100)
    rounded_box(draw, root_box, "#1F4E78", "#163A5F", radius=42, width=5)
    draw_centered(draw, wrap_text(draw, root, root_font, 560), root_box, root_font, "white")

    left = branches[:4]
    right = branches[4:]
    positions = []
    top_y = 330
    gap = 470
    for idx, branch in enumerate(left):
        positions.append((branch, 180, top_y + idx * gap, "left", idx))
    for idx, branch in enumerate(right):
        positions.append((branch, 2460, top_y + idx * gap, "right", idx + 4))

    for (name, children), x, y, side, color_idx in positions:
        bg, border = COLORS[color_idx % len(COLORS)]
        branch_box = (x, y, x + 960, y + 100)
        # connector from root to branch title
        start = (root_box[0] if side == "left" else root_box[2], cy)
        end = (branch_box[2] if side == "left" else branch_box[0], branch_box[1] + 50)
        draw.line((start[0], start[1], end[0], end[1]), fill="#A0AEC0", width=6)
        rounded_box(draw, branch_box, bg, border, radius=28, width=4)
        draw_centered(draw, wrap_text(draw, name, branch_font, 880), branch_box, branch_font, border)

        child_h = 58
        child_gap = 14
        child_x = x + 80 if side == "left" else x + 20
        child_w = 820
        child_top = y + 125
        branch_anchor = (branch_box[2] if side == "left" else branch_box[0], branch_box[1] + 50)
        child_anchor_x = child_x + child_w if side == "left" else child_x
        for j, child in enumerate(children):
            cy1 = child_top + j * (child_h + child_gap)
            child_box = (child_x, cy1, child_x + child_w, cy1 + child_h)
            draw.line((branch_anchor[0], branch_anchor[1], child_anchor_x, cy1 + child_h / 2), fill="#CBD5E0", width=3)
            rounded_box(draw, child_box, "white", border, radius=18, width=2)
            lines = wrap_text(draw, child, child_font, child_w - 40)
            draw_centered(draw, lines[:2], child_box, child_font, "#243447")

    footer = "唯一键：product_id + ASIN + 店铺 + 站点  |  证据：ERP导出、照片、标签、物流截图、签收回执"
    fw = text_width(draw, footer, small_font)
    draw.text(((width - fw) / 2, height - 75), footer, font=small_font, fill="#718096")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", optimize=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: render_mindmap_png.py INPUT.mmd OUTPUT.png")
    build(Path(sys.argv[1]), Path(sys.argv[2]))
