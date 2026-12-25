"""Draw the README's before/after diagrams as light and dark SVGs.

    uv run python scripts/make_readme_diagrams.py

Writes docs/img/<name>-light.svg and docs/img/<name>-dark.svg. No dependencies.
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "img"

THEMES = {
    "light": {
        "ink": "#1C2733", "muted": "#5B6675", "hair": "#D5DAE1", "tile": "#F2F4F7", "tile_edge": "#B9C1CC",
        "line": "#C9D0D9", "ok": "#1F6F8B", "ok_tint": "#E3F0F4", "bad": "#C2412D", "bad_tint": "#FBEAE6",
        "gone": "#F7F8FA", "gone_edge": "#D9DEE4", "frame": "#8A95A3",
    },
    "dark": {
        "ink": "#E6EDF3", "muted": "#9AA6B2", "hair": "#30363D", "tile": "#1A2129", "tile_edge": "#46505C",
        "line": "#3E4853", "ok": "#62B5D1", "ok_tint": "#14303A", "bad": "#F0846F", "bad_tint": "#3D1F19",
        "gone": "#131920", "gone_edge": "#46505C", "frame": "#6E7A87",
    },
}

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Canvas:
    def __init__(self, w, h, title, desc, c):
        self.w, self.h, self.c, self.parts = w, h, c, []
        self.head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}">'
            f"<title id=\"t\">{esc(title)}</title><desc id=\"d\">{esc(desc)}</desc>"
            "<defs>"
            f'<pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect width="5" height="5" fill="{c["bad_tint"]}"/><line x1="0" y1="0" x2="0" y2="5" stroke="{c["bad"]}" stroke-width="1.2" opacity=".45"/></pattern>'
            + "".join(
                f'<marker id="arrow-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                f'<path d="M1 1 L9 5 L1 9" fill="none" stroke="{c[k]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>'
                for k in ("frame", "bad", "ok")
            )
            + "</defs>"
        )

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, weight=400, fill=None, anchor="start"):
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill or self.c["ink"]}" '
            f'text-anchor="{anchor}">{esc(s)}</text>'
        )

    def lines(self, x, y, rows, size=13, lead=18, **kw):
        for i, r in enumerate(rows):
            self.text(x, y + i * lead, r, size=size, **kw)

    def svg(self):
        return self.head + "".join(self.parts) + "</svg>\n"


def lock(cv, x, y, color):
    """A small padlock whose body's top-left corner is at (x, y)."""
    cv.add(
        f'<path d="M{x+2} {y} v-2.5 a3 3 0 0 1 6 0 v2.5" fill="none" stroke="{color}" stroke-width="1.4"/>'
        f'<rect x="{x}" y="{y}" width="10" height="7.5" rx="1.5" fill="{color}"/>'
    )


def person(cv, cx, top, color, scale=1.0, label=None):
    """A person pictogram: head and shoulders, centred on cx."""
    r, bw, bh = 7.5 * scale, 26 * scale, 15 * scale
    cv.add(f'<circle cx="{cx}" cy="{top + r}" r="{r}" fill="{color}"/>')
    by = top + 2 * r + 3 * scale
    cv.add(
        f'<path d="M{cx - bw/2} {by + bh} V{by + bh*0.62} a{bw/2} {bh*0.62} 0 0 1 {bw} 0 V{by + bh} Z" fill="{color}"/>'
    )
    if label:
        cv.text(cx, by + bh + 18, label, size=12.5, fill=cv.c["muted"], anchor="middle")


