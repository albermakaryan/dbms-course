"""Diagrams for lecture-11-notebook.py (Lecture 11, From one database to a data platform).

Theory diagrams, drawn as SVG (1600 x 900, the dark look of Lectures 4, 7-9)
and saved as PNG files in lecture_11/diagrams/. The notebook calls
render_all() once and shows each PNG with mo.image(). Numbers on a diagram
are outputs of the lecture's step files; each diagram ends with its sources.
The drawing helpers are copied from lecture_9/notebook_tools/diagrams.py.

PNG renderer: cairosvg if it's installed, otherwise headless Chrome/Chromium.
A PNG is redrawn only when its diagram changed (hashes in diagrams/.hashes.json).

    python -m notebook_tools.diagrams      # (from lecture_11/) render them all
"""
import html
import re
from pathlib import Path

# ---- palette: Lecture 4's dark deck (lectures/lecture_4/slides/build_dark.py)
BG, SURF, SURF2, LINE = "#0E1116", "#161B22", "#1C2430", "#30363D"
FG, SOFT, FAINT = "#E6EDF3", "#A3AEBB", "#7D8793"
GREEN, AMBER, RED, BLUE, PURPLE, SKY = "#7EE787", "#F2CC60", "#FF7B72", "#79C0FF", "#D2A8FF", "#A5D6FF"
# chart series (dataviz reference palette, dark steps; validated on BG)
C_INDEX, C_SEQ = "#3987e5", "#d95926"
MONO = "'JetBrains Mono', 'DejaVu Sans Mono', Consolas, monospace"
SANS = "'IBM Plex Sans', 'Segoe UI', 'DejaVu Sans', Arial, sans-serif"
W, H = 1600, 900

_K = ["s"]  # current slide key, for unique marker ids


# ---------------------------------------------------------------- primitives
def esc(s):
    return html.escape(str(s), quote=False)


