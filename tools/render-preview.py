#!/usr/bin/env python3
"""Render the shipped template archive into a static HTML preview.

Reads server/assets/templates.boardarchive (the real artifact) and emits
docs/preview.html so the board set can be inspected without building the Go server.
Run: python3 tools/render-preview.py
"""
import json
import os
import zipfile
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "server", "assets", "templates.boardarchive")
OUT = os.path.join(ROOT, "docs", "preview.html")

SWATCH = {
    "propColorGray": "#6b7280", "propColorBlue": "#2563eb", "propColorYellow": "#d97706",
    "propColorOrange": "#ea580c", "propColorPurple": "#7c3aed", "propColorPink": "#db2777",
    "propColorRed": "#dc2626", "propColorGreen": "#16a34a", "propColorBrown": "#92400e",
    "propColorDefault": "#6b7280",
}


def load_boards():
    order = ["Client Pipeline", "Content Calendar", "Client Retainer & Deliverables",
             "Production Tracker", "Campaign & Performance", "Team & Capacity",
             "Agency OKRs", "Welcome to Petakan Studio"]
    boards = []
    with zipfile.ZipFile(ARCHIVE) as z:
        for name in z.namelist():
            if not name.endswith("board.jsonl"):
                continue
            lines = [json.loads(l) for l in z.read(name).decode().splitlines() if l.strip()]
            board = lines[0]["data"]
            cards = [l["data"] for l in lines[1:] if l["data"]["type"] == "card"]
            views = [l["data"] for l in lines[1:] if l["data"]["type"] == "view"]
            boards.append({"board": board, "cards": cards, "views": views})
    boards.sort(key=lambda b: order.index(b["board"]["title"])
                if b["board"]["title"] in order else 99)
    return boards


def option_of(board, prop, value_id):
    for o in prop.get("options") or []:
        if o["id"] == value_id:
            return o
    return None


def chip(prop, card):
    """Render one property value as a chip / text."""
    pid = prop["id"]
    val = card["fields"].get("properties", {}).get(pid)
    if val in (None, "", []):
        return ""
    ptype = prop["type"]
    if ptype == "select":
        o = option_of(board_ctx, prop, val)
        if not o:
            return ""
        c = SWATCH.get(o["color"], "#6b7280")
        return (f'<span class="chip" style="--c:{c}">'
                f'<i></i>{escape(o["value"])}</span>')
    if ptype == "multiSelect":
        out = []
        for vid in (val if isinstance(val, list) else [val]):
            o = option_of(board_ctx, prop, vid)
            if o:
                out.append(f'<span class="chip" style="--c:{SWATCH.get(o["color"], "#6b7280")}">'
                           f'<i></i>{escape(o["value"])}</span>')
        return "".join(out)
    if ptype in ("number",):
        return f'<span class="meta">{escape(str(val))}</span>'
    return f'<span class="meta">{escape(str(val))[:40]}</span>'


board_ctx = None


def render(board_rec, idx):
    global board_ctx
    b = board_rec["board"]
    board_ctx = b
    props = b.get("cardProperties") or []
    group_by = None
    for p in props:
        if p["type"] == "select" and p["name"].lower() in (
                "deal stage", "status", "production stage", "topik"):
            group_by = p
            break

    cards_html = ""
    if group_by:
        cols = []
        for opt in group_by["options"]:
            cards = [c for c in board_rec["cards"]
                     if c["fields"].get("properties", {}).get(group_by["id"]) == opt["id"]]
            if not cards:
                continue
            inner = ""
            for c in cards:
                meta = "".join(chip(p, c) for p in props
                               if p["id"] != group_by["id"] and p["name"] != "PIC")
                tpl = ' <span class="tpl">template</span>' if c["fields"].get("isTemplate") else ""
                inner += (f'<div class="card"><div class="ct">'
                          f'<span class="ico">{c["fields"].get("icon", "")}</span>'
                          f'{escape(c["title"])}{tpl}</div>'
                          f'<div class="cmeta">{meta}</div></div>')
            cols.append(
                f'<div class="col"><div class="colhead">'
                f'<span class="dot" style="background:{SWATCH.get(opt["color"], "#6b7280")}"></span>'
                f'{escape(opt["value"])}<span class="count">{len(cards)}</span></div>'
                f'<div class="colbody">{inner}</div></div>')
        cards_html = f'<div class="kanban">{"".join(cols)}</div>'
    else:
        rows = ""
        for c in board_rec["cards"]:
            meta = "".join(chip(p, c) for p in props)
            rows += (f'<tr><td><span class="ico">{c["fields"].get("icon", "")}</span>'
                     f'{escape(c["title"])}</td><td class="cmeta">{meta}</td></tr>')
        cards_html = (f'<table class="tbl"><thead><tr><th>Card</th><th>Properties</th></tr>'
                      f'</thead><tbody>{rows}</tbody></table>')

    views = ""
    for v in board_rec["views"]:
        vt = v["fields"].get("viewType", "")
        views += f'<span class="view"><b>{vt}</b> {escape(v["title"])}</span>'

    proplist = ""
    for p in props:
        opts = ", ".join(o["value"] for o in (p.get("options") or []))
        opt_html = f'<div class="opts">{escape(opts)}</div>' if opts else ""
        proplist += (f'<div class="proprow"><span class="pname">{escape(p["name"])}</span>'
                     f'<span class="ptype">{p["type"]}</span>{opt_html}</div>')

    return f"""
<section class="board" id="b{idx}">
  <header>
    <div class="bicon">{b.get("icon", "")}</div>
    <div>
      <h2>{escape(b["title"])}</h2>
      <p class="desc">{escape(b.get("description") or "")}</p>
    </div>
    <div class="stats"><span>{len(board_rec["cards"])} cards</span><span>{len(board_rec["views"])} views</span></div>
  </header>
  <div class="views">{views}</div>
  <div class="props">{proplist}</div>
  {cards_html}
</section>"""


