#!/usr/bin/env python3
"""Render every form in data/forms.yaml to static/forms/<id>.pdf.

How to regenerate
    python3 scripts/forms/build.py                  # all forms, about a minute
    python3 scripts/forms/build.py LRA-442 LRA-199  # some forms
    python3 scripts/forms/build.py --html DIR       # also keep each form's HTML in DIR

Run it from anywhere after editing data/forms.yaml (content), scripts/forms/form.css (look) or the seal,
then commit the PDFs with the change. The site build does not run it.

Needs: python3 with PyYAML, network access to Google Fonts, and Brave, Chrome or Chromium (set BROWSER to
its path if it is not found). It talks to the browser over the DevTools protocol on a private pipe.

It stops with an error if a page overflows, a font is missing, a PDF does not have the number of pages
listed in the YAML, or a file is over 150 KB. It cannot tell whether a page looks right: open it and look.
"""
import base64, fcntl, html, json, math, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, urllib.request
import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "static/forms"
PARODY = "PARODY. Not a real legal or official document. moonhoa.com"
PRIVACY = ("Use a nickname. Do not enter an address, contact details, or payment or identity information. "
           "The Board has no use for them and would lose them.")
FONTS = "https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:ital,wght@0,400;0,700;1,400&family=Public+Sans:wght@400;600;700"
BROWSERS = [os.environ.get("BROWSER"), "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "brave-browser", "google-chrome", "chromium"]
GREEN, INK, FAINT, SHADE = "#1f4d3a", "#17212b", "#b9c4bd", "#bcd0c4"
TICK = '<svg viewBox="0 0 12 12"><path d="M2 6.5L5 10L11 1" fill="none" stroke="#a93220" stroke-width="1.8"/></svg>'
STRIKE = '<svg viewBox="0 0 10 10" preserveAspectRatio="none"><path d="M0 10L10 0" stroke="#17212b" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>'


def esc(s):
    s = html.escape(str(s), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\bLRA(-[A-Z0-9]+)+", r'<span class="nb">\g<0></span>', s)
    return re.sub(r"(§|Rev\.) (?=\d)|(?<=\d) (?=OC\b)", lambda m: (m[1] or "") + "\u00a0", s)


# ---------- Diagrams ----------

def svg(w, h, body, fit="xMidYMid meet"):
    return f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="{fit}">{body}</svg>'


def line(x1, y1, x2, y2, stroke=INK, width=1, extra=""):
    return f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{stroke}" stroke-width="{width}" fill="none" {extra}/>'


def label(x, y, s, size=8, anchor="middle", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{INK}" {extra}>{html.escape(str(s))}</text>'


def paper(w, h, step=12):
    d = "".join(f"M{x} 0V{h}" for x in range(0, w + 1, step)) + "".join(f"M0 {y}H{w}" for y in range(0, h + 1, step))
    return f'<path d="{d}" stroke="{FAINT}" stroke-width=".5" fill="none"/>'


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def sector(cx, cy, r, a, b, fill):
    (x1, y1), (x2, y2) = polar(cx, cy, r, a), polar(cx, cy, r, b)
    return f'<path d="M{cx} {cy}L{x1:.1f} {y1:.1f}A{r} {r} 0 0 1 {x2:.1f} {y2:.1f}Z" fill="{fill}" stroke="{GREEN}" stroke-width=".8"/>'


def graph():
    return svg(504, 168, paper(504, 168), "xMidYMid slice")


def site():
    return svg(504, 168, paper(504, 168) + f'<circle cx="252" cy="17" r="13" fill="#fff" stroke="{GREEN}"/>'
               + label(252, 19.6, "EARTH", 6.5, extra='font-weight="700"')
               + label(272, 20, "(watching)", 7.5, "start"), "xMidYMin slice")


def elevation():
    return svg(504, 340, paper(504, 340) + line(0, 320, 504, 320, INK, 1.4) + label(252, 333, "Surface", 8)
               + line(0, 290, 504, 290, GREEN, .8, 'stroke-dasharray="4 3"')
               + label(252, 286, "Height at which an ornament becomes a structure (not to scale)", 8), "xMidYMax slice")


def rim():
    # The untouched surface with the crater's edges marked; the resident draws the rest.
    return svg(240, 130, paper(240, 130, 10) + line(0, 50, 240, 50, INK, 1, 'stroke-dasharray="4 3"')
               + line(50, 42, 50, 58, GREEN, 2) + line(190, 42, 190, 58, GREEN, 2)
               + label(50, 36, "rim") + label(190, 36, "rim") + label(120, 45, "surface, as supplied", 7.5))


def tally():
    out = []
    for i in range(30):
        x, y = (i % 10) * 40, (i // 10) * 40
        out.append(f'<rect x="{x + 2}" y="{y + 2}" width="36" height="36" fill="#fff" stroke="{INK}"/>' + label(x + 6, y + 12, i + 1, 7.5, "start"))
    out.append(f'<rect x="412" y="2" width="90" height="116" fill="{SHADE}" stroke="{INK}" stroke-width="2"/>'
               + label(457, 22, "31", 10, extra='font-weight="700"') + label(457, 56, "LRA-300-STR", 11, extra='font-weight="700"')
               + label(457, 74, "The structure is", 8) + label(457, 85, "now permanent.", 8))
    return svg(504, 120, "".join(out))


def letters():
    boxes = [f'<rect x="{(i % 12) * 42 + 2}" y="{(i // 12) * 48 + 2}" width="38" height="42" fill="#fff" stroke="{INK}"/>' for i in range(24)]
    return svg(506, 94, "".join(boxes))


def wedge():
    cx, cy, r = 40, 232, 205
    out = [sector(cx, cy, r, 12, 15, SHADE), sector(cx, cy, r, 0, 90, "none"), line(cx - 24, cy, cx + r + 4, cy, INK, 1.5)]
    for a in range(0, 91, 5):
        big = a % 15 == 0
        p, q = polar(cx, cy, r, a), polar(cx, cy, r + (8 if big else 4), a)
        out.append(line(*p, *q))
        if big:
            t = polar(cx, cy, r + 17, a)
            out.append(label(t[0] + 2, t[1] + 3, f"{a}°", 11))
    out.append(f'<path d="M{cx - 14} {cy}h28v5h-28z" fill="{INK}"/>' + label(cx, cy + 16, "Pad", 11))
    out += [label(285, 50, "0° is straight down.", 13, "start"), label(285, 69, "90° is along the ground, through the neighbours.", 13, "start"),
            f'<rect x="285" y="90" width="18" height="13" fill="{SHADE}" stroke="{GREEN}"/>', label(311, 101, "12° to 15°: standard. No waiver is", 13, "start"),
            label(311, 118, "required, and you may stop here.", 13, "start"),
            f'<rect x="285" y="132" width="18" height="13" fill="#fff" stroke="{GREEN}"/>', label(311, 143, "Everything else.", 13, "start")]
    return svg(620, 252, "".join(out))


def descent():
    cx, cy, r = 270, 290, 216
    out = [f'<rect x="0" y="{cy}" width="540" height="22" fill="{SHADE}"/>', line(0, cy, 540, cy, INK, 1.6)]
    for a in (-75, -60, -45, -30, 0, 30, 45, 60, 75):
        x, y = polar(cx, cy, r, a)
        out.append(line(cx, cy, x, y, "#8b949c", .8, 'stroke-dasharray="3 3"'))
        tx, ty = polar(cx, cy, r + (12 if a == 0 else 6), a)
        out.append(label(tx, ty + 3, "LRA-NSA-1", 8.5, "middle" if a == 0 else "start" if a > 0 else "end"))
    for a, b in ((12, 15), (-15, -12)):
        out.append(sector(cx, cy, r, a, b, GREEN))
    tx, ty = polar(cx, cy, r, 13.5)
    out.append(line(tx + 1, ty - 1, tx + 28, 30, GREEN, .9) + label(tx + 31, 28, "Approved: 12° to 15° from vertical", 9.5, "start", 'font-weight="700"'))
    out.append(line(0, 12, 540, 12, INK, .8, 'stroke-dasharray="7 4"') + label(0, 23, "50 km. Above this line: disapproval only.", 8.5, "start"))
    out.append(line(0, 246, 540, 246, INK, .8, 'stroke-dasharray="2 3"') + label(0, 257, "500 m: low-scatter", 8.5, "start"))
    out.append(f'<path d="M{cx - 18} {cy - 3}h36v5h-36z" fill="{INK}"/>' + label(cx, cy + 15, "Your pad", 9, extra='font-weight="700"'))
    out.append(f'<path d="M452 {cy}v-16a16 16 0 0 1 32 0v16z" fill="#fff" stroke="{INK}"/>' + label(468, cy + 15, "Neighbour", 9))
    return svg(540, 314, "".join(out))


def albedo():
    out, w = [], 504 / 20
    for i in range(20):
        g = 25 + i * 11
        out.append(f'<rect x="{i * w:.1f}" y="26" width="{w + .3:.1f}" height="34" fill="rgb({g},{g},{g})"/>')
    out.append(f'<rect x="0" y="26" width="504" height="34" fill="none" stroke="{INK}"/>')
    for v, s in ((0, "0%"), (8, "8%"), (12, "12%"), (20, "20% and over")):
        out.append(line(v * w, 60, v * w, 68) + label(v * w, 77, s, 8.5, "start" if v == 0 else "end" if v == 20 else "middle"))
    out += [label(4 * w, 20, "Blight", 9), label(10 * w, 20, "Deficient", 9), label(16 * w, 20, "What was asked for", 9)]
    out += [line(8 * w, 8, 8 * w, 26), line(12 * w, 8, 12 * w, 26)]
    return svg(504, 82, "".join(out))


# name: (function, minimum height in inches)
DRAW = {"graph": (graph, 1.2), "site": (site, 1.75), "elevation": (elevation, 2.2), "rim": (rim, 1.5), "tally": (tally, 1.68),
        "letters": (letters, 1.2), "wedge": (wedge, 2.2), "descent": (descent, 4.1), "albedo": (albedo, 1.0)}


# ---------- Blocks ----------

def box(on=False):
    return f'<span class="b">{TICK if on else ""}</span>'


def options(items):
    out = []
    for o in items:
        o = o if isinstance(o, dict) else {"t": o}
        note = f' <em>({esc(o["s"])})</em>' if o.get("s") else ""
        out.append(f'<span class="o">{box(o.get("x"))}<span>{esc(o["t"])}{note}</span></span>')
    return "".join(out)


class Form:
    def __init__(self, data, craters, seal, css):
        self.d, self.craters, self.seal, self.css, self.n = data, craters, seal, css, 0

    def head(self, text, hint=None):
        self.n += 1
        hint = f' <i>({esc(hint)})</i>' if hint else ""
        return f'<div class="l"><span class="n">{self.n}.</span> {esc(text)}{hint}</div>'

    def field(self, f):
        body = self.head(f["l"], f.get("h")) if f.get("l") else ""
        if f.get("craters"):
            body += f'<div class="craters">{options(self.craters)}</div>'
        elif "draw" in f:
            fn, h = DRAW[f["draw"]]
            body += f'<div class="dg" style="--h:{h}in">{fn()}</div>'
        elif "o" in f:
            body += f'<div class="opts">{options(f["o"])}</div>'
        elif "v" in f:
            body += f'<div class="v pre">{esc(f["v"])}</div>'
        elif "space" in f:
            body += f'<div style="flex:1;min-height:{f["space"]}in"></div>'
        elif "lines" in f:
            body += f'<div class="lines" style="--n:{f["lines"]}">{"<i></i>" * 24}</div>'
        else:
            body += f'<div class="v">{esc(f.get("u", ""))}</div>'
        return f'<div class="f" style="--w:{f.get("w", 1)}">{body}</div>'

    def table(self, t):
        cols = t["cols"]
        total = sum(c["w"] for c in cols)
        css = lambda c: "c" if c.get("box") or c.get("num") or c.get("tick") else "s" if c.get("shade") else ""
        out = [f'<table class="{"tall" if t.get("tall") else ""} {"compact" if t.get("compact") else ""}">'
               f'<caption>{self.head(t["l"], t.get("h", "").rstrip("."))}</caption><colgroup>',
               *(f'<col style="width:{100 * c["w"] / total:.2f}%">' for c in cols), "</colgroup><thead><tr>",
               *(f'<th class="{css(c)}">{esc(c["h"])}</th>' for c in cols), "</tr></thead><tbody>"]
        fill = t.get("fill", [])
        for i in range(t.get("rows", len(fill))):
            cells = fill[i] if i < len(fill) else []
            out.append("<tr>" + "".join(
                f'<td class="{css(c)}">' + (box(c.get("tick")) if c.get("box") or c.get("tick") else str(i + 1) if c.get("num")
                                             else esc(cells[j]) if j < len(cells) else "") + "</td>"
                for j, c in enumerate(cols)) + "</tr>")
        return "".join(out) + "</tbody></table>"

    def block(self, b):
        if "row" in b:
            fs = b["row"]
            kind = "draw" if any("draw" in f for f in fs) else "tall" if any("lines" in f or "space" in f for f in fs) else "opt" if any("o" in f or "craters" in f for f in fs) else ""
            return f'<div class="row {kind}">{"".join(map(self.field, fs))}</div>'
        if "check" in b:
            c = b["check"]
            return f'<div class="check"><div class="l">{esc(c["l"])}</div><div class="grid" style="--c:{c["cols"]}">{options(c["o"])}</div></div>'
        if "table" in b:
            return self.table(b["table"])
        if "prose" in b:
            two = "two" if len(b["prose"]) == 4 else ""
            return f'<div class="prose {two}">' + "".join(f'<div><h2>{esc(s["h"])}</h2>{"".join(f"<p>{esc(p)}</p>" for p in s["p"])}</div>' for s in b["prose"]) + "</div>"
        if "list" in b:
            return '<table class="list">' + "".join(f"<tr><th>{esc(a)}</th><td>{esc(t)}</td></tr>" for a, t in b["list"]) + "</table>"
        if "slip" in b:
            s = b["slip"]
            return f'<div class="slip"><h2>{esc(s["h"])}</h2><p>{esc(s["p"])}</p><small>{esc(s["s"])}</small><div><span>{esc(s["m"])}</span><span>{esc(s["d"])}</span></div></div>'
        if "decl" in b:
            return f'<div class="decl"><b>{esc(b.get("dl", "Declaration"))}</b> <span>{esc(b["decl"])}</span></div>'
        for k in ("part", "text", "notice", "cut"):
            if k in b:
                return f'<div class="{k} {"big" if b.get("big") else ""}">{esc(b[k])}</div>'
        raise SystemExit(f'{self.d["id"]}: unknown block {list(b)}')

    def office(self):
        out = []
        for e in [{"l": "Received (date)"}, {"l": "Filed under"}] + self.d["office"]:
            body = f'<div class="opts">{options(e["o"])}</div>' if "o" in e else f'<div class="stamp">{esc(e["v"])}</div>' if "v" in e else f'<div class="v">{esc(e.get("u", ""))}</div>'
            out.append(f'<div class="of {"strike" if e.get("strike") else ""}" style="--w:{e.get("w", 1)}"><div class="l">{esc(e["l"])}</div>{body}{STRIKE if e.get("strike") else ""}</div>')
        out.append('<div class="of keeper"><div class="l">Keeper of the Dust Drift Ledger</div><div class="stamp">[Position Vacant — Intent Endorsed]</div></div>')
        return f'<div class="office"><b>OFFICE USE ONLY</b><div>{"".join(out)}</div></div>'

    def html(self):
        d, pages = self.d, []
        total = len(d["sheets"])
        cite = f'Section {" and ".join(["§ " + c for c in d["cite"]][:2])}' if len(d["cite"]) < 3 else "Sections § " + ", § ".join(d["cite"])
        cite = cite.replace("Section §", "§").replace("Sections §", "§") if d["cite"] else "Not mentioned in the Charter"
        for i, blocks in enumerate(d["sheets"], 1):
            top = f'<div class="parody-top">{PARODY}</div>' if d.get("board") else ""
            if i == 1:
                fee = f'<p class="fee">Fee: {esc(d["fee"])}. Oxygen Credits only. Nothing is payable with this form.</p>' if d.get("fee") else ""
                top += (f'<header>{self.seal}<div class="org"><b>Moon Homeowners Association</b><span>Operating under the administrative authority of the Lunar Residential Authority</span></div>'
                        f'<div class="num"><span>Form</span><b>{d["id"]}</b></div></header>'
                        f'<div class="title"><h1>{esc(d["title"])}</h1><div class="cite"><b>{esc(d["kind"])}</b>Lunar Residential Charter of 1973, Rev. 7<br>{esc(cite)}</div></div>'
                        f'<div class="how"><p><b>Instructions.</b> {esc(d["how"])}</p>{fee}</div><p class="priv">{PRIVACY}</p>')
            else:
                top += f'<div class="cont"><b>{esc(d["title"])}</b><span>{d["id"]}</span></div>'
            body = "".join(map(self.block, blocks))
            end = ""
            if i == total:
                end = (f'<div class="after"><span>{esc(d["see"])}</span></div>' if d.get("see") else "") + self.office()
            elif not d["id"].endswith(("001-E", "AIR-001")):
                end = '<div class="after"><span>Continues overleaf. The Board is aware that you had hoped otherwise.</span></div>' if d["id"] == "LRA-042-A" else '<div class="after"><span>Continues overleaf.</span></div>'
            rev = d.get("rev", "Rev. 7. Discard Revs. 1 to 6.")
            pages.append(f'<section class="sheet">{top}<main>{body}</main>{end}<footer><span>{esc(rev)}</span><b>{PARODY}</b><span>{d["id"]} · Page {i} of {total}</span></footer></section>')
        return (f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{d["id"]}: {html.escape(d["title"])} (Moon HOA, parody)</title>'
                f'<style>{self.css}</style></head><body>{"".join(pages)}</body></html>')


# ---------- Browser ----------

class Browser:
    def __init__(self):
        exe = next((p for b in BROWSERS if b and (p := shutil.which(b))), None)
        if not exe:
            raise SystemExit("No Brave, Chrome or Chromium found. Set BROWSER to its path.")
        self.profile = tempfile.mkdtemp(prefix="forms-")
        # The browser reads commands on descriptor 3 and answers on 4. Move ours out of the way first.
        r1, w1 = (fcntl.fcntl(x, fcntl.F_DUPFD, 20) for x in os.pipe())
        r2, w2 = (fcntl.fcntl(x, fcntl.F_DUPFD, 20) for x in os.pipe())
        self.proc = subprocess.Popen(
            ["/bin/bash", "-c", f'exec "$@" 3<&{r1} 4>&{w2}', "_", exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--remote-debugging-pipe",
             f"--user-data-dir={self.profile}", "about:blank"],
            pass_fds=(r1, w2), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r1), os.close(w2)
        self.tx, self.rx, self.id, self.session = os.fdopen(w1, "wb", 0), os.fdopen(r2, "rb"), 0, None
        target = self.send("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.send("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.send("Page.enable")
        self.frame = self.send("Page.getFrameTree")["frameTree"]["frame"]["id"]

    def send(self, method, **params):
        self.id += 1
        msg = {"id": self.id, "method": method, "params": params}
        if self.session:
            msg["sessionId"] = self.session
        self.tx.write(json.dumps(msg).encode() + b"\0")
        while True:
            buf = bytearray()
            while (c := self.rx.read(1)) != b"\0":
                if not c:
                    raise SystemExit("The browser closed the connection.")
                buf += c
            reply = json.loads(buf)
            if reply.get("id") == self.id:
                if "error" in reply:
                    raise SystemExit(f"{method}: {reply['error']}")
                return reply["result"]

    def eval(self, js):
        r = self.send("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
        return r["result"].get("value")

    def close(self):
        self.proc.kill()
        self.proc.wait()
        shutil.rmtree(self.profile, ignore_errors=True)


# Anything that sticks out of a page, a field or a table cell, and any font that did not load.
CHECK = """(async()=>{await document.fonts.ready;const bad=[];
for(const f of document.fonts)if(f.status==='error')bad.push('font '+f.family);
for(const q of ["400 12px 'Public Sans'","700 12px 'Public Sans'","700 12px 'Libre Caslon Text'"])if(!document.fonts.check(q))bad.push('font '+q);
if(document.querySelector('svg span'))bad.push('HTML inside a diagram');
document.querySelectorAll('.sheet,main,.f,.of,.num,td,th,.check,.o,footer').forEach(e=>{
if(e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)bad.push(`${e.className||e.tagName} ${e.scrollWidth}x${e.scrollHeight} in ${e.clientWidth}x${e.clientHeight}: ${e.textContent.slice(0,50)}`)});
document.querySelectorAll('.row').forEach(e=>{const t=Math.max(...[...e.children].map(c=>c.getBoundingClientRect().bottom));if(t>e.getBoundingClientRect().bottom+1.5)bad.push('row overflows: '+e.textContent.slice(0,50))});
const m=[...document.querySelectorAll('main')].map(e=>{const k=[...e.children];let u=0;for(let i=1;i<k.length;i++)u+=k[i].getBoundingClientRect().top-k[i-1].getBoundingClientRect().bottom;return Math.round(u/k.length)});
return {bad,gaps:m}})()"""


def fetch(url):
    # A plain user agent gets static TrueType files, which embed as real fonts. Variable fonts would not.
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl"}), timeout=30) as r:
        return r.read()


def main():
    args = sys.argv[1:]
    keep = None
    if "--html" in args:
        i = args.index("--html")
        keep = pathlib.Path(args[i + 1])
        keep.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    data = yaml.safe_load((ROOT / "data/forms.yaml").read_text(encoding="utf-8"))
    unknown = set(args) - {f["id"] for f in data["forms"]}
    if unknown:
        raise SystemExit(f"Not in data/forms.yaml: {', '.join(sorted(unknown))}")
    fonts = re.sub(r"url\((https:[^)]+)\)", lambda m: f"url(data:font/ttf;base64,{base64.b64encode(fetch(m[1])).decode()})", fetch(FONTS).decode())
    css = fonts + (HERE / "form.css").read_text(encoding="utf-8")
    seal = (ROOT / "layouts/_partials/seal.html").read_text(encoding="utf-8").strip()
    OUT.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("The browser stopped answering.")))
    browser, failed = Browser(), False
    try:
        for d in data["forms"]:
            if args and d["id"] not in args:
                continue
            signal.alarm(45)
            page = Form(d, data["craters"], seal, css).html()
            name = d["id"].lower()
            if keep:
                (keep / f"{name}.html").write_text(page, encoding="utf-8")
            browser.send("Page.setDocumentContent", frameId=browser.frame, html=page)
            found = browser.eval(CHECK)
            pdf = base64.b64decode(browser.send("Page.printToPDF", printBackground=True, preferCSSPageSize=True)["data"])
            # A fixed date, so that rebuilding an unchanged form changes nothing in git.
            pdf = re.sub(rb"D:\d{14}", b"D:20261224000000", pdf)
            pages = len(re.findall(rb"/Type\s*/Page\b", pdf))
            problems = found["bad"]
            if pages != len(d["sheets"]):
                problems.append(f"{pages} pages, expected {len(d['sheets'])}")
            if len(pdf) > 150_000:
                problems.append("over 150 KB")
            (OUT / f"{name}.pdf").write_bytes(pdf)
            print(f"{name}.pdf  {pages}p  {len(pdf) // 1000} KB  gaps {found['gaps']}", *(f"\n    PROBLEM {p}" for p in problems), sep="")
            failed |= bool(problems)
    finally:
        browser.close()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
