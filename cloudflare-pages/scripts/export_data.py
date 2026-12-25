"""导出本地双站数据与内嵌商品图片，用于 Cloudflare Pages + D1 + KV 部署。"""

import gzip
import io
import json
import shutil
import sqlite3
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "dashboard"
OUT = ROOT / "cloudflare-pages"
BUILD = OUT / "build"
PUBLIC = OUT / "public"
IMG_DIR = PUBLIC / "_img"

sys.path.insert(0, str(DASHBOARD))
import jp_workspace  # noqa: E402
import server  # noqa: E402


def optimize_image(raw_bytes: bytes, max_side: int = 320, quality: int = 78) -> bytes:
    with Image.open(io.BytesIO(raw_bytes)) as im:
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="WEBP", quality=quality, method=5)
        return buf.getvalue()


def export_login_bg():
    raw_bg = OUT / "assets-raw" / "login-bg-raw.jpg"
    if not raw_bg.exists():
        return
    with Image.open(raw_bg) as im:
        im = im.convert("RGB")
        im.thumbnail((1920, 1080), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="WEBP", quality=84, method=5)
        (PUBLIC / "login-bg.webp").write_bytes(buf.getvalue())
        print(f"[Login BG] login-bg.webp={len(buf.getvalue())/1024:.1f}KB ({im.size[0]}x{im.size[1]})")


def sync_frontend():
    """单独同步工作台界面，保留云端登录功能，不导出数据或商品图片。"""
    PUBLIC.mkdir(parents=True, exist_ok=True)
    preserve = {"login.html", "login-bg.webp", "auth-bar.js", "index.html"}
    for item in (DASHBOARD / "public").iterdir():
        if item.is_file() and item.name not in preserve:
            shutil.copy2(item, PUBLIC / item.name)
    # 若云端 index.html 尚未存在，则先复制原始模板再注入 auth-bar.js
    idx_dst = PUBLIC / "index.html"
    idx_src = (DASHBOARD / "public" / "index.html").read_text("utf-8")
    idx_cloud = idx_src.replace(
        '<script type="module" src="/market.js"',
        '<script src="/auth-bar.js?v=20261223"></script>\n    <script type="module" src="/market.js"',
    ).replace(
        '<small>本地工作区 · Excel 只读</small>',
        '<small>Cloudflare 云端工作区</small>',
    )
    idx_dst.write_text(idx_cloud, "utf-8")


def export_us():
    ws = server.Workspace()
    ws.refresh()
    sync_frontend()

    # 2. 导出并压缩 307 张内嵌商品图到 public/_img/<asin>.webp
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for old in IMG_DIR.iterdir():
        if old.is_file():
            old.unlink()

    img_total_raw = 0
    img_total_opt = 0
    img_asins = []
    with zipfile.ZipFile(server.BOOK) as zf:
        for asin, media_path in sorted(ws.images.items()):
            raw = zf.read(media_path)
            img_total_raw += len(raw)
            opt = optimize_image(raw)
            img_total_opt += len(opt)
            (IMG_DIR / f"{asin}.webp").write_bytes(opt)
            img_asins.append(asin)

    # 3. 构建 KV 数据包
    BUILD.mkdir(parents=True, exist_ok=True)
    us_base = {
        "data": ws.data,
        "offers": ws.offers,
        "trends": ws.trends,
        "seed": ws.seed,
        "avoids": sorted(ws.avoids),
        "imageAsins": img_asins,
    }
    us_base_bytes = server.encode(us_base)
    us_base_gz = gzip.compress(us_base_bytes, compresslevel=6)
    (BUILD / "kv_us_base.json").write_bytes(us_base_bytes)
    (BUILD / "kv_us_base.json.gz").write_bytes(us_base_gz)

    us_history_bytes = server.encode(sorted(ws.history))
    us_history_gz = gzip.compress(us_history_bytes, compresslevel=6)
    (BUILD / "kv_us_history.json").write_bytes(us_history_bytes)
    (BUILD / "kv_us_history.json.gz").write_bytes(us_history_gz)

    # 导出预计算好的当前全量 US workspace（也作为交叉验证基准）
    # 供应商联系方式属于各自工作区，不随选品数据导出或覆盖云端记录。
    snapshot = json.loads(gzip.decompress(ws.full_data()))
    snapshot.pop("development", None)
    full_json = server.encode(snapshot)
    (BUILD / "ref_us_workspace.json").write_bytes(full_json)

    # 导出当前本地 US state，供写入 D1 us_state 表
    state_json = server.encode({k: v for k, v in ws.state.items() if k != "development"})
    (BUILD / "us_state.json").write_bytes(state_json)

    print(
        f"[US] base={len(us_base_bytes)/1024:.1f}KB (gz={len(us_base_gz)/1024:.1f}KB), "
        f"history={len(us_history_bytes)/1024:.1f}KB (gz={len(us_history_gz)/1024:.1f}KB, {len(ws.history)} terms), "
        f"state={len(state_json)/1024:.1f}KB, "
        f"ref_workspace={len(full_json)/1024:.1f}KB"
    )
    print(
        f"[US Images] count={len(img_asins)}, "
        f"raw={img_total_raw/1024/1024:.2f}MB -> webp={img_total_opt/1024/1024:.2f}MB"
    )


def export_jp():
    jp_path = jp_workspace.FILE
    if not jp_path.exists():
        jp_workspace.init(jp_path)
    # 导出参考快照，用于 JS vs Python 交叉验证
    ref_jp = jp_workspace.request("workspace", path=jp_path)
    (BUILD / "ref_jp_workspace.json").write_bytes(server.encode(ref_jp))

    # 导出全部 8 张表的数据为结构化 JSON（便于安全分批导入 D1）
    tables = {}
    with sqlite3.connect(jp_path) as db:
        for table, cols in [
            ("directions", ["word", "keyword", "name", "category", "focus"]),
            ("snapshots", ["word", "period", "payload"]),
            ("offers", ["asin", "payload"]),
            ("trends", ["word", "month", "searches"]),
            ("reviews", ["asin", "payload"]),
            ("scenarios", ["asin", "payload"]),
            ("favorites", ["key"]),
            ("settings", ["key", "payload"]),
        ]:
            rows = db.execute(f"SELECT {','.join(cols)} FROM {table}").fetchall()
            tables[table] = {"cols": cols, "rows": [list(r) for r in rows]}

    jp_dump_bytes = server.encode(tables)
    (BUILD / "d1_jp_dump.json").write_bytes(jp_dump_bytes)
    summary = {k: len(v["rows"]) for k, v in tables.items()}
    print(f"[JP] d1_dump={len(jp_dump_bytes)/1024:.1f}KB, counts={summary}")
    print(f"[JP] ref_workspace={len(server.encode(ref_jp))/1024:.1f}KB")


if __name__ == "__main__":
    export_us()
    export_jp()
    export_login_bg()
