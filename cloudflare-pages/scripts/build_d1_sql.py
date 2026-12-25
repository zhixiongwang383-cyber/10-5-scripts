"""将导出的双站 JSON 数据打包为分片 D1 SQL 文件，确保每片大小适中、原子安全导入。"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
SQL_DIR = BUILD / "d1_sql"


def sql_val(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def main():
    SQL_DIR.mkdir(parents=True, exist_ok=True)
    for old in SQL_DIR.glob("*.sql"):
        old.unlink()

    jp_dump = json.loads((BUILD / "d1_jp_dump.json").read_text("utf-8"))
    us_state = (BUILD / "us_state.json").read_text("utf-8")

    # 顺序满足外键约束：offers 在 reviews/scenarios 之前
    order = ["directions", "snapshots", "offers", "trends", "reviews", "scenarios", "favorites", "settings"]
    stmts = []
    for table in order:
        info = jp_dump[table]
        cols = info["cols"]
        col_list = ",".join(cols)
        rows = info["rows"]
        # trends 表用批量多行 INSERT 减少语句数量
        if table == "trends":
            chunk = 80
            for i in range(0, len(rows), chunk):
                vals = ",".join("(" + ",".join(sql_val(x) for x in r) + ")" for r in rows[i : i + chunk])
                stmts.append(f"INSERT OR REPLACE INTO trends({col_list}) VALUES {vals};")
        else:
            for r in rows:
                vals = ",".join(sql_val(x) for x in r)
                stmts.append(f"INSERT OR REPLACE INTO {table}({col_list}) VALUES({vals});")

    # us_state 按 40KB 分片写入，避免触发 D1 单条 SQL 100KB 上限
    chunk_size = 40_000
    stmts.append("DELETE FROM us_state WHERE key='main' OR key LIKE 'chunk:%';")
    n_chunks = 0
    for i in range(0, len(us_state), chunk_size):
        key = f"chunk:{n_chunks:04d}"
        stmts.append(
            f"INSERT INTO us_state(key,payload,updated_at) VALUES('{key}',"
            + sql_val(us_state[i : i + chunk_size])
            + ",'2026-12-22T23:00:00+08:00');"
        )
        n_chunks += 1
    stmts.append(
        "INSERT OR REPLACE INTO us_state(key,payload,updated_at) VALUES('meta',"
        + sql_val(json.dumps({"chunks": n_chunks}))
        + ",'2026-12-22T23:00:00+08:00');"
    )

    # 按每片 <= 280 KB 拆分，确保 D1 远端导入快速稳定
    part = 1
    buf = []
    buf_bytes = 0
    files = []
    for s in stmts:
        b = len(s.encode("utf-8")) + 1
        if buf and buf_bytes + b > 280_000:
            p = SQL_DIR / f"seed_{part:02d}.sql"
            p.write_text("\n".join(buf) + "\n", "utf-8")
            files.append((p.name, p.stat().st_size, len(buf)))
            part += 1
            buf = []
            buf_bytes = 0
        buf.append(s)
        buf_bytes += b
    if buf:
        p = SQL_DIR / f"seed_{part:02d}.sql"
        p.write_text("\n".join(buf) + "\n", "utf-8")
        files.append((p.name, p.stat().st_size, len(buf)))

    print(f"[D1 SQL] generated {len(files)} parts:")
    for name, size, count in files:
        print(f"  {name}: {size/1024:.1f} KB ({count} statements)")


if __name__ == "__main__":
    main()