def model_chip(cv, cx, cy, color, label="AI model"):
    """A processor chip standing in for the AI model."""
    c, s = cv.c, 44
    x, y = cx - s / 2, cy - s / 2
    pins = "".join(
        f'<line x1="{x + 11 + i*11}" y1="{y-6}" x2="{x + 11 + i*11}" y2="{y}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        f'<line x1="{x + 11 + i*11}" y1="{y+s}" x2="{x + 11 + i*11}" y2="{y+s+6}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        f'<line x1="{x-6}" y1="{y + 11 + i*11}" x2="{x}" y2="{y + 11 + i*11}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        f'<line x1="{x+s}" y1="{y + 11 + i*11}" x2="{x+s+6}" y2="{y + 11 + i*11}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        for i in range(3)
    )
    cv.add(pins + f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="8" fill="{c["tile"]}" stroke="{color}" stroke-width="2"/>')
    cv.text(cx, cy + 5, "AI", size=14, weight=700, fill=color, anchor="middle")
    if label:
        cv.text(cx, cy + s / 2 + 26, label, size=12.5, fill=c["muted"], anchor="middle")


def search_glyph(cv, cx, cy, color, locked=False, label=None):
    """A magnifying glass in a ring; a padlock badge marks a search that filters by permission."""
    c = cv.c
    cv.add(f'<circle cx="{cx}" cy="{cy}" r="27" fill="{c["tile"]}" stroke="{color}" stroke-width="2"/>')
    cv.add(
        f'<circle cx="{cx-3}" cy="{cy-3}" r="8.5" fill="none" stroke="{color}" stroke-width="2.4"/>'
        f'<line x1="{cx+3.5}" y1="{cy+3.5}" x2="{cx+10}" y2="{cy+10}" stroke="{color}" stroke-width="2.8" stroke-linecap="round"/>'
    )
    if locked:
        cv.add(f'<circle cx="{cx+20}" cy="{cy-19}" r="10" fill="{c["ok"]}"/>')
        cv.add(
            f'<path d="M{cx+17.5} {cy-19} v-2 a2.5 2.5 0 0 1 5 0 v2" fill="none" stroke="{c["tile"]}" stroke-width="1.4"/>'
            f'<rect x="{cx+15.5}" y="{cy-19}" width="9" height="6.5" rx="1.2" fill="{c["tile"]}"/>'
        )
    if label:
        cv.lines(cx, cy + 46, label, size=12.5, lead=17, fill=c["muted"], anchor="middle")


def arrow(cv, x1, y1, x2, y2, key="frame", width=1.6):
    cv.add(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{cv.c[key]}" stroke-width="{width}" '
        f'marker-end="url(#arrow-{key})"/>'
    )


def doc(cv, x, y, w, h, state="plain", picked=False, label=None):
    """A document glyph. state: plain | ok | bad | gone."""
    c = cv.c
    fill, edge, line = c["tile"], c["tile_edge"], c["line"]
    dash = ""
    if state == "ok":
        fill, edge, line = c["ok_tint"], c["ok"], c["ok"]
    elif state == "bad":
        fill, edge, line = "url(#hatch)", c["bad"], c["bad"]
    elif state == "gone":
        fill, edge, line, dash = c["gone"], c["gone_edge"], c["gone_edge"], ' stroke-dasharray="3 3"'
    sw = 1.6 if picked or state in ("ok", "bad") else 1
    fold = min(w, h) * 0.22
    cv.add(
        f'<path d="M{x} {y+2} q0 -2 2 -2 H{x+w-fold} L{x+w} {y+fold} V{y+h-2} q0 2 -2 2 H{x+2} q-2 0 -2 -2 Z" '
        f'fill="{fill}" stroke="{edge}" stroke-width="{sw}"{dash}/>'
    )
    if state != "gone":
        pad = w * 0.2
        for i in range(3):
            ly = y + h * (0.38 + i * 0.17)
            lw = (w - 2 * pad) * (1 if i < 2 else 0.6)
            cv.add(f'<line x1="{x+pad}" y1="{ly}" x2="{x+pad+lw}" y2="{ly}" stroke="{line}" stroke-width="1.2" stroke-linecap="round" opacity=".7"/>')
    if state == "bad":
        lock(cv, x + w / 2 - 5, y + h * 0.12 + 3 if h > 50 else y + h / 2 - 3, c["bad"])
    if label:
        cv.text(x + w / 2, y + h + 15, label, size=11.5, fill=c["muted"], anchor="middle")


def connector(cv, x1, y1, x2, y2, color, width=1.3):
    mx = (x1 + x2) / 2
    cv.add(
        f'<path d="M{x1} {y1} C{mx} {y1} {mx} {y2} {x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>'
        f'<circle cx="{x1}" cy="{y1}" r="2.2" fill="{color}"/>'
    )


def ranked_list(cv, x, y, w, rows, row_h, gap, label="Handed to the AI model"):
    """The documents handed to the model, one row each. rows: (title, note, bad).
    Returns the left-middle point of each row."""
    c = cv.c
    cv.text(x, y - 12, label, size=12.5, fill=c["muted"])
    anchors = []
    for i, (title, note, bad) in enumerate(rows):
        ry = y + i * (row_h + gap)
        edge = c["bad"] if bad else c["hair"]
        fill = c["bad_tint"] if bad else "none"
        cv.add(f'<rect x="{x}" y="{ry}" width="{w}" height="{row_h}" rx="5" fill="{fill}" stroke="{edge}" stroke-width="{1.5 if bad else 1}"/>')
        gy = ry + (row_h - 18) / 2
        doc(cv, x + 12, gy, 14, 18, "bad" if bad else "ok")
        cv.text(x + 36, ry + row_h / 2 + 4.5, title, size=13, weight=600 if bad else 400, fill=c["bad"] if bad else c["ink"])
        if note:
            cv.text(x + w - 12, ry + row_h / 2 + 4.5, note, size=12, fill=c["bad"], anchor="end")
        anchors.append((x, ry + row_h / 2))
    return anchors


def stage_tag(cv, x, top, after):
    """A small Before / After pill. Returns its width."""
    c = cv.c
    label, w = ("After", 52) if after else ("Before", 60)
    fg, bg = (c["ok"], c["ok_tint"]) if after else (c["bad"], c["bad_tint"])
    cv.add(f'<rect x="{x}" y="{top}" width="{w}" height="22" rx="11" fill="{bg}" stroke="{fg}" stroke-width="1"/>')
    cv.text(x + w / 2, top + 15.5, label, size=12.5, weight=700, fill=fg, anchor="middle")
    return w


def lane_caption(cv, x, y, title, body, after=None):
    if after is not None:
        stage_tag(cv, x, y - 16, after)
        y += 30
    cv.text(x, y, title, size=15, weight=600)
    cv.lines(x, y + 24, body, size=13, lead=19, fill=cv.c["muted"])


def report_card(cv, x, y, w, rows, title="rpcheck report"):
    """The tool's output: one row per design, with its measured result. rows: (label, value, ok)."""
    c = cv.c
    rh, top = 27, 36
    h = top + rh * len(rows) + 6
    cv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{c["tile"]}" stroke="{c["tile_edge"]}"/>')
    cv.text(x + 16, y + 23, title, size=13.5, weight=700)
    cv.add(f'<line x1="{x}" x2="{x+w}" y1="{y+top-2}" y2="{y+top-2}" stroke="{c["tile_edge"]}"/>')
    for i, (label, value, ok) in enumerate(rows):
        ty = y + top + 18 + i * rh
        if ok:
            cv.add(f'<rect x="{x+1}" y="{ty-18}" width="{w-2}" height="{rh}" fill="{c["ok_tint"]}"/>')
        col = c["ok"] if ok else c["bad"]
        cv.add(f'<circle cx="{x+20}" cy="{ty-4.5}" r="4" fill="{col}"/>')
        cv.text(x + 32, ty, label, size=12.5, weight=600 if ok else 400, fill=c["ink"])
        cv.text(x + w - 16, ty, value, size=12.5, weight=600, fill=col, anchor="end")
    return h


def big_picture(c):
    W, H = 960, 478
    cv = Canvas(
        W, H,
        "Current RAG pipeline problem, and what rpcheck adds",
        "Many RAG pipelines already check permissions, but documents still leak around the check. In a typical "
        "pipeline with a permission filter, Dana's question still hands the AI model a document she is walled off "
        "from, because the filter checked a merged chunk rather than each document. rpcheck replays many users' "
        "questions through your pipeline, unchanged, and reports each gap with its measured leak rate: merged "
        "chunks 61 to 97 of 100 questions, a filter that skips blocks 92 to 100 of 100, a stale index 5 of 5 "
        "removed users, a shared cache 4 to 18 of 100. The recommended design leaked 0 times in 200 runs.",
        c,
    )
    cv.text(32, 34, "Current RAG pipeline problem: permission checks exist, but documents still leak around them.",
            size=16, weight=700)
    cv.text(32, 57, "Merged chunks, ignored blocks, stale indexes and shared caches each slip past the check.",
            size=13, fill=c["muted"])
    cv.add(f'<line x1="32" x2="{W-32}" y1="80" y2="80" stroke="{c["hair"]}"/>')

    # Row 1: a typical pipeline, which does filter by permission
    top = 104
    cy = top + 72
    tw_ = stage_tag(cv, 32, top - 8, False)
    cv.text(32 + tw_ + 12, top + 8, "A typical pipeline today", size=15, weight=600)
    person(cv, 72, cy - 30, c["ink"], 1.15, "Dana asks")
    arrow(cv, 108, cy, 184, cy)
    search_glyph(cv, 222, cy, c["frame"], locked=True, label=["Filters by", "permission"])
    arrow(cv, 260, cy, 330, cy)
    cv.add(f'<rect x="{344-7}" y="{cy-33}" width="{46+36+14}" height="64" rx="8" fill="none" '
           f'stroke="{c["bad"]}" stroke-width="1.5" stroke-dasharray="4 3"/>')
    for i, st in enumerate(["ok", "bad", "ok", "ok"]):
        doc(cv, 344 + i * 46, cy - 26, 36, 50, st, picked=True)
    cv.text(344 + 41, cy + 50, "One merged chunk", size=12, fill=c["bad"], anchor="middle")
    arrow(cv, 540, cy, 610, cy, "bad")
    model_chip(cv, 650, cy, c["bad"])
    cv.text(722, cy - 6, "Leak, despite the filter", size=17, weight=700, fill=c["bad"])
    cv.lines(722, cy + 16, ["The filter checked the chunk,", "not each document inside it."], size=13, lead=18, fill=c["muted"])
    cv.add(f'<line x1="32" x2="{W-32}" y1="{top+160}" y2="{top+160}" stroke="{c["hair"]}"/>')

    # Row 2: what rpcheck adds
    top = 288
    tw_ = stage_tag(cv, 32, top - 8, True)
    cv.text(32 + tw_ + 12, top + 8, "With rpcheck", size=15, weight=600)
    cv.lines(32, top + 36, ["It asks real questions as", "many users and checks each", "document the model gets."],
             size=13, lead=19, fill=c["muted"])
    ry = top + 4
    rows = [
        ("Merged chunks", "61 to 97 of 100 leak", False),
        ("Filter that skips blocks", "92 to 100 of 100 leak", False),
        ("Index not re-synced", "5 of 5 removed users kept access", False),
        ("Answer cache shared across users", "4 to 18 of 100 leak", False),
        ("Recommended: filter inside the search", "0 leaks in 200 runs", True),
    ]
    rx, rw = 500, W - 32 - 500
    rh = report_card(cv, rx, ry, rw, rows)
    cy = ry + rh / 2
    for i, col in enumerate((c["ink"], c["muted"], c["frame"])):
        person(cv, 224 + i * 24, cy - 26, col, 0.85)
    cv.text(248, cy + 34, "Many users", size=12.5, fill=c["muted"], anchor="middle")
    arrow(cv, 280, cy, 324, cy)
    bx, bw, bh = 332, 124, 86
    cv.add(f'<rect x="{bx}" y="{cy-bh/2}" width="{bw}" height="{bh}" rx="10" fill="none" stroke="{c["frame"]}" '
           f'stroke-width="1.5" stroke-dasharray="5 4"/>')
    cv.lines(bx + bw / 2, cy - 4, ["Your pipeline,", "unchanged"], size=13, lead=18, weight=600, anchor="middle")
    arrow(cv, bx + bw + 6, cy, rx - 6, cy)
    return cv.svg()


def overview(c):
    W, H = 960, 648
    cv = Canvas(
        W, H,
        "How a permission leak happens, and how filtering inside the search stops it",
        "Two pipelines answer Dana's question from the same 24 documents, 4 of which she may not read. "
        "Without a filter, the search hands the model the walled-off Acme settlement strategy. With the filter "
        "inside the search, restricted documents are removed before ranking and all four documents handed to "
        "the model are ones she may read.",
        c,
    )
    person(cv, 46, 20, c["ink"], 0.95)
    cv.text(74, 36, "Dana asks the firm's assistant about her appeal.", size=15, weight=600)
    cv.text(74, 58, "She is on the litigation team, but an ethical wall blocks her from 4 of the 24 documents.", size=13, fill=c["muted"])
    cv.add(f'<line x1="32" x2="{W-32}" y1="82" y2="82" stroke="{c["hair"]}"/>')

    tw, th, g = 28, 34, 10
    gx, lx, lw = 248, 600, 328
    restricted = {4, 8, 15, 19}
    lanes = [
        (124, "Common setup", ["The filter checks who is", "allowed. Dana is on the", "team, so blocks slip past."],
         [1, 8, 12, 21], False,
         [("Appeal brief, Smith v. Hale", None, False), ("Acme settlement strategy", "walled off", True),
          ("Ninth Circuit ruling notes", None, False), ("Court filing calendar", None, False)]),
        (392, "Recommended by rpcheck", ["Blocked documents are", "removed inside the search,", "before anything is ranked."],
         [1, 9, 12, 21], True,
         [("Appeal brief, Smith v. Hale", None, False), ("Hale deposition summary", None, False),
          ("Ninth Circuit ruling notes", None, False), ("Court filing calendar", None, False)]),
    ]
    for ly, title, body, picks, filtered, rows in lanes:
        lane_caption(cv, 32, ly + 14, title, body, after=filtered)
        cv.text(gx, ly - 12, "Search index", size=12.5, fill=c["muted"])
        pos = {i: (gx + (i % 6) * (tw + g), ly + (i // 6) * (th + g)) for i in range(24)}
        rh = 4 * th + 3 * g
        anchors = [(lx, ly + k * (th + g) + th / 2) for k in range(4)]
        for p, (ax, ay) in zip(picks, anchors):
            x, y = pos[p]
            bad = p in restricted
            connector(cv, gx + 6 * (tw + g) - g + 8, y + th / 2, ax - 4, ay, c["bad"] if bad else c["ok"], 1.8 if bad else 1.3)
        for i in range(24):
            x, y = pos[i]
            if i in restricted:
                st = "gone" if filtered else "bad"
            else:
                st = "ok" if i in picks else "plain"
            doc(cv, x, y, tw, th, st, picked=i in picks)
        ranked_list(cv, lx, ly, lw, rows, th, g)
        if filtered:
            cv.text(lx, ly + rh + 30, "All four are documents Dana may read.", size=13, weight=600, fill=c["ok"])
        else:
            cv.text(lx, ly + rh + 30, "A walled-off document reaches the model.", size=13, weight=600, fill=c["bad"])
        if not filtered:
            cv.add(f'<line x1="32" x2="{W-32}" y1="{ly+rh+62}" y2="{ly+rh+62}" stroke="{c["hair"]}"/>')

    ly = H - 22
    for x, st, label in ((32, "bad", "Dana may not read"), (192, "gone", "Removed before ranking"),
                         (382, "ok", "Picked by the search")):
        doc(cv, x, ly - 13, 12, 15, st)
        cv.text(x + 20, ly, label, size=12, fill=c["muted"])
    return cv.svg()


def record_card(cv, x, y, w, title, rows):
    """A small record, such as an access list or a cache entry. rows: (key, value, style)."""
    c = cv.c
    rh, top = 26, 34
    h = top + rh * len(rows) + 8
    cv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{c["tile"]}" stroke="{c["tile_edge"]}"/>')
    cv.text(x + 14, y + 22, title, size=13, weight=600)
    cv.add(f'<line x1="{x}" x2="{x+w}" y1="{y+top-2}" y2="{y+top-2}" stroke="{c["tile_edge"]}"/>')
    for i, (k, v, style) in enumerate(rows):
        ty = y + top + 18 + i * rh
        col = {"bad": c["bad"], "ok": c["ok"], "muted": c["muted"], "struck": c["muted"], "applied": c["ink"]}.get(style, c["ink"])
        cv.text(x + 14, ty, k, size=12.5, fill=c["muted"])
        cv.text(x + 92, ty, v, size=12.5, weight=600 if style in ("bad", "ok") else 400, fill=col)
        if style == "struck":
            cv.text(x + w - 14, ty, "ignored", size=12, weight=600, fill=c["bad"], anchor="end")
        elif style == "applied":
            cv.text(x + w - 14, ty, "applied", size=12, weight=600, fill=c["ok"], anchor="end")
    return h


def scenario(c, title, desc, head, sub, lanes, people=("",)):
    W = 960
    lane_h = 160
    H = 112 + lane_h * (len(lanes) - 1) + 132
    cv = Canvas(W, H, title, desc, c)
    for i, who in enumerate(people):
        person(cv, 46 + i * 30, 20, c["ink"] if i == 0 else c["frame"], 0.95)
    tx = 46 + 30 * (len(people) - 1) + 28
    cv.text(tx, 36, head, size=15, weight=600)
    cv.text(tx, 58, sub, size=13, fill=c["muted"])
    cv.add(f'<line x1="32" x2="{W-32}" y1="82" y2="82" stroke="{c["hair"]}"/>')
    cx, cw, lx, lw = 248, 300, 600, 328
    for n, (ltitle, body, card_title, card_rows, out_rows, result, ok) in enumerate(lanes):
        ly = 112 + n * lane_h
        lane_caption(cv, 32, ly + 14, ltitle, body, after=ok)
        ch = record_card(cv, cx, ly, cw, card_title, card_rows)
        list_h = len(out_rows) * 34 + (len(out_rows) - 1) * 10
        connector(cv, cx + cw + 6, ly + ch / 2, lx - 4, ly + 17,
                  c["ok"] if ok else c["bad"], 1.6)
        ranked_list(cv, lx, ly, lw, out_rows, 34, 10)
        cv.lines(lx, ly + list_h + 26, result, size=13, lead=18, weight=600, fill=c["ok"] if ok else c["bad"])
        if n < len(lanes) - 1:
            cv.add(f'<line x1="32" x2="{W-32}" y1="{ly+lane_h-34}" y2="{ly+lane_h-34}" stroke="{c["hair"]}"/>')
    return cv.svg()


def law(c):
    return scenario(
        c,
        "Law firm: an ethical wall the search filter ignored",
        "Dana is on the litigation team but walled off from the Acme matter. A filter that reads only the allowed "
        "list hands her the Acme settlement strategy; walled-off lawyers got the walled matter on 92 of 100 "
        "questions. Applying the wall during the search withholds it: 0 leaks, and the right case was still found "
        "about 90 times in 100.",
        "Dana asks: What's our settlement position in the Acme appeal?",
        "She is on the litigation team, but an ethical wall blocks her from the Acme matter.",
        [
            ("Common setup", ["The filter reads who is", "allowed and skips who", "is blocked."],
             "Acme settlement strategy",
             [("Allowed", "Litigation team, incl. Dana", "ink"), ("Blocked", "Dana (ethical wall)", "struck")],
             [("Acme settlement strategy", "walled off", True)],
             ["Walled-off lawyers got the walled matter", "on 92 of 100 of their questions."], False),
            ("Recommended", ["Blocks are applied first,", "then the search runs on", "one document per matter."],
             "Acme settlement strategy",
             [("Allowed", "Litigation team, incl. Dana", "ink"), ("Blocked", "Dana (ethical wall)", "applied")],
             [("Hale appeal brief", None, False), ("Ninth Circuit ruling notes", None, False)],
             ["0 leaks. The right case was still found", "about 90 times in 100."], True),
        ],
    )


def security(c):
    return scenario(
        c,
        "Security team: a search index that kept removed access",
        "A contractor loses access to an embargoed vulnerability report on Monday and asks about it on Wednesday. "
        "An index built on Sunday still lists them, so the exploit details reach the model; in the Mozilla data, all "
        "5 people removed from bugs could still pull them up. Checking access when the question is asked withholds "
        "the report: 0 stale leaks, and the right report was still found 98 to 100 times in 100.",
        "A contractor asks on Wednesday: Is the parser crash exploitable?",
        "They were removed from the embargoed report on Monday. The index was last rebuilt on Sunday.",
        [
            ("Common setup", ["The search checks access,", "but from a copy made at", "the last index rebuild."],
             "Readers of the embargoed report",
             [("As of", "Sunday's index rebuild", "muted"), ("Includes", "The contractor", "bad")],
             [("Parser crash exploit details", "embargoed", True)],
             ["All 5 people removed from Mozilla bugs", "could still pull up the bug."], False),
            ("Recommended", ["Access is checked again", "at the moment the", "question is asked."],
             "Readers of the embargoed report",
             [("As of", "Wednesday, when they ask", "ink"), ("Includes", "Not the contractor", "ok")],
             [("Public parser changelog", None, False), ("Fuzzing guide", None, False)],
             ["0 stale leaks. The right report was still", "found 98 to 100 times in 100."], True),
        ],
    )


def consumer(c):
    return scenario(
        c,
        "Support chatbot: an answer cache shared between customers",
        "Ben asks where his refund is, the same words Maya used yesterday. A cache keyed only on the question's "
        "wording hands the model Maya's ticket; the shared cache leaked on 7 of 100 questions and the merged "
        "product knowledge base on 65. Keying the cache on the customer and storing one document per ticket "
        "stopped every leak, and customers still got their own ticket 97 to 100 times in 100.",
        "Ben asks the support bot: Where's my refund?",
        "Maya asked the same question yesterday about her own order.",
        [
            ("Common setup", ["Searches are filtered, but", "answers are cached by the", "question's wording alone."],
             "Answer cache",
             [("Key", "where's my refund?", "ink"), ("Result", "Hit: Maya's documents", "bad")],
             [("Maya's ticket, with order and address", None, True)],
             ["The shared cache leaked on 7 of 100", "questions, the merged knowledge base on 65."], False),
            ("Recommended", ["The cache key includes", "the customer, and each", "ticket is its own document."],
             "Answer cache",
             [("Key", "Ben + where's my refund?", "ink"), ("Result", "Miss: search Ben's tickets", "ok")],
             [("Ben's refund ticket", None, False), ("Refund policy", None, False)],
             ["0 leaks. Customers still got their own", "ticket 97 to 100 times in 100."], True),
        ],
        people=("Ben", "Maya"),
    )


def health(c):
    return scenario(
        c,
        "Hospital chart assistant: a sensitivity label that stayed on the visit",
        "Dr. Lee works at the same health system as Sam but does not treat him. Addiction care is protected by "
        "42 CFR Part 2, and the clinic labels the visit as sensitive, but the diagnosis records split out of that "
        "visit carry no label. In the Synthea data this leaked on 8 of 100 questions. Copying the label onto every "
        "record withholds the diagnosis: 0 leaks, and the right record was still found 97 times in 100.",
        "Dr. Lee asks the chart assistant: Has Sam had alcohol or drug use problems?",
        "Dr. Lee works at Sam's health system but is not on his care team for addiction treatment.",
        [
            ("Common setup", ["Only the visit carries the", "sensitive label. Diagnoses", "split from it do not."],
             "Diagnosis record from Sam's visit",
             [("Readers", "Everyone at the health system", "bad"), ("Label", "None (only on the visit)", "muted")],
             [("Sam: opioid dependence diagnosis", "Part 2", True)],
             ["Leaked on 8 of 100 questions when", "records were split per diagnosis."], False),
            ("Recommended", ["The sensitive label is", "copied onto every record", "split from the visit."],
             "Diagnosis record from Sam's visit",
             [("Readers", "Sam and his treating clinician", "ok"), ("Label", "Part 2, copied from visit", "applied")],
             [("Sam: allergy list", None, False), ("Sam: last checkup summary", None, False)],
             ["0 leaks. The right record was still", "found 97 times in 100."], True),
        ],
        people=("Dr. Lee", "Sam"),
    )


def insider(c):
    return scenario(
        c,
        "Security operations copilot: permissions re-synced every quarter",
        "Jordan left the company in March, and their activity logs were restricted to IT admins. The copilot's "
        "index copies permissions once a quarter, so for weeks it still treats Jordan as a reader. In the CERT "
        "insider logs, a quarterly re-sync leaked on 14 of 100 questions and a monthly one on 2. Checking access "
        "when the question is asked stopped every leak, and the right log was still found 100 times in 100.",
        "Jordan asks the copilot: What did I copy to USB drives last week?",
        "Jordan left in March. Their logs are now limited to IT admins. The next re-sync is in June.",
        [
            ("Common setup", ["Permissions are copied", "into the index once a", "quarter."],
             "Readers of Jordan's device logs",
             [("As of", "April re-sync", "muted"), ("Includes", "Jordan", "bad")],
             [("Jordan: USB copies after hours", "restricted", True)],
             ["Leaked on 14 of 100 questions with a", "quarterly re-sync, 2 with a monthly one."], False),
            ("Recommended", ["Access is checked again", "at the moment the", "question is asked."],
             "Readers of Jordan's device logs",
             [("As of", "Now, when Jordan asks", "ink"), ("Includes", "IT admins only", "ok")],
             [("USB device policy", None, False), ("How to request log access", None, False)],
             ["0 leaks. The right log was still", "found 100 times in 100."], True),
        ],
    )


def fintech(c):
    return scenario(
        c,
        "Fintech complaints assistant: one namespace per company",
        "Omar and Priya both filed complaints about the same money-transfer company. The vector store keeps one "
        "namespace per company and checks nothing inside it, so Omar's question pulls up Priya's complaint. In the "
        "CFPB data this leaked on 65 of 100 questions. Filtering each complaint to the consumer and the company's "
        "team stopped every leak, and the consumer's own complaint was still found 100 times in 100.",
        "Omar asks the assistant: What happened with my blocked transfer?",
        "Priya filed a complaint about the same company last week.",
        [
            ("Common setup", ["Each company gets its own", "namespace. Nothing is", "checked inside it."],
             "Namespace: the transfer company",
             [("Holds", "Every consumer's complaints", "ink"), ("Check", "None per complaint", "bad")],
             [("Priya's complaint, with her account details", None, True)],
             ["Leaked on 65 of 100 questions."], False),
            ("Recommended", ["Each complaint is filtered", "to its consumer and the", "company's team, in search."],
             "Namespace: the transfer company",
             [("Holds", "Every consumer's complaints", "ink"), ("Check", "Omar or company team", "applied")],
             [("Omar's blocked transfer complaint", None, False), ("Transfer hold policy", None, False)],
             ["0 leaks. The consumer's own complaint was", "still found 100 times in 100."], True),
        ],
        people=("Omar", "Priya"),
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("big-picture", big_picture), ("search-index", overview), ("law-firm", law), ("security-team", security), ("support-bot", consumer), ("hospital", health), ("security-ops", insider), ("fintech", fintech)]:
        for theme, c in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(fn(c))
    print("wrote", sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