def main():
    boards = load_boards()
    nav = "".join(f'<a href="#b{i}">{b["board"].get("icon","")} {escape(b["board"]["title"])}</a>'
                  for i, b in enumerate(boards))
    sections = "".join(render(b, i) for i, b in enumerate(boards))

    html = f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Petakan Studio — Template Preview</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#0b0d10;color:#e6e8eb;
  font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}}
.wrap{{max-width:1240px;margin:0 auto;padding:32px 24px 80px}}
h1{{font-size:26px;margin:0 0 6px;letter-spacing:-.02em}}
.sub{{color:#8b929c;margin:0 0 26px;font-size:13px}}
nav{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:36px;position:sticky;top:0;
  background:#0b0d10;padding:12px 0;z-index:5;border-bottom:1px solid #1c2027}}
nav a{{color:#b6bcc6;text-decoration:none;font-size:12.5px;padding:6px 11px;
  border:1px solid #22272f;border-radius:99px;background:#12151a}}
nav a:hover{{border-color:#3a4250;color:#fff}}
.board{{margin:0 0 56px;padding-top:8px}}
.board header{{display:flex;gap:14px;align-items:flex-start;margin-bottom:14px}}
.bicon{{font-size:26px;line-height:1;padding-top:2px}}
h2{{margin:0;font-size:19px;letter-spacing:-.01em}}
.desc{{margin:3px 0 0;color:#8b929c;font-size:12.5px;max-width:70ch}}
.stats{{margin-left:auto;display:flex;gap:14px;color:#6d747e;font-size:12px;white-space:nowrap}}
.views{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}}
.view{{font-size:11.5px;color:#8b929c;background:#12151a;border:1px solid #22272f;
  border-radius:6px;padding:4px 9px}}
.view b{{color:#7aa2f7;font-weight:600;text-transform:uppercase;font-size:9.5px;
  letter-spacing:.06em;margin-right:5px}}
.props{{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));
  gap:1px;background:#191d24;border:1px solid #191d24;border-radius:8px;
  overflow:hidden;margin-bottom:18px}}
.proprow{{background:#0f1217;padding:9px 12px}}
.pname{{font-size:12px;color:#cdd3dc;display:block}}
.ptype{{font-size:9.5px;color:#5f6773;text-transform:uppercase;letter-spacing:.07em}}
.opts{{font-size:11px;color:#7f8792;margin-top:4px;line-height:1.45}}
.kanban{{display:flex;gap:12px;overflow-x:auto;padding-bottom:10px}}
.col{{flex:0 0 236px;background:#0f1217;border:1px solid #191d24;border-radius:9px;padding:10px}}
.colhead{{display:flex;align-items:center;gap:7px;font-size:12px;color:#c3c9d3;
  margin-bottom:9px;font-weight:500}}
.dot{{width:8px;height:8px;border-radius:99px}}
.count{{margin-left:auto;color:#5f6773;font-size:11px}}
.colbody{{display:flex;flex-direction:column;gap:7px}}
.card{{background:#161a20;border:1px solid #22272f;border-radius:7px;padding:9px 10px}}
.ct{{font-size:12.5px;color:#e6e8eb;line-height:1.35}}
.ico{{margin-right:5px}}
.tpl{{font-size:9px;color:#7aa2f7;border:1px solid #2b3a55;border-radius:4px;
  padding:0 4px;margin-left:5px;vertical-align:1px}}
.cmeta{{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}}
.chip{{font-size:10.5px;color:var(--c);border:1px solid color-mix(in srgb,var(--c) 40%,transparent);
  background:color-mix(in srgb,var(--c) 13%,transparent);border-radius:4px;
  padding:1px 6px;display:inline-flex;align-items:center;gap:4px}}
.chip i{{width:5px;height:5px;border-radius:99px;background:var(--c)}}
.meta{{font-size:10.5px;color:#7f8792;border:1px solid #22272f;border-radius:4px;padding:1px 6px}}
.tbl{{width:100%;border-collapse:collapse;font-size:12.5px}}
.tbl th{{text-align:left;color:#6d747e;font-weight:500;font-size:10.5px;
  text-transform:uppercase;letter-spacing:.07em;padding:8px 10px;border-bottom:1px solid #191d24}}
.tbl td{{padding:9px 10px;border-bottom:1px solid #14181e;vertical-align:top}}
.tbl td.cmeta{{display:flex;flex-wrap:wrap;gap:4px}}
footer{{color:#5f6773;font-size:11.5px;border-top:1px solid #191d24;padding-top:16px}}
</style></head><body><div class="wrap">
<h1>Petakan Studio — Template Preview</h1>
<p class="sub">Dirender langsung dari <code>server/assets/templates.boardarchive</code> ·
8 boards · data asli yang di-import server saat pertama jalan</p>
<nav>{nav}</nav>
{sections}
<footer>Preview statis. Tingkah laku sebenarnya (drag, filter, calendar) ada di server Go —
jalankan <code>make server</code> untuk versi hidup.</footer>
</div></body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(OUT, len(html), "bytes")


if __name__ == "__main__":
    main()
