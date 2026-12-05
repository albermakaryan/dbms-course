"""Diagrams for lecture-09-notebook.py (Lecture 9, Introduction to MongoDB).

Theory diagrams, drawn as SVG (1600 x 900, the dark look of Lectures 4, 7
and 8) and saved as PNG files in lecture_9/diagrams/. The notebook calls
render_all() once and shows each PNG with mo.image(). Numbers on a diagram
are outputs of the lecture's step files; each diagram ends with its sources.
The drawing helpers are copied from lecture_8/notebook_tools/diagrams.py.

PNG renderer: cairosvg if it's installed, otherwise headless Chrome/Chromium.
A PNG is redrawn only when its diagram changed (hashes in diagrams/.hashes.json).

    python -m notebook_tools.diagrams      # (from lecture_9/) render them all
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
def s_document():
    o = []
    o.append(mono(72, 190, "MongoDB: one document", 24, fill=GREEN, weight=600))
    doc = ["{ orderID: 1516,", "  orderDate: ISODate('2024-12-02…'),", "  status: 'completed',",
           "  customer: { name: 'Mariam Hakobyan',", "              city: 'Yerevan' },",
           "  employee: 'Nare Ghazaryan',", "  items: [", "    { productID: 1, product: 'ThinkPad…',",
           "      quantity: 1, lineTotal: 1250 },", "    { productID: 18, product: 'K380',",
           "      quantity: 1, lineTotal: 39.99 }", "  ],", "  orderTotal: 1289.99 }"]
    o.append(rect(72, 210, 640, 520, fill=SURF, stroke=GREEN, rx=10))
    # leading spaces -> no-break spaces, so the indentation survives in SVG
    o.append("".join(mono(100, 252 + i * 37, "\u00a0" * (len(s_) - len(s_.lstrip(" "))) + s_.lstrip(" "), 21,
                          fill=FG if i in (0, 12) else SOFT) for i, s_ in enumerate(doc)))
    o.append(mono(800, 190, "PostgreSQL: four tables", 24, fill=BLUE, weight=600))
    tabs = [(800, 230, "orders", ["orderID 1516", "customerID 3", "employeeID 4", "orderTotal 1289.99"]),
            (1180, 230, "customers", ["customerID 3", "Mariam Hakobyan", "Yerevan"]),
            (1180, 470, "employees", ["employeeID 4", "Nare Ghazaryan"]),
            (800, 520, "order_items", ["1516 · ThinkPad · 1", "1516 · K380 · 1"])]
    for x, y, name, rows in tabs:
        o.append(box(x, y, 340, 70 + 36 * len(rows), name, rows, tc=BLUE, size=20))
    o.append(arrow(1145, 300, 1175, 300, "blue"))
    o.append(arrow(1145, 345, 1175, 500, "blue"))
    o.append(arrow(970, 515, 970, 420, "blue"))
    o.append(t(72, 785, "**One read, no JOIN** · fields can differ between documents · "
                        "**nothing checks the types** (unless you add validation)", 23))
    return "".join(o)



def s_pipeline():
    o = []
    o.append(mono(72, 190, "SQL", 24, fill=BLUE, weight=600))
    o.append(mono(860, 190, "MongoDB aggregation pipeline", 24, fill=GREEN, weight=600))
    rows = [("FROM orders", "orders.aggregate([", "the collection you start from"),
            ("WHERE status = 'completed'", '{"$match": {"status": "completed"}}', "keep some documents"),
            ("GROUP BY channel", '{"$group": {"_id": "$channel",', "one output document per group"),
            ("count(*), sum(orderTotal)", '  "orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}}', "accumulators"),
            ("ORDER BY channel", '{"$sort": {"_id": 1}}', "sort"),
            ("SELECT … AS …", '{"$project": {...}}', "choose / rename / compute fields"),
            ("LIMIT 5", '{"$limit": 5}', ""),
            ("JOIN order_items", '{"$unwind": "$items"} · {"$lookup": {...}}', "a list → one document per element; another collection")]
    for i, (sql, mql, note) in enumerate(rows):
        y = 214 + i * 70
        o.append(rect(72, y, 668, 60, fill=SURF, stroke=LINE, rx=8))
        o.append(mono(92, y + 38, sql, 21, fill=FG))
        o.append(t(800, y + 40, "→", 28, fill=FAINT, anchor="middle"))
        o.append(rect(860, y, 668, 60, fill=SURF, stroke=LINE, rx=8))
        o.append(mono(880, y + 28, mql, 17, fill=GREEN))
        if note:
            o.append(t(880, y + 52, note, 16, fill=SOFT))
    o.append(t(72, 800, "SQL clauses run in a fixed order; pipeline stages run **in the order you list them**, "
                        "each on the previous stage's output.", 21))
    return "".join(o)


def s_mixed():
    o = []
    o.append(rect(72, 180, 520, 300, fill=SURF, stroke=LINE, rx=10))
    o.append(mono(96, 220, "529 completed orders of 2024", 23, fill=FG, weight=600))
    o.append(mono(96, 280, "365 × orderTotal: 1289.99", 22, fill=GREEN))
    o.append(t(96, 314, "in the shops: a number (double)", 20))
    o.append(mono(96, 380, '164 × orderTotal: "599.00"', 22, fill=AMBER))
    o.append(t(96, 414, "the website: text (string)", 20))
    o.append(t(96, 455, "really worth **157,078.41**", 20))
    outs = [(180, "SQL  sum(orderTotal)", GREEN, "the column is DECIMAL(10,2): text can't get in", "**157,078.41**", "right"),
            (380, 'MongoDB  {"$sum": "$orderTotal"}', RED, "skips the 164 text values", "**100,222.48**", "no error"),
            (580, 'MongoDB  view: {"$toDouble": "$orderTotal"}, then $sum', GREEN, "convert, then sum", "**157,078.41**", "right")]
    for y, head, c, why, res, note in outs:
        o.append(path_arrow(f"M600,330 C680,330 680,{y + 60} 760,{y + 60}", "faint"))
        o.append(rect(770, y, 758, 150, fill=SURF, stroke=c, rx=10))
        o.append(mono(794, y + 40, head, 20, fill=c, weight=600))
        o.append(t(794, y + 84, why, 21))
        o.append(t(1500, y + 84, res, 26, fill=FG, anchor="end"))
        o.append(t(1500, y + 122, note, 19, fill=c, anchor="end"))
    o.append(t(72, 560, "**The count was right (529)**:", 22))
    o.append(t(72, 594, "only a sum compared with", 22))
    o.append(t(72, 628, "a total you know catches it.", 22))
    return "".join(o)


def s_embed():
    o = []
    o.append(mono(72, 190, "Embed: inside the document", 24, fill=GREEN, weight=600))
    lines = ["{ orderID: 1516,", "  customer: { name: 'Mariam Hakobyan',", "              city: 'Yerevan' },",
             "  items: [", "    { product: 'ThinkPad X1 Carbon', quantity: 1 },",
             "    { product: 'K380', quantity: 1 } ] }"]
    o.append(rect(72, 214, 700, 270, fill=SURF, stroke=GREEN, rx=10))
    o.append("".join(mono(96, 256 + i * 38, " " * (len(s_) - len(s_.lstrip(" "))) + s_.lstrip(" "), 19,
                          fill=SOFT) for i, s_ in enumerate(lines)))
    o.append(tl(72, 530, ["**when:** read together, belongs to one parent,", "a bounded list (an order's lines)",
                          "**gives:** one read, no JOIN; one atomic write",
                          "**costs:** copies (the customer's name in every order)"], 21))
    o.append(mono(860, 190, "Reference: an id, another collection", 24, fill=BLUE, weight=600))
    o.append(box(860, 214, 320, 150, "orders", ["`{ orderID: 1516,`", "`  items: [{ productID: 1 }] }`"], tc=BLUE, size=18))
    o.append(box(1208, 214, 320, 150, "products", ["`{ _id: 1,`", "`  productName: 'ThinkPad …' }`"], tc=BLUE, size=18))
    o.append(arrow(1183, 289, 1205, 289, "blue"))
    o.append(mono(860, 410, '{"$lookup": {"from": "products", ...}}', 18, fill=BLUE))
    o.append(tl(860, 530, ["**when:** used on its own, shared by many,", "changes often (a product's price)",
                           "**gives:** one copy of the data", "**costs:** `$lookup` (a JOIN) to read it back"], 21))
    o.append(t(72, 790, "“Data that's accessed together should be stored together.”", 22, fill=FG))
    return "".join(o)


SLIDES = {
    "document": ("-- part 1 · documents", "One order: a document, or four tables", s_document,
                 ["data/orders.json (order 1516) and data/*.csv. MongoDB manual: Documents (\"a data structure"
                  " composed of field and value pairs\"); SQL to MongoDB Mapping Chart."]),
    "pipeline": ("-- part 4 · aggregation", "SQL clauses → pipeline stages", s_pipeline,
                 ["MongoDB manual: Aggregation Pipeline (\"one or more stages that process documents\"); SQL to MongoDB"
                  " Mapping Chart (WHERE → $match, GROUP BY → $group, ORDER BY → $sort, LIMIT → $limit, JOIN → $lookup)."]),
    "mixed": ("-- trap 3 · numbers as text", "Numbers and text in one field", s_mixed,
              ["Notebook Part 4.1, on the free Atlas cluster (MongoDB 8.0) and DuckDB 2.0.1. MongoDB manual, $sum: \"ignores"
               " the non-numeric values and returns the sum of the numeric values\"."]),
    "embed": ("-- part 6 · data modeling", "Embed or reference?", s_embed,
              ["MongoDB manual, Data Modeling (\"data that's accessed together should be stored together\"), Embedded Data"
               " (\"update related data in a single atomic write operation\"), References."]),
}

# The diagrams the notebook shows, in order of appearance.
NOTEBOOK = ["document", "pipeline", "mixed", "embed"]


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