def _inline(s, base_fill):
    """**bold** -> FG semibold, `code` -> mono FG, ~~faint~~ -> FAINT."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`|~~.+?~~)", s):
        if not part:
            continue
        if part.startswith("**"):
            out.append(f'<tspan fill="{FG}" font-weight="600">{esc(part[2:-2])}</tspan>')
        elif part.startswith("`"):
            out.append(f'<tspan fill="{FG}" font-family="{MONO}" font-size="0.92em">{esc(part[1:-1])}</tspan>')
        elif part.startswith("~~"):
            out.append(f'<tspan fill="{FAINT}">{esc(part[2:-2])}</tspan>')
        else:
            out.append(esc(part))
    return "".join(out)


def t(x, y, s, size=26, fill=SOFT, font=SANS, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{_inline(s, fill)}</text>')


def tl(x, y, lines, size=26, lh=None, **kw):
    lh = lh or round(size * 1.4)
    return "".join(t(x, y + i * lh, s, size, **kw) for i, s in enumerate(lines))


def mono(x, y, s, size=24, fill=FG, **kw):
    return t(x, y, s, size, fill=fill, font=MONO, **kw)


def rect(x, y, w, h, fill=SURF, stroke=LINE, rx=10, sw=2, dash=None, extra=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} {extra}/>'


def line(x1, y1, x2, y2, stroke=LINE, sw=2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


_MCOL = {"faint": FAINT, "soft": SOFT, "green": GREEN, "amber": AMBER, "red": RED, "blue": BLUE, "fg": FG}


def arrow(x1, y1, x2, y2, c="faint", sw=2.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{_MCOL[c]}" stroke-width="{sw}"{d} '
            f'marker-end="url(#{_K[0]}-{c})"/>')


def path_arrow(d, c="faint", sw=2.5, dash=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{_MCOL[c]}" stroke-width="{sw}"{ds} marker-end="url(#{_K[0]}-{c})"/>'


def box(x, y, w, h, title, lines=(), tc=GREEN, stroke=LINE, fill=SURF, size=22, tsize=24, pad=22):
    out = [rect(x, y, w, h, fill=fill, stroke=stroke)]
    out.append(mono(x + pad, y + pad + tsize - 4, title, tsize, fill=tc, weight=600))
    out.append(tl(x + pad, y + pad + tsize + size + 10, list(lines), size))
    return "".join(out)


def slide(key, eyebrow, title, body, source):
    _K[0] = key
    body = body() if callable(body) else body
    markers = "".join(
        f'<marker id="{key}-{n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
        for n, c in _MCOL.items()
    )
    src_lines = []
    for s_ in (source if isinstance(source, list) else [source]):
        while len(s_) > 170:
            cut = s_.rfind(" ", 0, 170)
            src_lines.append(s_[:cut])
            s_ = s_[cut + 1:]
        src_lines.append(s_)
    src = "".join(t(72, 858 + i * 22, s_, 17, fill=FAINT) for i, s_ in enumerate(src_lines))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" '
        f'aria-label="{html.escape(title)}" style="display:block;max-width:1600px;margin:4px auto;'
        f'font-variant-ligatures:none;font-feature-settings:\'liga\' 0,\'calt\' 0">'
        f"<title>{esc(title)}</title>"
        "<style>@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600"
        "&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap');</style>"
        f"<defs>{markers}</defs>"
        f'<rect width="{W}" height="{H}" rx="18" fill="{BG}"/>'
        + mono(72, 70, eyebrow, 20, fill=GREEN)
        + mono(72, 124, title, 40, fill=FG, weight=600)
        + body
        + line(72, 828, W - 72, 828, stroke=LINE, sw=1.5)
        + src
        + "</svg>"
    )


# ---------------------------------------------------------------- diagrams
def _lane(y, label, c):
    """A timeline lane: label on the left, a faint line across."""
    return mono(72, y + 8, label, 22, fill=c, weight=600) + line(250, y, 1528, y, stroke=LINE, sw=2)


def _event(x, y, w, text, c=LINE, fill=SURF, tc=FG, size=19, h=56):
    return rect(x, y - h // 2, w, h, fill=fill, stroke=c, rx=8) + mono(x + 14, y + 7, text, size, fill=tc)


def s_summary():
    o = []
    stages = [("change data", "a transaction", "BEGIN · check · COMMIT", BLUE),
              ("define a number", "a view", "raw → staging → marts", GREEN),
              ("copy it", "as of when?", "show loaded_at", AMBER),
              ("keep it in files", "a lakehouse", "files + a COMMIT", AMBER),
              ("before a dashboard", "data tests", "0 bad rows", PURPLE)]
    box_w, gap = 260, 39
    for i, (where, what, how, c) in enumerate(stages):
        x = 72 + i * (box_w + gap)
        o.append(t(x + box_w / 2, 220, where, 21, fill=SOFT, anchor="middle"))
        o.append(rect(x, 245, box_w, 170, fill=SURF, stroke=c))
        o.append(mono(x + box_w / 2, 315, what, 24, fill=c, weight=600, anchor="middle"))
        o.append(t(x + box_w / 2, 365, how, 20, anchor="middle"))
        if i < len(stages) - 1:
            o.append(arrow(x + box_w + 3, 330, x + box_w + gap - 3, 330))
    o.append(tl(72, 540, ["A number is only as good as the way it got there.",
                          "Change data in transactions, define numbers once in views,",
                          "know as of when a copy is, give files a COMMIT, and test the data."], 30, fill=FG))
    return "".join(o)


# ---- Parts 3-7: the data platform
def s_oltp_olap():
    o = []
    rows = [("who", "clerks, the website, the app", "analysts, dashboards"),
            ("a typical query", "one order: by its key", "all orders: GROUP BY month"),
            ("rows per query", "a few", "all of them"),
            ("writes", "all day, small", "a load, then read-only"),
            ("shape", "normalized (Lecture 2)", "star schema, wide tables (Lecture 4)"),
            ("storage", "rows (PostgreSQL)", "columns (DuckDB, Parquet: Lecture 8)")]
    o.append(mono(420, 190, "OLTP: run the shop", 24, fill=BLUE, weight=600))
    o.append(mono(1000, 190, "OLAP: analyse the shop", 24, fill=GREEN, weight=600))
    for i, (k, a, b) in enumerate(rows):
        y = 250 + i * 72
        o.append(rect(72, y - 38, 1456, 60, fill=SURF if i % 2 == 0 else BG, stroke=BG, rx=6))
        o.append(t(96, y, k, 21, fill=FAINT))
        o.append(t(420, y, a, 22, fill=FG))
        o.append(t(1000, y, b, 22, fill=FG))
    o.append(t(72, 740, "One server doing both: the big reads slow the small writes. So the data is **copied**"
                        " to a system built for reading.", 22))
    return "".join(o)


def s_lake():
    o = []
    o.append(mono(72, 190, "Data lake: a folder of files", 24, fill=AMBER, weight=600))
    files = ["order_month=2024-11/data_0.parquet", "order_month=2024-12/data_0.parquet",
             "order_month=2024-12/ce88c4ae-….parquet"]
    for i, f in enumerate(files):
        c = RED if "ce88" in f else LINE
        o.append(rect(72, 220 + i * 76, 688, 58, fill=SURF, stroke=c))
        o.append(mono(96, 258 + i * 76, f, 20, fill=RED if "ce88" in f else SOFT))
    o.append(tl(72, 500, ["cheap, open, any engine reads it",
                          "no transactions: a load run twice counts twice",
                          "completed revenue **184,954.24** (truth: 157,078.41)"], 21))
    o.append(mono(840, 190, "Lakehouse: files + a catalog", 24, fill=GREEN, weight=600))
    o.append(rect(840, 220, 688, 120, fill=SURF2, stroke=GREEN))
    o.append(mono(864, 262, "catalog: which files = the table now", 20, fill=FG))
    o.append(mono(864, 302, "snapshots 0 · 1 · 2 · 3 …", 20, fill=GREEN))
    for i in range(3):
        o.append(rect(864 + i * 220, 380, 200, 58, fill=SURF, stroke=LINE))
        o.append(mono(884 + i * 220, 416, "….parquet", 19, fill=SOFT))
        o.append(arrow(964 + i * 220, 340, 964 + i * 220, 376, "green"))
    o.append(tl(840, 500, ["the same Parquet files, the same cheap storage",
                           "BEGIN / COMMIT / ROLLBACK, and time travel",
                           "completed revenue **157,078.41**"], 21))
    o.append(t(72, 720, "Formats: Apache Iceberg, DuckLake (and others). The lake had to re-invent `COMMIT`.", 23, fill=FG))
    return "".join(o)


def s_platform():
    o = []
    stages = [(72, "Sources", ["PostgreSQL (L2–7)", "MongoDB (L9)", "files, APIs"], BLUE),
              (372, "Ingest", ["Fivetran, Airbyte", "or a script (L8)"], SOFT),
              (672, "Store", ["warehouse: Snowflake,", "BigQuery, Redshift", "lake / lakehouse:", "Parquet (L8), Iceberg"], AMBER),
              (972, "Transform", ["SQL views, dbt", "raw → staging → marts", "(medallion: bronze →", "silver → gold)", "tests (Part 5)"], GREEN),
              (1272, "Use", ["BI: Power BI,", "Tableau, Looker", "notebooks, ML"], PURPLE)]
    for x, head, lines, c in stages:
        o.append(rect(x, 230, 256, 280, fill=SURF, stroke=c))
        o.append(mono(x + 22, 272, head, 24, fill=c, weight=600))
        o.append(tl(x + 22, 322, lines, 19))
    for x in (328, 628, 928, 1228):
        o.append(arrow(x + 2, 370, x + 42, 370, "faint"))
    o.append(rect(672, 560, 556, 80, fill=SURF2, stroke=LINE))
    o.append(t(694, 610, "SQL everywhere: L3–6 (queries), L4 (star), L7 (speed)", 20, fill=FG))
    o.append(t(72, 720, "The modern data stack: cloud storage and compute, paid for by what you use;"
                        " each box a separate tool.", 22))
    return "".join(o)


def s_etl_elt():
    o = []
    for y, head, steps, c in [
            (200, "ETL: transform before the warehouse", ["Extract", "Transform (a tool, a script)", "Load"], SOFT),
            (360, "ELT: load as is, transform inside, in SQL", ["Extract", "Load (raw copy)", "Transform (SQL views)"],
             GREEN)]:
        o.append(mono(72, y, head, 22, fill=c, weight=600))
        for i, st in enumerate(steps):
            x = 72 + i * 500
            o.append(rect(x, y + 25, 440, 70, fill=SURF, stroke=c if i == 2 or c == SOFT else LINE))
            o.append(t(x + 22, y + 70, st, 21, fill=FG))
            if i < 2:
                o.append(arrow(x + 444, y + 60, x + 496, y + 60))
    o.append(mono(72, 530, "Our warehouse: files/warehouse.duckdb", 22, fill=AMBER, weight=600))
    layers = [("raw.orders, raw.products …", "copies + loaded_at (600 orders …)"),
              ("staging.stg_orders …", "one cleaned view per table"),
              ("marts.fct_sales, …", "completed only, joined: Laptops 53,412.00 …")]
    for i, (name, note) in enumerate(layers):
        x = 72 + i * 500
        o.append(rect(x, 555, 440, 120, fill=SURF2, stroke=AMBER if i == 0 else GREEN))
        o.append(mono(x + 22, 597, name, 20, fill=FG, weight=600))
        o.append(t(x + 22, 640, note, 19))
        if i < 2:
            o.append(arrow(x + 444, 615, x + 496, 615))
    o.append(t(72, 750, "Total in the warehouse: **157,078.41**, the same as the source, **as of loaded_at**.", 22))
    return "".join(o)


def s_time_travel():
    o = []
    snaps = [(0, "schema", "", SOFT), (1, "load", "600 · 157,078.41", GREEN),
             (2, "December reload", "600 · 157,078.41", GREEN), (3, "oops: DELETE completed", "71 orders", RED),
             (4, "restore", "600 · 157,078.41", GREEN)]
    o.append(line(140, 300, 1420, 300, stroke=LINE, sw=3))
    for i, (n, what, num, c) in enumerate(snaps):
        x = 140 + i * 320
        o.append(f'<circle cx="{x}" cy="300" r="26" fill="{SURF2}" stroke="{c}" stroke-width="3"/>')
        o.append(mono(x, 309, str(n), 24, fill=c, weight=600, anchor="middle"))
        o.append(t(x, 375, what, 19, fill=FG, anchor="middle"))
        o.append(mono(x, 410, num, 18, fill=c, anchor="middle"))
    o.append(rect(800, 440, 260, 56, fill=BG, stroke=RED, rx=8, dash="8 6"))
    o.append(t(818, 476, "failed reload: ROLLBACK", 18, fill=RED))
    o.append(t(818, 520, "(no version)", 17, fill=FAINT))
    o.append(path_arrow("M 1400 250 C 1250 150, 900 150, 788 262", "green"))
    o.append(mono(1130, 150, "copy back AT (VERSION => 2): the version before the mistake", 20, fill=GREEN, anchor="middle"))
    o.append(rect(72, 560, 1456, 140, fill=SURF, stroke=LINE))
    o.append(mono(96, 605, "SELECT * FROM lakehouse.orders AT (TIMESTAMP => getvariable('before_mistake'));", 19, fill=FG))
    o.append(mono(96, 650, "INSERT INTO lakehouse.orders", 21, fill=FG))
    o.append(mono(96, 680, "SELECT * FROM lakehouse.orders AT (VERSION => 2) WHERE status = 'completed';", 19, fill=SOFT))
    o.append(t(72, 770, "Every COMMIT is a version (`snapshots()`); a rolled-back change leaves none."
                        " The files of old versions stay, so you can go back.", 21))
    return "".join(o)


COLUMN_BYTES = [("ordertime", 4520), ("ordertotal", 3290), ("orderid", 2753), ("customerid", 1918),
                ("orderdate", 1739), ("employeeid", 1244), ("deliverydate", 1138), ("status", 1110),
                ("paymentmethod", 1034), ("rating", 1004), ("channel", 903)]


def s_bytes_read():
    o = []
    x0, scale, bh = 300, 900 / 4520, 40
    o.append(t(x0, 180, "bytes per column in the lake (Parquet footer, all months)", 20, fill=FAINT))
    for i, (col, b) in enumerate(COLUMN_BYTES):
        y = 200 + i * 52
        used = col in ("status", "ordertotal")
        o.append(mono(x0 - 16, y + 28, col, 19, fill=FG if used else SOFT, anchor="end"))
        w = round(b * scale)
        o.append(f'<path d="M{x0},{y} h{w - 4} a4,4 0 0 1 4,4 v{bh - 8} a4,4 0 0 1 -4,4 h-{w - 4} z" '
                 f'fill="{C_INDEX if used else LINE}"/>')
        o.append(mono(x0 + w + 12, y + 28, f"{b:,}", 18, fill=FG if used else SOFT))
    o.append(line(x0, 195, x0, 770, stroke=FAINT, sw=1.5))
    o.append(rect(1300, 220, 228, 300, fill=SURF, stroke=LINE))
    o.append(t(1320, 262, "SELECT *", 20, fill=SOFT))
    o.append(mono(1320, 300, "20,653 B", 26, fill=FG, weight=600))
    o.append(t(1320, 360, "the report", 20, fill=SOFT))
    o.append(t(1320, 385, "(status, orderTotal)", 16, fill=FAINT))
    o.append(mono(1320, 425, "4,400 B", 26, fill=C_INDEX, weight=600))
    o.append(mono(1320, 490, "= 21.3%", 26, fill=FG, weight=600))
    o.append(t(1300, 580, "Billed by bytes read:", 20, fill=FG))
    o.append(t(1300, 610, "name the columns.", 20, fill=FG))
    o.append(t(1300, 650, "`LIMIT 10` doesn't", 19))
    o.append(t(1300, 678, "reduce the bytes.", 19))
    return "".join(o)


def s_cloud():
    o = []
    o.append(rect(72, 470, 1456, 150, fill=SURF, stroke=AMBER))
    o.append(mono(96, 515, "Storage: cheap files, always there", 22, fill=AMBER, weight=600))
    for i in range(6):
        o.append(rect(96 + i * 238, 540, 214, 56, fill=SURF2, stroke=LINE, rx=6))
        o.append(mono(112 + i * 238, 575, "….parquet", 18, fill=SOFT))
    comp = [("small warehouse", "the morning dashboard"), ("large warehouse", "the year-end analysis"),
            ("(off)", "nobody is querying")]
    for i, (name, who) in enumerate(comp):
        x = 72 + i * 500
        c = FAINT if name == "(off)" else BLUE
        o.append(rect(x, 200, 456, 130, fill=SURF, stroke=c, dash="8 6" if c == FAINT else None))
        o.append(mono(x + 22, 248, f"compute: {name}", 21, fill=c, weight=600))
        o.append(t(x + 22, 292, who, 20))
        o.append(arrow(x + 228, 334, x + 228, 464, "faint" if c == FAINT else "blue"))
    o.append(t(72, 175, "Compute: rented when queries run, paid for the work it does", 21, fill=BLUE))
    o.append(tl(72, 690, ["“Snowflake separates storage and compute.” BigQuery on demand: billed by **bytes read**.",
                          "Same data, many engines, each sized to its job; you pay for what you use."], 22))
    return "".join(o)


def s_data_tests():
    o = []
    o.append(t(72, 190, "A test is a query that returns the **bad rows** (or a difference). Nothing bad = pass.", 24, fill=FG))
    heads = ["unique orderID", "not null customerID", "accepted status", "revenue vs source"]
    rows = [("lake", ["86", "0", "0", "27,875.83"]), ("lakehouse", ["0", "0", "0", "0.00"])]
    for j, h in enumerate(heads):
        o.append(mono(400 + j * 290, 270, h, 18, fill=SOFT))
    for i, (place, vals) in enumerate(rows):
        y = 300 + i * 110
        o.append(mono(72, y + 55, place, 24, fill=FG, weight=600))
        for j, v in enumerate(vals):
            ok = v in ("0", "0.00")
            c = GREEN if ok else RED
            o.append(rect(400 + j * 290, y, 260, 84, fill=SURF, stroke=c))
            o.append(mono(420 + j * 290, y + 52, v, 24, fill=FG, weight=600))
            o.append(t(640 + j * 290, y + 52, "✓ pass" if ok else "✗ fail", 19, fill=c, anchor="end"))
    o.append(tl(72, 600, ["The lake's double load: every December order twice; revenue off by exactly December.",
                          "In dbt: `unique`, `not_null`, `accepted_values` + a custom test,"
                          " run **before** the dashboard is refreshed."], 22))
    return "".join(o)


def _grid(x, y, cols, nrows, cw, rh, hi_rows=(), hi_cols=(), hc=BLUE):
    """A small table drawing: header + nrows rows; highlighted rows/columns filled."""
    o = []
    for j, c in enumerate(cols):
        o.append(mono(x + j * cw + 8, y + 22, c, 15, fill=FG if j in hi_cols else SOFT))
    for i in range(nrows):
        for j in range(len(cols)):
            on = i in hi_rows or j in hi_cols
            o.append(rect(x + j * cw, y + 34 + i * rh, cw - 4, rh - 4,
                          fill=hc if on else SURF, stroke=BG, rx=3, sw=0,
                          extra=f'fill-opacity="{0.55 if on else 1}"'))
    return "".join(o)


def s_access_patterns():
    o = []
    cols = ["orderID", "date", "channel", "status", "total", "cust"]
    o.append(mono(72, 180, "OLTP: the shop", 24, fill=BLUE, weight=600))
    o.append(_grid(72, 200, cols, 9, 108, 34, hi_rows=(2, 6), hc=BLUE))
    o.append(mono(760, 284, "← INSERT order 1601", 19, fill=BLUE, anchor="end"))
    o.append(mono(760, 420, "← SELECT order 1515", 19, fill=BLUE, anchor="end"))
    o.append(t(72, 580, "a few **whole rows** at a time, all day", 21))
    o.append(mono(840, 180, "OLAP: the analyst", 24, fill=GREEN, weight=600))
    o.append(_grid(840, 200, cols, 9, 108, 34, hi_cols=(1, 3, 4), hc=GREEN))
    o.append(t(840, 580, "**all rows**, a few columns: revenue by month", 21))
    o.append(mono(840, 618, "date, status, total", 19, fill=GREEN))
    o.append(tl(72, 690, ["Row storage (PostgreSQL) suits the left; column storage (DuckDB, Parquet, warehouses: Lecture 8)"
                          " suits the right.",
                          "That is why the analyst's copy lives in a different system."], 22))
    return "".join(o)


def _mini_table(x, y, w, head, cols, rows, c, widths):
    o = [rect(x, y, w, 70 + 38 * len(rows), fill=SURF, stroke=c)]
    o.append(mono(x + 16, y + 32, head, 18, fill=c, weight=600))
    cx = x + 16
    for col, cwid in zip(cols, widths):
        o.append(mono(cx, y + 62, col, 14, fill=FAINT))
        cx += cwid
    for i, r in enumerate(rows):
        cx = x + 16
        for v, cwid in zip(r, widths):
            o.append(mono(cx, y + 96 + i * 38, v, 16, fill=FG))
            cx += cwid
    return "".join(o)


def s_warehouse_shapes():
    o = []
    o.append(_mini_table(72, 170, 470, "raw.orders  (600 rows, as loaded)", ["orderID", "status", "orderTotal"],
                         [("1001", "completed", "211.65"), ("1002", "completed", "249.00"),
                          ("1003", "completed", "747.00"), ("…", "", "")], BLUE, (120, 150, 140)))
    o.append(_mini_table(600, 170, 470, "staging.stg_orders", ["order_id", "status", "order_total"],
                         [("1001", "completed", "211.65"), ("1002", "completed", "249.00"),
                          ("1003", "completed", "747.00"), ("…", "", "")], SOFT, (120, 150, 140)))
    o.append(arrow(546, 290, 596, 290))
    o.append(t(72, 420, "+ order_items, products, customers", 18, fill=FAINT))
    o.append(t(600, 420, "+ stg_order_items, stg_products, stg_customers", 18, fill=FAINT))
    o.append(mono(1130, 196, "marts.revenue_by_category", 18, fill=AMBER, weight=600))
    top = [("Laptops", 53412.00), ("Phones", 25991.90), ("Audio", 19038.90), ("Tablets", 11753.30),
           ("Monitors", 11718.20)]
    for i, (cat, rev) in enumerate(top):
        y = 220 + i * 46
        o.append(mono(1230, y + 26, cat, 16, fill=SOFT, anchor="end"))
        w = round(rev / 53412.00 * 200)
        o.append(f'<path d="M1242,{y + 6} h{w - 4} a4,4 0 0 1 4,4 v24 a4,4 0 0 1 -4,4 h-{w - 4} z" fill="{C_INDEX}"/>')
        o.append(mono(1250 + w, y + 28, f"{rev:,.2f}", 15, fill=FG))
    o.append(t(1130, 500, "built on marts.fct_sales: completed only,", 18, fill=FAINT))
    o.append(t(1130, 526, "joined (top 5 of 12 categories)", 18, fill=FAINT))
    o.append(arrow(1074, 290, 1120, 290))
    o.append(tl(72, 560, ["**raw**: a copy of the source tables, unchanged, plus `loaded_at`.",
                          "**staging**: one cleaned view per table: new names, the same rows. No joins, no rules.",
                          "**marts**: joins and business rules (completed only), ready for dashboards: **157,078.41**."], 22))
    return "".join(o)


def s_as_of_when():
    o = [_lane(260, "shop DB", BLUE), _lane(400, "warehouse", AMBER)]
    o.append(_event(270, 260, 300, "157,078.41"))
    o.append(_event(560, 260, 300, "1542 returned: 155,208.41", c=BLUE, tc=BLUE, size=17))
    o.append(_event(890, 260, 300, "155,208.41"))
    o.append(_event(1220, 260, 300, "155,208.41"))
    o.append(_event(270, 400, 260, "load: 157,078.41", c=AMBER, tc=AMBER, size=17))
    o.append(rect(560, 372, 300, 56, fill=SURF2, stroke=RED, rx=8, dash="8 6"))
    o.append(mono(574, 407, "still 157,078.41", 17, fill=RED))
    o.append(rect(890, 372, 300, 56, fill=SURF2, stroke=RED, rx=8))
    o.append(mono(904, 407, "incremental: 0 rows", 17, fill=RED))
    o.append(_event(1220, 400, 300, "full reload: 155,208.41", c=GREEN, tc=GREEN, size=17))
    o.append(arrow(400, 290, 400, 368, "amber"))
    o.append(arrow(1040, 290, 1040, 368, "red"))
    o.append(arrow(1370, 290, 1370, 368, "green"))
    o.append(mono(250, 480, "time →", 18, fill=FAINT))
    o.append(tl(72, 580, ["The warehouse is a copy **as of loaded_at**. Between loads, the shop and the warehouse disagree,",
                          "with no error: the materialized view's question (Lecture 10, 2.6). A load by **new ids** misses a **change**:",
                          "load what changed since (`updated_at`, CDC), or reload in full. On a dashboard: show the load time."], 22))
    return "".join(o)


def _chip(x, y, w, name, c, view=False):
    return (rect(x, y, w, 40, fill=SURF, stroke=c, rx=6, sw=2, dash="5 4" if view else None)
            + mono(x + 12, y + 26, name, 15, fill=FG))


def s_what_wraps_what():
    o = []
    o.append(rect(72, 158, 836, 632, fill="none", stroke=FAINT, rx=14, dash="8 6"))
    o.append(mono(96, 190, "DuckDB: ATTACH adds a database", 18, fill=SOFT))
    o.append(rect(96, 208, 230, 64, fill=SURF, stroke=LINE))
    o.append(mono(114, 236, "memory", 18, fill=FG, weight=600))
    o.append(t(114, 260, "the default, empty", 15))
    o.append(rect(342, 208, 542, 64, fill=SURF, stroke=BLUE))
    o.append(mono(360, 236, "shop", 18, fill=BLUE, weight=600))
    o.append(t(420, 236, "PostgreSQL, READ_ONLY", 15))
    o.append(mono(360, 260, "schema public → orders, order_items, …", 15, fill=SOFT))
    o.append(rect(96, 290, 788, 482, fill=SURF2, stroke=AMBER))
    o.append(mono(118, 324, "warehouse", 22, fill=AMBER, weight=600))
    o.append(t(262, 324, "database = the file files/warehouse.duckdb", 17))
    schemas = [("raw", "2.1", AMBER, False, ["orders", "order_items", "products", "customers"]),
               ("staging", "2.2", SOFT, True, ["stg_orders", "stg_order_items", "stg_products", "stg_customers"]),
               ("marts", "2.2", GREEN, True, ["fct_sales", "revenue_by_category"])]
    for i, (name, part, c, view, objs) in enumerate(schemas):
        y = 344 + i * 140
        o.append(rect(118, y, 744, 124, fill=SURF, stroke=c))
        o.append(mono(138, y + 32, "schema " + name, 18, fill=c, weight=600))
        o.append(t(842, y + 32, ("views" if view else "tables") + " · " + part, 15, anchor="end"))
        x = 138
        for obj in objs:
            w = 14 + 9.3 * len(obj) + 14
            o.append(_chip(x, y + 56, w, obj, c, view))
            x += w + 12
    # right side: the name
    o.append(mono(960, 196, "One name, three levels", 20, fill=FG, weight=600))
    parts = [("warehouse", AMBER, "database"), (".", FAINT, ""), ("raw", SOFT, "schema"), (".", FAINT, ""),
             ("orders", GREEN, "table")]
    x = 960
    for txt, c, lab in parts:
        o.append(mono(x, 256, txt, 34, fill=c, weight=600))
        if lab:
            o.append(line(x, 272, x + 20.4 * len(txt), 272, stroke=c, sw=2))
            o.append(t(x, 300, lab, 17, fill=c))
        x += 20.4 * len(txt)
    o.append(t(960, 344, "`shop.orders` = `shop.public.orders`: a missing schema", 17))
    o.append(t(960, 368, "means the default one (`main`, in PostgreSQL `public`)", 17))
    o.append(mono(960, 430, "The same idea elsewhere", 20, fill=FG, weight=600))
    rows = [("DuckDB", "database → schema → table"), ("PostgreSQL", "cluster → database → schema → table"),
            ("Snowflake", "database → schema → table"), ("BigQuery", "project → dataset → table")]
    for i, (k, v) in enumerate(rows):
        y = 474 + i * 44
        o.append(t(960, y, k, 18, fill=FAINT))
        o.append(mono(1100, y, v, 16, fill=FG))
    o.append(rect(960, 660, 568, 110, fill=SURF, stroke=AMBER))
    o.append(tl(980, 694, ["“Data warehouse” is a **role**: here it is an ordinary",
                           "database we named `warehouse`. (In Snowflake a",
                           "“virtual warehouse” is compute, not a container: Part 4.)"], 17))
    o.append(t(118, 814, "solid = table (holds rows) · dashed = view (holds a query, Lecture 10's Part 2)", 15, fill=FAINT))
    return "".join(o)


def _icon_tables(x, y, c):
    o = []
    for i, name in enumerate(["orders", "products", "customers"]):
        tx = x + i * 128
        for r in range(4):
            for j in range(2):
                o.append(rect(tx + j * 54, y + r * 26, 50, 22, fill=c if r == 0 else SURF2, stroke=LINE,
                              rx=3, sw=1, extra=f'fill-opacity="{0.6 if r == 0 else 1}"'))
        o.append(mono(tx, y + 128, name, 14, fill=SOFT))
    return "".join(o)


def _icon_files(x, y, n=6, label=".parquet"):
    o = []
    for i in range(n):
        fx, fy = x + (i % 3) * 128, y + (i // 3) * 56
        o.append(rect(fx, fy, 112, 44, fill=SURF2, stroke=LINE, rx=5))
        o.append(mono(fx + 12, fy + 28, label if not isinstance(label, list) else label[i], 14, fill=SOFT))
    return "".join(o)


def s_three_architectures():
    o = []
    # time axis
    o.append(line(72, 172, 1528, 172, stroke=LINE, sw=2))
    cols = [(72, "1990s →", "Data warehouse", AMBER), (580, "2010s →", "Data lake", RED),
            (1088, "2020s →", "Lakehouse", GREEN)]
    for x, era, head, c in cols:
        o.append(f'<circle cx="{x + 6}" cy="172" r="6" fill="{c}"/>')
        o.append(mono(x + 20, 178, era, 17, fill=FAINT))
        o.append(mono(x, 228, head, 26, fill=c, weight=600))
        o.append(rect(x, 246, 440, 186, fill=SURF, stroke=c))
    # icons
    o.append(_icon_tables(102, 266, AMBER))
    o.append(t(102, 418, "tables inside one database system", 17))
    o.append(_icon_files(610, 270, 6, [".parquet", ".parquet", ".csv", ".json", ".png", ".parquet"]))
    o.append(t(610, 418, "files in cheap storage (a bucket)", 17))
    o.append(rect(1118, 262, 380, 40, fill=SURF2, stroke=GREEN, rx=6))
    o.append(mono(1134, 288, "catalog: which files = table", 16, fill=GREEN))
    o.append(_icon_files(1118, 318, 3))
    o.append(t(1118, 418, "the same files + a catalog", 17))
    for x in (516, 1024):
        o.append(arrow(x, 339, x + 60, 339, "faint", sw=3))
    # pros and cons
    pros = [["SQL, tables, transactions", "cleaned, fast for analysis"],
            ["cheap, holds any file type", "any tool reads it"],
            ["open files, any tool reads them", "tables, COMMIT / ROLLBACK, versions"]]
    cons = [["load everything in first, as tables", "no video, audio, text documents; costly"],
            ["no transactions: duplicates,", "half-written loads; a “data swamp”"],
            ["one more layer to run: the catalog"]]
    for (x, _, _, c), p_, c_ in zip(cols, pros, cons):
        for i, s_ in enumerate(p_):
            o.append(t(x, 478 + i * 32, "+  " + s_, 20, fill=FG))
        for i, s_ in enumerate(c_):
            o.append(t(x, 556 + i * 32, ("−  " if i == 0 else "    ") + s_, 20, fill=RED if c != GREEN else SOFT))
    ex = [("Snowflake · BigQuery · Redshift", "here: a DuckDB file (Part 2)"),
          ("a bucket of Parquet (S3, GCS)", "here: files/lake/ (3.1–3.2)"),
          ("Apache Iceberg · Delta Lake", "here: DuckLake (3.3–3.5)")]
    for (x, _, _, c), (a, b) in zip(cols, ex):
        o.append(line(x, 628, x + 440, 628, stroke=LINE, sw=1))
        o.append(t(x, 664, a, 19, fill=c))
        o.append(mono(x, 696, b, 17, fill=SOFT))
    o.append(t(72, 770, "Each one fixes the last one's problem: the lake is cheap and takes any data;"
                        " the lakehouse gives the lake a **COMMIT**.", 22, fill=FG))
    return "".join(o)


def s_warehouse_flow():
    o = []
    o.append(mono(72, 190, "sources", 20, fill=BLUE, weight=600))
    srcs = [("shop: PostgreSQL", True), ("CRM: customers", False), ("app: MongoDB (L9)", False), ("files, APIs", False)]
    for i, (name, on) in enumerate(srcs):
        y = 210 + i * 92
        o.append(rect(72, y, 270, 70, fill=SURF, stroke=BLUE if on else LINE))
        o.append(t(92, y + 44, name, 19, fill=FG if on else SOFT))
        o.append(arrow(346, y + 35, 404, 370, "faint", sw=2))
    o.append(rect(410, 290, 220, 160, fill=SURF2, stroke=SOFT))
    o.append(mono(430, 328, "pipeline", 20, fill=FG, weight=600))
    o.append(tl(430, 362, ["a scheduled job:", "every night / hour", "**E + L**, + loaded_at"], 17))
    o.append(arrow(634, 370, 684, 370, "faint", sw=3))
    o.append(rect(690, 200, 560, 385, fill=SURF, stroke=AMBER))
    o.append(mono(712, 236, "data warehouse", 22, fill=AMBER, weight=600))
    o.append(mono(712, 264, "here: files/warehouse.duckdb", 16, fill=FAINT))
    layers = [("raw", AMBER, ["as loaded", "+ loaded_at"]),
              ("staging", SOFT, ["cleaned,", "one per table"]),
              ("marts", GREEN, ["joined + rules", "dashboards", "read these"])]
    for i, (name, c, lines) in enumerate(layers):
        x = 712 + i * 180
        o.append(rect(x, 300, 156, 150, fill=SURF2, stroke=c))
        o.append(mono(x + 16, 336, name, 20, fill=c, weight=600))
        o.append(tl(x + 16, 372, lines, 16))
        if i < 2:
            o.append(arrow(x + 158, 375, x + 178, 375, "faint", sw=2))
    o.append(t(712, 520, "**T**: SQL views, inside the warehouse", 18))
    o.append(t(712, 556, "tables shaped for reading, column storage", 18))
    users = ["dashboards", "analysts' SQL", "notebooks, Excel"]
    for i, u in enumerate(users):
        y = 250 + i * 110
        o.append(arrow(1254, 400, 1306, y + 35, "faint", sw=2))
        o.append(rect(1312, y, 216, 70, fill=SURF, stroke=PURPLE))
        o.append(t(1332, y + 44, u, 19, fill=FG))
    o.append(tl(72, 690, ["Nobody types orders into the warehouse: a pipeline fills it, everyone reads it.",
                          "It is only as fresh as its **last load** (2.3)."], 22, fill=FG))
    return "".join(o)


def s_lake_intro():
    o = []
    o.append(mono(72, 190, "Data lake: files in a bucket", 24, fill=AMBER, weight=600))
    o.append(rect(72, 214, 660, 300, fill=SURF, stroke=AMBER))
    tree = [("s3://shop-data/", FG), ("  orders/order_month=2024-11/data_0.parquet", SOFT),
            ("  orders/order_month=2024-12/data_0.parquet", SOFT), ("  logs/2024-12-31.json", SOFT),
            ("  images/product_17.png", SOFT)]
    tree = [(s_.replace("  ", "\u00a0\u00a0"), c) for s_, c in tree]
    for i, (s_, c) in enumerate(tree):
        o.append(mono(96, 258 + i * 50, s_, 19, fill=c))
    for i, r in enumerate(["DuckDB", "Spark", "Python", "a warehouse"]):
        x = 72 + i * 168
        o.append(rect(x, 570, 150, 54, fill=SURF2, stroke=LINE))
        o.append(t(x + 18, 604, r, 18, fill=FG))
        o.append(arrow(x + 75, 566, x + 75, 520, "faint", sw=2))
    o.append(t(72, 670, "every tool reads the **files directly**: no server", 20))
    o.append(t(72, 704, "no table, no load, no `COMMIT`", 20, fill=RED))
    o.append(mono(840, 190, "Lakehouse: the same files + a catalog", 24, fill=GREEN, weight=600))
    o.append(rect(840, 214, 688, 130, fill=SURF2, stroke=GREEN))
    o.append(mono(864, 250, "catalog", 20, fill=GREEN, weight=600))
    o.append(mono(864, 286, "orders v1 = files a, b", 18, fill=SOFT))
    o.append(mono(864, 320, "orders v2 = files a, b, c   ← after COMMIT", 18, fill=FG))
    for i, f in enumerate(["a.parquet", "b.parquet", "c.parquet"]):
        x = 864 + i * 196
        o.append(rect(x, 400, 176, 54, fill=SURF, stroke=GREEN if f[0] == "c" else LINE))
        o.append(mono(x + 20, 434, f, 18, fill=SOFT))
        o.append(arrow(x + 88, 346, x + 88, 396, "green", sw=2))
    o.append(rect(840, 380, 600, 94, fill="none", stroke=LINE, dash="6 6"))
    o.append(mono(1440, 500, "the same cheap bucket", 15, fill=FAINT, anchor="end"))
    for i, r in enumerate(["DuckDB", "Spark", "Snowflake", "Databricks"]):
        x = 840 + i * 160
        o.append(rect(x, 570, 146, 54, fill=SURF2, stroke=LINE))
        o.append(t(x + 16, 604, r, 18, fill=FG))
        o.append(line(x + 73, 566, x + 73, 540, stroke=GREEN, sw=2))
    o.append(line(913, 540, 1496, 540, stroke=GREEN, sw=2))
    o.append(arrow(1496, 540, 1496, 350, "green", sw=2))
    o.append(t(840, 670, "readers ask the **catalog** which files are the table now", 20))
    o.append(t(840, 704, "`COMMIT` / `ROLLBACK`, versions (time travel)", 20, fill=GREEN))
    o.append(t(72, 770, "Table formats: Apache Iceberg, Delta Lake; here DuckLake. Demo: 3.1–3.2 the lake, 3.3–3.5 the lakehouse.",
               21, fill=FG))
    return "".join(o)


LAKE_FILES = [(1, 40), (2, 33), (3, 48), (4, 39), (5, 58), (6, 28), (7, 43), (8, 52), (9, 57), (10, 43), (11, 73),
              (12, 86)]


def s_lake_folders():
    o = [mono(72, 180, "files/lake/", 22, fill=FG, weight=600)]
    for i, (m, n) in enumerate(LAKE_FILES):
        y = 212 + i * 40
        dec = m == 12
        o.append(mono(110, y + 20, f"order_month=2024-{m:02d}/data_0.parquet", 17, fill=FG if dec else SOFT))
        o.append(mono(560, y + 20, f"{n} orders", 17, fill=FG if dec else FAINT))
    o.append(mono(110, 212 + 12 * 40 + 20, "order_month=2024-12/ce88c4ae-….parquet", 17, fill=RED))
    o.append(mono(560, 212 + 12 * 40 + 20, "86 orders (again)", 17, fill=RED))
    o.append(rect(96, 652, 700, 84, fill="none", stroke=AMBER, rx=8, sw=1.5, dash="6 6"))
    o.append(rect(840, 200, 688, 180, fill=SURF, stroke=LINE))
    o.append(mono(864, 240, "SELECT count(*)", 19, fill=FG))
    o.append(mono(864, 272, "FROM read_parquet('files/lake/*/*.parquet',", 17, fill=FG))
    o.append(mono(864, 300, "                  hive_partitioning = true)", 17, fill=FG))
    o.append(mono(864, 332, "WHERE order_month = '2024-12';", 19, fill=AMBER))
    o.append(rect(840, 400, 688, 120, fill=SURF2, stroke=AMBER))
    o.append(mono(864, 440, "EXPLAIN ANALYZE:", 17, fill=FAINT))
    o.append(mono(864, 478, "Scanning Files: 2/13", 24, fill=AMBER, weight=600))
    o.append(tl(840, 580, ["The folder name **is** the column: `order_month=2024-12`.",
                           "A filter on it skips the other 11 folders.",
                           "But a folder can't tell a second run from new data:",
                           "both December files are read."], 21))
    return "".join(o)


def s_lakehouse_files():
    o = []
    files = [("file A", "600 rows, the load"), ("file B", "86 rows, December again"), ("file C", "529 rows, the restore")]
    for j, (f, note) in enumerate(files):
        x = 430 + j * 300
        o.append(mono(x, 190, f, 21, fill=FG, weight=600))
        o.append(t(x, 218, note, 17, fill=FAINT))
    vers = [(1, "load", [("all 600", GREEN), None, None], "600"),
            (2, "December reload", [("minus December", AMBER), ("86", GREEN), None], "600"),
            (3, "oops: DELETE completed", [("minus Dec. + completed", RED), ("minus completed", RED), None], "71"),
            (4, "restore", [("minus Dec. + completed", RED), ("minus completed", RED), ("529", GREEN)], "600")]
    for i, (v, what, cells, total) in enumerate(vers):
        y = 250 + i * 92
        o.append(f'<circle cx="104" cy="{y + 36}" r="24" fill="{SURF2}" stroke="{FG}" stroke-width="2"/>')
        o.append(mono(104, y + 44, str(v), 22, fill=FG, weight=600, anchor="middle"))
        o.append(t(144, y + 44, what, 19, fill=SOFT))
        for j, cell in enumerate(cells):
            x = 430 + j * 300
            if cell:
                txt, c = cell
                o.append(rect(x, y, 270, 72, fill=SURF, stroke=c))
                o.append(mono(x + 16, y + 44, txt, 17, fill=c))
            else:
                o.append(rect(x, y, 270, 72, fill=BG, stroke=LINE, dash="4 6"))
        o.append(mono(1440, y + 44, f"= {total}", 22, fill=FG, weight=600))
    o.append(mono(1440, 218, "rows", 17, fill=FAINT))
    o.append(tl(72, 660, ["A Parquet file is **never changed**. A DELETE writes a small delete file: which rows are gone.",
                          "The catalog records which files make up each version. Old version = old list of files:",
                          "that is time travel, and a failed transaction simply adds nothing to the list."], 22))
    return "".join(o)


def s_dbt_project():
    o = []
    o.append(mono(72, 180, "a dbt project = SQL files", 22, fill=GREEN, weight=600))
    tree = [("models/", FG), ("  staging/", SOFT), ("    stg_orders.sql …", FG), ("  marts/", SOFT),
            ("    fct_sales.sql", FG), ("    revenue_by_category.sql", FG), ("  schema.yml      tests", AMBER)]
    o.append(rect(72, 200, 460, 330, fill=SURF, stroke=LINE))
    for i, (line_, c) in enumerate(tree):
        o.append(mono(96, 245 + i * 40, line_.replace(" ", " "), 19, fill=c))
    o.append(mono(580, 180, "revenue_by_category.sql", 20, fill=SOFT))
    o.append(rect(580, 200, 948, 160, fill=SURF2, stroke=LINE))
    code = ["select category, count(distinct order_id) as orders,", "       sum(line_total) as revenue",
            "from {{ ref('fct_sales') }}", "group by category"]
    for i, cl in enumerate(code):
        o.append(mono(604, 240 + i * 32, cl.replace(" ", " "), 19, fill=GREEN if "ref(" in cl else FG))
    o.append(t(580, 400, "`ref()` names the model it reads, so dbt knows the order: the dependency graph.", 20))
    nodes = [(580, "stg_orders …", SOFT), (900, "fct_sales", BLUE), (1220, "revenue_by_category", GREEN)]
    for x, n, c in nodes:
        o.append(rect(x, 450, 290, 64, fill=SURF, stroke=c))
        o.append(mono(x + 16, 490, n, 18, fill=c))
    o.append(arrow(872, 482, 896, 482))
    o.append(arrow(1192, 482, 1216, 482))
    o.append(rect(900, 530, 290, 44, fill=BG, stroke=AMBER, rx=6))
    o.append(mono(916, 558, "tests: unique, not_null", 16, fill=AMBER))
    o.append(tl(72, 660, ["`dbt build` runs models and tests **in dependency order**. A failing test on `fct_sales`",
                          "makes `revenue_by_category` **SKIP**: it is not rebuilt from bad data.",
                          "~~(A sketch of the idea; this course doesn't run dbt.)~~"], 21))
    return "".join(o)


SLIDES = {
    "summary": ("-- part 7 · the one idea", "What protects the number", s_summary,
                ["Lectures 10 and 11."]),
    "access_patterns": ("-- part 1 · two kinds of work", "One row, or one column of every row", s_access_patterns,
                        ["Course illustration. Row vs column storage: Lecture 8. Wikipedia: Online transaction processing;"
                         " Online analytical processing."]),
    "warehouse_shapes": ("-- part 2 · inside the warehouse", "raw → staging → marts, with real rows", s_warehouse_shapes,
                         ["steps/01-warehouse.sql and lecture-11-notebook.py, Part 2 (DuckDB 2.0.1)."]),
    "as_of_when": ("-- part 2 · as of when?", "A copy is as fresh as its last load", s_as_of_when,
                   ["lecture-11-notebook.py, Part 2 (PostgreSQL 18, DuckDB 2.0.1). Wikipedia: Change data capture."]),
    "three_architectures": ("-- part 1 · where the copy lives", "Warehouse → lake → lakehouse", s_three_architectures,
                            ["Armbrust et al., Lakehouse, CIDR 2021 (the three generations; warehouses could not store"
                             " video, audio, text documents). Wikipedia: Data warehouse; Data lake (\"data swamps\")."
                             " Decades are approximate; tool names are examples, not a recommendation."]),
    "what_wraps_what": ("-- part 2.1 · what wraps what", "database → schema → table", s_what_wraps_what,
                        ["DuckDB docs, ATTACH (\"fully qualified name ... the catalog, the schema, and the name\"; default schema main)."
                         " PostgreSQL docs, Schemas. Snowflake docs, Databases, Tables and Views. BigQuery docs, Datasets."
                         " Snowflake, Key concepts (virtual warehouse). Names: lecture-11-notebook.py (DuckDB 2.0.1)."]),
    "warehouse_flow": ("-- part 2 · the data warehouse", "Many sources → a pipeline → one warehouse → everyone reads",
                       s_warehouse_flow,
                       ["Wikipedia: Data warehouse (\"a system used for reporting and data analysis\"); Extract, load,"
                        " transform. Layers: dbt docs, How we structure our dbt projects. Course illustration."]),
    "lake_intro": ("-- part 3 · data lake, then lakehouse", "Files anyone can read, or files with a catalog", s_lake_intro,
                   ["Wikipedia, Data lake (\"natural, raw format\"). Armbrust et al., Lakehouse, CIDR 2021."
                    " iceberg.apache.org; docs.delta.io; ducklake.select. Bucket paths are illustrations."]),
    "lake_folders": ("-- part 3 · a lake is folders of files", "The folder name is the column", s_lake_folders,
                     ["steps/02-lake-lakehouse.sql (DuckDB 2.0.1, EXPLAIN ANALYZE). DuckDB docs, Hive Partitioning:"
                      " \"Filters on the partition keys are automatically pushed down into the files.\""]),
    "lakehouse_files": ("-- part 3 · inside the lakehouse", "A version is a list of files", s_lakehouse_files,
                        ["steps/02-lake-lakehouse.sql, the DuckLake catalog (ducklake_data_file). DuckLake spec:"
                         " ducklake_data_file (begin_snapshot, end_snapshot); ducklake_delete_file."]),
    "dbt_project": ("-- part 5 · dbt", "Views, kept in files, run in order", s_dbt_project,
                    ["dbt docs: ref (\"automatically build the dependency graph\"); dbt build (\"In DAG order\";"
                     " a test failure makes downstream resources SKIP). Illustration, not run in this course."]),
    "oltp_olap": ("-- part 1 · two kinds of work", "OLTP vs OLAP", s_oltp_olap,
                  ["Wikipedia: Online transaction processing; Online analytical processing. Rows/columns: Lecture 8."
                   " The table is a course summary."]),
    "lake": ("-- part 3 · lake and lakehouse", "A folder of files, or a table", s_lake,
             ["steps/02-lake-lakehouse.sql (DuckDB 2.0.1, DuckLake). Wikipedia, Data lake. Armbrust et al., Lakehouse,"
              " CIDR 2021. iceberg.apache.org; ducklake.select."]),
    "platform": ("-- part 5 · the modern data stack", "From one database to a data platform", s_platform,
                 ["Snowflake docs, Key concepts; dbt docs, What is dbt?; Databricks docs, Medallion architecture."
                  " Tool names are examples, not a recommendation."]),
    "etl_elt": ("-- part 2 · the data warehouse", "ETL or ELT, then raw → staging → marts", s_etl_elt,
                ["steps/01-warehouse.sql (DuckDB 2.0.1). Wikipedia: Data warehouse; Extract, transform, load;"
                 " Extract, load, transform."]),
    "time_travel": ("-- part 3 · time travel", "Every commit is a version", s_time_travel,
                    ["steps/02-lake-lakehouse.sql (DuckDB 2.0.1, DuckLake). DuckLake docs: Snapshots; Time Travel."]),
    "cloud": ("-- part 4 · the cloud", "Storage and compute, paid separately", s_cloud,
              ["Snowflake docs, Key concepts and architecture; Google Cloud, BigQuery pricing (on-demand)."
               " Warehouse sizes and uses are illustrations."]),
    "bytes_read": ("-- part 4 · you pay for what you read", "Name the columns: 21% of the bytes", s_bytes_read,
                   ["steps/03-cloud-cost.sql (DuckDB 2.0.1, parquet_metadata, compressed bytes)."
                    " Google Cloud, BigQuery: Estimate and control costs (LIMIT)."]),
    "data_tests": ("-- part 5 · data tests", "Test the data before the dashboard", s_data_tests,
                   ["steps/04-data-tests.sql (DuckDB 2.0.1). dbt docs: Data tests."]),
}

# The diagrams the notebook shows, in order of appearance.
NOTEBOOK = ["oltp_olap", "access_patterns", "three_architectures", "warehouse_flow", "etl_elt", "what_wraps_what",
            "warehouse_shapes", "as_of_when", "lake_intro", "lake_folders", "lake", "time_travel", "lakehouse_files",
            "cloud", "bytes_read", "platform", "dbt_project", "data_tests", "summary"]


def by_key(key):
    eyebrow, title, body, src = SLIDES[key]
    return slide(key, eyebrow, title, body, src)


# ---------------------------------------------------------------- PNG output
_PAGE = ("<!doctype html><meta charset='utf-8'><style>html,body{margin:0;padding:0;overflow:hidden;"
         "background:#0E1116}svg{display:block;width:1600px;height:900px;margin:0!important}</style>")


def _png_cairosvg(svg_text, path):
    import cairosvg

    cairosvg.svg2png(bytestring=svg_text.encode(), write_to=str(path), output_width=W, output_height=H)


def _png_chrome(svg_text, path):
    import shutil
    import subprocess
    import tempfile

    chrome = next((shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser", "chrome")
                   if shutil.which(c)), None)
    if chrome is None:
        raise RuntimeError("Drawing the diagrams needs cairosvg (pip install cairosvg) or Chrome/Chromium.")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "diagram.html"
        page.write_text(_PAGE + svg_text)
        # headless Chrome draws only the top 812 px of a 900 px window, so the window is
        # 88 px taller; the extra strip has the diagram's background colour.
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--window-size={W},{H + 88}", "--virtual-time-budget=4000",
                        f"--screenshot={path}", page.as_uri()],
                       check=True, capture_output=True, timeout=120)


def render_all(out_dir, keys=None):
    """Write diagrams/<key>.png for every diagram the notebook uses; return {key: path}."""
    import hashlib
    import json

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_file = out_dir / ".hashes.json"
    try:
        cache = json.loads(cache_file.read_text())
    except (OSError, ValueError):
        cache = {}
    try:
        import cairosvg  # noqa: F401
        draw = _png_cairosvg
    except ImportError:
        draw = _png_chrome
    paths = {}
    for key in keys or NOTEBOOK:
        svg_text = by_key(key)
        digest = hashlib.sha256(svg_text.encode()).hexdigest()
        path = out_dir / f"{key}.png"
        if cache.get(key) != digest or not path.exists():
            draw(svg_text, path)
            cache[key] = digest
        paths[key] = str(path)
    cache_file.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return paths


if __name__ == "__main__":
    here = Path(__file__).resolve().parent.parent
    for k, p in render_all(here / "diagrams").items():
        print(k, "->", p)
