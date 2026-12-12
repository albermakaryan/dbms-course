"""Diagrams for lecture-10-notebook.py (Lecture 10, Numbers you can trust: transactions and views).

Theory diagrams, drawn as SVG (1600 x 900, the dark look of Lectures 4, 7-9)
and saved as PNG files in lecture_10/diagrams/. The notebook calls
render_all() once and shows each PNG with mo.image(). Numbers on a diagram
are outputs of the lecture's step files; each diagram ends with its sources.
The drawing helpers are copied from lecture_9/notebook_tools/diagrams.py.

PNG renderer: cairosvg if it's installed, otherwise headless Chrome/Chromium.
A PNG is redrawn only when its diagram changed (hashes in diagrams/.hashes.json).

    python -m notebook_tools.diagrams      # (from lecture_10/) render them all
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
def s_acid():
    o = []
    props = [("A", "Atomicity", "all or nothing", ["ROLLBACK undoes", "everything since BEGIN"], "1.1–1.2", BLUE),
             ("C", "Consistency", "rules still hold", ["CHECK (stock >= 0)", "holds after every COMMIT"], "1.1", GREEN),
             ("I", "Isolation", "as if one at a time", ["each query its own moment:", "the fix is REPEATABLE READ"], "1.3", AMBER),
             ("D", "Durability", "committed = kept", ["a power cut after", "COMMIT loses nothing"], "(not demoed)", PURPLE)]
    box_w, gap = 334, 40
    for i, (letter, word, short, shop, seen, c) in enumerate(props):
        x = 72 + i * (box_w + gap)
        o.append(rect(x, 190, box_w, 430, fill=SURF, stroke=c))
        o.append(mono(x + 26, 280, letter, 72, fill=c, weight=700))
        o.append(mono(x + 26, 330, word, 26, fill=FG, weight=600))
        o.append(t(x + 26, 372, short, 22, fill=c))
        o.append(line(x + 26, 400, x + box_w - 26, 400, stroke=LINE, sw=1.5))
        o.append(t(x + 26, 438, "in the shop", 18, fill=FAINT))
        o.append(tl(x + 26, 474, shop, 21, fill=SOFT))
        o.append(t(x + 26, 590, f"seen in {seen}" if seen[0] != "(" else seen, 19, fill=FAINT))
    o.append(t(72, 700, "Consistency checks only the rules someone declared: UPDATE 37 (1.2) broke none, and was still wrong.", 23, fill=FG))
    o.append(t(72, 740, "As an analyst you rely on A and I most: no half-saved change in your report, one moment per report.", 23))
    return "".join(o)


def s_transaction():
    o = []
    steps = [("1", "INSERT INTO orders", "the header, 1,250.00"),
             ("2", "INSERT INTO order_items", "the line: 1 ThinkPad"),
             ("3", "UPDATE products  stock - 1", "stock is 0: CHECK fails")]
    for col, (x, head, c, marks, verdict, vcol) in enumerate([
            (72, "Without BEGIN: each statement on its own", "amber", ["saved", "saved", "ERROR"],
             "A sale of a laptop we don't have, in the revenue report", AMBER),
            (840, "BEGIN … ROLLBACK: one unit", "green", ["undone", "undone", "ERROR"],
             "Nothing happened. Fix the problem, try again.", GREEN)]):
        o.append(mono(x, 190, head, 23, fill=_MCOL[c], weight=600))
        for i, (n, stmt, note) in enumerate(steps):
            y = 220 + i * 120
            mk = marks[i]
            mcol = RED if mk == "ERROR" else (AMBER if mk == "saved" else FAINT)
            o.append(rect(x, y, 688, 96, fill=SURF, stroke=LINE))
            o.append(mono(x + 22, y + 42, f"{n}  {stmt}", 21, fill=FG))
            o.append(t(x + 22, y + 76, note, 19))
            o.append(t(x + 666, y + 58, f"**{mk}**", 22, fill=mcol, anchor="end"))
        o.append(rect(x, 590, 688, 90, fill=SURF2, stroke=vcol))
        o.append(t(x + 22, 645, verdict, 22, fill=FG))
    o.append(t(72, 760, "“The essential point of a transaction is that it bundles multiple steps into a single,"
                        " all-or-nothing operation.”", 22, fill=FG))
    return "".join(o)


def s_layers():
    o = []
    cols = [(72, "orders", "table", "600 rows: every status", "the raw data", BLUE),
            (452, "sales", "VIEW", "completed + city", "529 orders · 157,078.41", GREEN),
            (832, "monthly_revenue", "VIEW", "GROUP BY month", "12 rows", GREEN),
            (1212, "monthly_revenue_saved", "MATERIALIZED", "a stored copy", "until REFRESH", AMBER)]
    for x, name, kind, what, num, c in cols:
        o.append(rect(x, 230, 316, 210, fill=SURF, stroke=c))
        o.append(mono(x + 22, 270, kind, 18, fill=c, weight=600))
        o.append(mono(x + 22, 312, name, 22 if len(name) < 18 else 18, fill=FG, weight=600))
        o.append(t(x + 22, 362, what, 20))
        o.append(t(x + 22, 400, num, 20, fill=FG))
    for x in (390, 770, 1150):
        o.append(arrow(x, 335, x + 58, 335, "faint"))
    o.append(tl(72, 520, ["**View**: stores the **query**. Always current; runs the query each time.",
                          "**Materialized view**: stores the **result**. Fast; as old as its last REFRESH.",
                          "Same chain at company scale (Parts 4 and 7): raw → staging → marts."], 23))
    o.append(t(72, 720, "One definition of “revenue”, written once, used by everyone.", 24, fill=FG))
    return "".join(o)


def _lane(y, label, c):
    """A timeline lane: label on the left, a faint line across."""
    return mono(72, y + 8, label, 22, fill=c, weight=600) + line(250, y, 1528, y, stroke=LINE, sw=2)


def _event(x, y, w, text, c=LINE, fill=SURF, tc=FG, size=19, h=56):
    return rect(x, y - h // 2, w, h, fill=fill, stroke=c, rx=8) + mono(x + 14, y + 7, text, size, fill=tc)


def s_safety_net():
    o = []
    flow = [(72, "BEGIN", "nothing is final yet", BLUE),
            (392, "UPDATE …", "the change", FG),
            (712, "check", "row count? the rows?", AMBER)]
    for x, head, note, c in flow:
        o.append(rect(x, 210, 260, 120, fill=SURF, stroke=c))
        o.append(mono(x + 22, 258, head, 26, fill=c, weight=600))
        o.append(t(x + 22, 300, note, 20))
    for x in (332, 652):
        o.append(arrow(x + 4, 270, x + 56, 270))
    o.append(path_arrow("M 972 250 C 1030 250, 1030 205, 1080 205", "green"))
    o.append(path_arrow("M 972 290 C 1030 290, 1030 335, 1080 335", "red"))
    o.append(rect(1084, 170, 444, 70, fill=SURF2, stroke=GREEN))
    o.append(t(1106, 214, "**COMMIT**: as expected, keep it", 21, fill=GREEN))
    o.append(rect(1084, 300, 444, 70, fill=SURF2, stroke=RED))
    o.append(t(1106, 344, "**ROLLBACK**: surprise, undo it", 21, fill=RED))
    o.append(mono(72, 440, "Task: Audio prices +10%  (4 Audio products)", 22, fill=SOFT))
    for i, (stmt, res, verdict, c) in enumerate([
            ("UPDATE products SET price = price * 1.10;", "UPDATE 37", "37 ≠ 4: ROLLBACK", RED),
            ("… WHERE category = 'Audio';", "UPDATE 4", "4 = 4: check prices, COMMIT", GREEN)]):
        y = 480 + i * 100
        o.append(rect(72, y, 1456, 80, fill=SURF, stroke=c))
        o.append(mono(96, y + 50, stmt, 21, fill=FG))
        o.append(mono(860, y + 50, res, 21, fill=AMBER, weight=600))
        o.append(t(1080, y + 50, verdict, 21, fill=c))
    o.append(t(72, 740, "Before any UPDATE or DELETE on real data: **BEGIN**, read the row count, look, then decide.",
               23, fill=FG))
    return "".join(o)


def s_report_moment():
    o = []
    for y0, head, c, q2, total, chans, verdict in [
            (190, "Read Committed (default): each query has its own moment", AMBER, "channels", "157,078.41",
             "100,222.48 + 57,955.93 = 158,178.41", "the parts don't add up to the total"),
            (480, "BEGIN ISOLATION LEVEL REPEATABLE READ: one moment for the whole report", GREEN, "channels",
             "158,178.41", "100,222.48 + 57,955.93 = 158,178.41", "total and parts agree")]:
        o.append(mono(72, y0, head, 22, fill=c, weight=600))
        o.append(_lane(y0 + 70, "analyst", BLUE))
        o.append(_lane(y0 + 150, "colleague", PURPLE))
        o.append(_event(270, y0 + 70, 300, f"total {total}"))
        o.append(_event(620, y0 + 150, 400, "COMMIT online sale 1,100.00", c=PURPLE))
        o.append(_event(1070, y0 + 70, 458, chans, size=17, tc=c))
        o.append(t(1528, y0 + 215, verdict, 21, fill=c, anchor="end"))
        if c == GREEN:
            o.append(rect(258, y0 + 30, 1282, 80, fill="none", stroke=GREEN, rx=12, sw=1.5, dash="6 6"))
    o.append(t(72, 790, "The fix: BEGIN ISOLATION LEVEL REPEATABLE READ; … COMMIT; (try it in two psql windows: steps/02-two-windows.sql).",
               20, fill=FAINT))
    return "".join(o)


def s_three_revenues():
    o = []
    qs = [("SELECT sum(orderTotal) FROM orders", "every status", "177,770.91", AMBER),
          ("… WHERE status = 'completed'", "the agreed rule", "157,078.41", GREEN),
          ("… JOIN employees …", "drops online orders", "100,222.48", AMBER)]
    for i, (q, why, num, c) in enumerate(qs):
        y = 200 + i * 110
        o.append(mono(72, y + 10, f"analyst {i + 1}", 20, fill=FAINT))
        o.append(rect(240, y - 30, 760, 80, fill=SURF, stroke=LINE))
        o.append(mono(262, y + 6, q, 20, fill=FG))
        o.append(t(262, y + 36, why, 18))
        o.append(arrow(1004, y + 10, 1100, y + 10))
        o.append(mono(1110, y + 20, num, 34, fill=c, weight=600))
    o.append(t(72, 560, "Three queries, no errors, three numbers in three slide decks.", 23, fill=FG))
    o.append(rect(72, 600, 1456, 110, fill=SURF2, stroke=GREEN))
    o.append(mono(96, 645, "CREATE VIEW sales AS … WHERE status = 'completed'", 22, fill=GREEN, weight=600))
    o.append(t(96, 688, "everyone: `SELECT sum(orderTotal) FROM sales`  →  **157,078.41**, 529 orders", 22))
    return "".join(o)


def s_view_access():
    o = []
    o.append(rect(72, 330, 300, 120, fill=SURF, stroke=PURPLE))
    o.append(mono(96, 378, "course_analyst", 22, fill=PURPLE, weight=600))
    o.append(t(96, 420, "GRANT SELECT on views", 19))
    o.append(rect(560, 200, 400, 120, fill=SURF, stroke=GREEN))
    o.append(mono(584, 248, "VIEW sales", 22, fill=GREEN, weight=600))
    o.append(t(584, 290, "VIEW monthly_revenue", 19))
    o.append(rect(1140, 330, 388, 120, fill=SURF, stroke=BLUE))
    o.append(mono(1164, 378, "TABLE orders", 22, fill=BLUE, weight=600))
    o.append(t(1164, 420, "customers, employees …", 19))
    o.append(arrow(372, 360, 556, 280, "green"))
    o.append(t(390, 300, "529 rows", 20, fill=GREEN))
    o.append(arrow(960, 280, 1136, 360, "green"))
    o.append(t(1060, 290, "owner's rights", 20, fill=GREEN))
    o.append(arrow(372, 420, 1136, 420, "red", dash="10 8"))
    o.append(mono(560, 470, "permission denied for table orders", 20, fill=RED))
    o.append(tl(72, 600, ["A view reads the tables with **its owner's** permissions, not the analyst's.",
                          "So companies hand out data as agreed views, read-only; the raw tables stay closed."], 23))
    return "".join(o)


def s_python_tx():
    o = []
    for x, head, lines, c in [
            (72, "psql, autocommit=True", ["each statement is saved at once,", "unless you type BEGIN"], SOFT),
            (840, "psycopg, SQLAlchemy: the default", ["the first command opens a transaction;", "nothing is saved without commit()"],
             AMBER)]:
        o.append(rect(x, 165, 688, 120, fill=SURF, stroke=c))
        o.append(mono(x + 22, 207, head, 22, fill=c, weight=600))
        o.append(tl(x + 22, 245, lines, 19))
    o.append(mono(72, 345, "Python, default connection (10 Flip 6 speakers arrive)", 21, fill=FG, weight=600))
    o.append(_lane(410, "python", AMBER))
    o.append(_lane(510, "analyst sees", BLUE))
    o.append(_event(270, 410, 250, "SELECT …", size=18))
    o.append(_event(560, 410, 300, "UPDATE stock + 10", size=18))
    o.append(_event(900, 410, 250, "close()", c=RED, tc=RED, size=18))
    o.append(_event(1190, 410, 338, "with … as conn: UPDATE", c=GREEN, tc=GREEN, size=18))
    o.append(t(270, 460, "already idle in transaction", 18, fill=AMBER))
    o.append(_event(560, 510, 300, "3 (not committed)", tc=BLUE, size=18))
    o.append(_event(900, 510, 250, "3: restock lost", c=RED, tc=RED, size=18))
    o.append(_event(1190, 510, 338, "13: committed at the end", c=GREEN, tc=GREEN, size=18))
    o.append(tl(72, 640, ["The script gets no error. While its transaction is open it holds the rows: other people's queries wait.",
                          "That is why queries hang. SQL clients have the same switch (DBeaver: manual commit).",
                          "**Habit:** changes inside `with psycopg.connect(...) as conn:` (or `commit()`); close what you don't need."],
                22))
    return "".join(o)


def s_summary():
    o = []
    stages = [("change data", "a transaction", "BEGIN · check · COMMIT", BLUE),
              ("define a number", "a view", "written once, read by all", GREEN),
              ("store a result", "as of when?", "REFRESH, then check", AMBER)]
    box_w, gap = 400, 128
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
                          "and ask of every stored result: as of when?",
                          "Next (Lecture 11): the copy for analysis, a warehouse, a lake, data tests."], 30, fill=FG))
    return "".join(o)


# ---- Parts 3-7: the data platform
COLUMN_BYTES = [("ordertime", 4520), ("ordertotal", 3290), ("orderid", 2753), ("customerid", 1918),
                ("orderdate", 1739), ("employeeid", 1244), ("deliverydate", 1138), ("status", 1110),
                ("paymentmethod", 1034), ("rating", 1004), ("channel", 903)]


LAKE_FILES = [(1, 40), (2, 33), (3, 48), (4, 39), (5, 58), (6, 28), (7, 43), (8, 52), (9, 57), (10, 43), (11, 73),
              (12, 86)]


SLIDES = {
    "transaction": ("-- part 1.1 · one sale, one transaction", "One sale, three writes", s_transaction,
                    ["steps/01-transactions.sql (PostgreSQL 14). PostgreSQL docs, 3.4 Transactions."]),
    "acid": ("-- part 1.5 · ACID", "Four promises of a transaction", s_acid,
             ["Wikipedia, ACID. PostgreSQL docs: 3.4 Transactions; 13.2 Transaction Isolation; 28.3 Write-Ahead Logging."]),
    "layers": ("-- part 2 · views", "A view stores the query, not the rows", s_layers,
               ["steps/03-views.sql. PostgreSQL docs: CREATE VIEW (\"The view is not physically materialized\");"
                " Materialized Views (\"persist the results in a table-like form\")."]),
    "safety_net": ("-- part 1.2 · the safety net", "BEGIN → change → check → decide", s_safety_net,
                   ["steps/01-transactions.sql (PostgreSQL 14 and 18). PostgreSQL docs, 3.4 Transactions; ROLLBACK."]),
    "report_moment": ("-- part 1.3 · a report of several queries", "A report that doesn't add up", s_report_moment,
                      ["steps/02-two-windows.sql, 1.3. PostgreSQL docs, 13.2.1 Read Committed;"
                       " 13.2.2 Repeatable Read."]),
    "python_tx": ("-- part 1.4 · python", "Python opens a transaction for you", s_python_tx,
                  ["lecture-10-notebook.py, 1.4 (PostgreSQL 18, psycopg 3). psycopg docs, Transactions management;"
                   " SQLAlchemy 2.0 tutorial, Working with Transactions; DBeaver docs, Auto and Manual Commit Modes."]),
    "three_revenues": ("-- part 2.1 · three analysts", "Three queries, three “revenues”", s_three_revenues,
                       ["steps/03-views.sql, 2.1–2.2. PostgreSQL docs, CREATE VIEW."]),
    "view_access": ("-- part 2.7 · access", "Analysts get views, not tables", s_view_access,
                    ["steps/03-views.sql, 2.7. PostgreSQL docs, CREATE VIEW (\"permissions of the view owner\");"
                     " SET ROLE; GRANT."]),
    "summary": ("-- part 3 · the one idea", "What protects the number", s_summary,
                ["Lecture 10, Parts 1–2."]),
}

# The diagrams the notebook shows, in order of appearance.
NOTEBOOK = ["transaction", "safety_net", "report_moment", "python_tx", "acid", "three_revenues", "layers",
            "view_access", "summary"]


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
