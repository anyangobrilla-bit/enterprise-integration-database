"""Run every query in queries.sql against central.db and write results.md.

Run:  python3 run_queries.py
"""
import os
import re
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))


def split_queries(text):
    blocks = re.split(r"^-- name: (.+)$", text, flags=re.M)
    # blocks = [preamble, name1, sql1, name2, sql2, ...]
    return [(blocks[i].strip(), blocks[i + 1].strip()) for i in range(1, len(blocks), 2)]


def to_markdown(cols, rows):
    if not rows:
        return "_No rows returned._\n"
    fmt = lambda v: "" if v is None else (f"{v:,.2f}" if isinstance(v, float) else str(v))
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def main():
    con = sqlite3.connect(os.path.join(HERE, "central.db"))
    with open(os.path.join(HERE, "queries.sql"), encoding="utf-8") as f:
        queries = split_queries(f.read())
    out = ["# Query results\n"]
    for name, sql in queries:
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        out.append(f"## {name}\n\n```sql\n{sql}\n```\n\n{to_markdown(cols, rows)}")
        print(f"{name}: {len(rows)} rows")
    con.close()
    with open(os.path.join(HERE, "results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("Wrote results.md")


if __name__ == "__main__":
    main()
