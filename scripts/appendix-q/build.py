#!/usr/bin/env python3
"""Builds static/appendix-q.pdf: the Dust Drift Liability Matrix, 847 pages, 214 scenarios x 31 modifiers.

Deterministic: same inputs, same bytes. Python 3 standard library only. Usage: python3 build.py [out.pdf] [rulings.json]
"""
import json, math, random, re, sys, pathlib
from collections import defaultdict, Counter
import pdf
from pdf import smart, width
from oddities import RULINGS, NOTES

HERE = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "../../static/appendix-q.pdf"
TOTAL = 847
rnd = random.Random(1973)
GREEN, RED, INK, GREY = (0.122, 0.302, 0.227), (0.663, 0.196, 0.125), (0.09, 0.13, 0.17), (0.38, 0.41, 0.42)
TIERC = {0: GREEN, 1: INK, 2: (0.6, 0.35, 0.05), 3: RED}
FINE = {0: 0, 1: 20, 2: 60, 3: 200}
L, R, TOP, BOT, COL = 54, 558, 736, 58, 172
PARODY = "PARODY. Not a real legal or official document. moonhoa.com"


# ---------- data ----------
def pools(*names):
    out, key = defaultdict(list), None
    for n in names:
        for line in (HERE / n).read_text().splitlines():
            if line.startswith("# "):
                key = line[2:]
            elif line:
                out[key].append(line)
    return out


divisions, scen = [], []
for f in ("scenarios-1.txt", "scenarios-2.txt"):
    for line in (HERE / f).read_text().splitlines():
        p = [x.strip() for x in line.split("|")]
        if line.startswith("# "):
            divisions.append(dict(key=p[0][2:], title=p[1], intro=p[2], first=len(scen) + 1))
        else:
            scen.append(dict(n=len(scen) + 1, title=p[0], cm=int(p[1]), cause=p[2], origin=p[3], sec=p[4], facts=p[5], div=len(divisions)))
mods = []
for k, v in pools("modifiers.txt").items():
    name, op, desc = [x.strip() for x in k.split("|")]
    mods.append(dict(n=len(mods) + 1, name=name, op=op, desc=desc, lines=v))
assert len(scen) == 214 and len(mods) == 31 and len(divisions) == 12
P = pools("pools.txt", "pools-more.txt")
D = pools("divisions.txt")
# Scenarios whose subject does not suit the shared remarks of its division.
NODIV = {24, 25, 36, 57, 60, 105, 121, 124, 126, 131, 133, 134, 135, 137, 139, 140, 142, 143, 147, 153, 154, 156, 158, 161, 165, 169,
         170, 174, 175, 176, 177, 178, 179, 181, 184, 189, 192, 193, 194, 195, 196}
ALIAS = {"Gentle Breeze": "the gentle breeze", "Full Earth": "the full Earth", "New Earth": "the new Earth", "Climate": "climate"}
PLAIN = {"Wind", "Rain", "Fog", "Snow", "Humidity", "Thunder", "Earthshine", "Howling"}


def modphrase(m):
    n = m["name"]
    return ALIAS.get(n) or (n.lower() if n in PLAIN else "the " + n.lower())


def apply(cm, op):
    if cm == 0:
        return 0
    if op == "nil":
        return cm
    if op == "half":
        return (cm + 1) // 2
    if op == "x2":
        return cm * 2
    if op == "x1.5":
        return (cm * 3 + 1) // 2
    return max(0, cm + int(op))


def tier(cm):
    return 0 if cm <= 30 else 1 if cm <= 100 else 2 if cm <= 300 else 3


def m2(cm):
    return f"{cm // 100:,}.{cm % 100:02d}"


def metres(cm):
    return m2(cm) + " metres"


def tname(t):
    return "a finding of no violation" if t == 0 else "a Dust Event" if t == 3 else f"Tier {t}"


def cap(s):
    return s[0].upper() + s[1:]


class Bag:
    """Deals items in shuffled rounds, keeping about half a round between repeats."""
    def __init__(self, items):
        self.items, self.deck, self.last = list(items), [], []

    def draw(self, ok=lambda x: True):
        for _ in range(4):
            for i, x in enumerate(self.deck):
                if ok(x):
                    self.deck.pop(i)
                    self.last = (self.last + [x])[-max(1, len(self.items) // 2):]
                    return x
            fresh = [x for x in self.items if x not in self.last]
            rnd.shuffle(fresh)
            old = [x for x in self.last if x not in self.deck]
            rnd.shuffle(old)
            self.deck += [x for x in fresh if x not in self.deck] + old
        raise RuntimeError("empty bag")


B = {k: Bag(v) for k, v in P.items()}
DB = {k: Bag(v[:8]) for k, v in D.items()}
OB = {k: Bag(v[8:]) for k, v in D.items()}
MB = {m["n"]: Bag(m["lines"]) for m in mods}

rul = {}
for s in scen:
    for m in mods:
        d = apply(s["cm"], m["op"])
        rul[s["n"], m["n"]] = dict(s=s, m=m, b=s["cm"], d=d, t=tier(d))
order = list(rul)
bytier, bydist = defaultdict(list), defaultdict(list)
for k, r in rul.items():
    if r["b"]:
        bytier[r["t"]].append(k)
        bydist[r["d"]].append(k)
refs = []


def fill(text, r, /, **kw):
    s, m = r["s"], r["m"]
    v = dict(b=metres(r["b"]), d=metres(r["d"]), d2=metres(r["d"]), D=metres(abs(r["d"] - r["b"])), cause=s["cause"], Cause=cap(s["cause"]),
             origin=s["origin"], Origin=cap(s["origin"]), mod=modphrase(m), Mod=cap(modphrase(m)))
    v.update(kw)
    return cap(re.sub(r"\{(\w+)\}", lambda x: v[x[1]], text))


def fact(r):
    d, t = r["d"], r["t"]
    kind = f"fact-{t}" if rnd.random() < 0.6 else "fact-any"
    if d < 3:
        kind = "fact-0"
    mt = d / 100
    boots = d / 30
    bt = f"{boots:.1f}"
    kw = dict(fall=f"{math.sqrt(2 * mt / 1.62):.1f}", rov=f"{mt * 3.6 / 8:.2f}", ns=f"{mt / 0.299792458:.1f}", boots=bt,
              trail=f"{int(320000 // max(d, 1)):,}", pct=f"{d / 91.44 * 100:.0f}", thr=f"{d / 30:.1f}",
              over0=metres(d - 30), Over0=metres(d - 30), to2=metres(101 - d), over1=metres(d - 100), to3=metres(301 - d),
              over3=metres(d - 300), spare=metres(30 - d), rate=f"{FINE[t] / mt:.2f} OC" if d else "")
    ok = (lambda x: "nanoseconds" not in x and "glove" not in x) if d > 400 else (lambda x: True)
    return fill(B[kind].draw(ok), r, **kw)


def xref(r, key):
    """A reference to another ruling whose claim is true by construction. Recorded for the checker."""
    t = r["t"]
    roll = rnd.random()
    pick = lambda pool: next((k for k in (pool[rnd.randrange(len(pool))] for _ in range(60)) if abs(k[0] - key[0]) > 2 and k not in RULINGS), None)
    if roll < 0.2 and len(bydist[r["d"]]) > 40:
        kind, k = "xref-dist", pick(bydist[r["d"]])
    elif roll < 0.4 and t >= 1:
        kind, k = "xref-lower", pick(bytier[t - 1])
    elif roll < 0.6 and t < 3:
        kind, k = "xref-higher", pick(bytier[t + 1])
    else:
        kind, k = "xref-same", pick(bytier[t])
    if not k:
        return ""
    o = rul[k]
    ok = (lambda x: len(x.split("{t}")) == 1) if len(o["s"]["title"]) > 34 else (lambda x: True)
    refs.append(dict(src=key, dst=k, kind=kind))
    return fill(B[kind].draw(ok), r, r=f"{k[0]}.{k[1]}", pg=f"[[{k[0]}.{k[1]}]]", t=o["s"]["title"].replace('"', "'"), c=o["s"]["cause"], tier=tname(o["t"]), d2=metres(o["d"]))


def plea(r):
    p = B["plea"].draw()
    return fill(B["frame"].draw(), r, p=p) + " " + B["reply"].draw()


def evidence(r):
    s = r["s"]
    if s["n"] not in NODIV and rnd.random() < 0.55:
        return fill(DB[divisions[s["div"] - 1]["key"]].draw(), r)
    return B["assessor"].draw()


def orders(r):
    s, t = r["s"], r["t"]
    if t and s["n"] not in NODIV and rnd.random() < 0.3:
        return fill(OB[divisions[s["div"] - 1]["key"]].draw(), r)
    return B[f"order-{t}"].draw()


PATTERNS = ["ME", "MP", "EMO", "PM", "MEO", "MFO", "MPO", "MX", "FMO", "XM", "EMF", "MXO", "MEF", "PMF", "EPM", "MOF", "MO", "PMX"]
pat = Bag(PATTERNS)
prev, recent, used = None, [], set()


def sentences(t):
    return {x for x in re.split(r'(?<=[.?!"]) (?=[A-Z"0-9])', t) if len(x.split()) > 2}


def compose(key, r):
    """One generated ruling."""
    global prev
    if r["b"] == 0:
        still = ("drift", "regolith", "furthest", "tapers", "shovel", "footprint", "figure", "length", "retreat", "disturbance", "grains", "outline", "edge")
        look = B["assessor"].draw(lambda x: not any(w in x.lower() for w in still)) + " " if rnd.random() < 0.3 else ""
        return fill(B["zero"].draw(), r) + " " + look + B["zero-close"].draw()
    prev = ptn = pat.draw(lambda x: x != prev)
    parts = []
    for c in ptn:
        parts.append(fill(MB[key[1]].draw(), r) if c == "M" else evidence(r) if c == "E" else plea(r) if c == "P" else fact(r) if c == "F"
                     else xref(r, key) if c == "X" else orders(r))
    if r["t"] == 0 and "O" not in ptn:
        parts.append(B["order0-short"].draw())
    return " ".join(p for p in parts if p)


for key in order:
    r = rul[key]
    if key in RULINGS:
        r["text"], r["odd"] = RULINGS[key]["text"], True
        for x in re.findall(r"\[\[(\d+)\.(\d+)\]\]", r["text"]):
            refs.append(dict(src=key, dst=(int(x[0]), int(x[1])), kind="hand"))
        continue
    for attempt in range(40):  # nothing said here may have been said in the last 25 rulings
        mark = len(refs)
        r["text"] = compose(key, r)
        here = sentences(r["text"])
        if r["text"] not in used and not any(here & seen for seen in recent[-9 if r["b"] == 0 else -25:]):
            break
        del refs[mark:]
    used.add(r["text"])
    recent = (recent + [here - set(P["order0-short"])])[-25:]
for k, n in NOTES.items():
    rul[k]["note"] = n
    for x in re.findall(r"\[\[(\d+)\.(\d+)\]\]", n):
        refs.append(dict(src=k, dst=(int(x[0]), int(x[1])), kind="note"))
for k, o in RULINGS.items():
    for f in ("fine", "liable", "note"):
        if o.get(f):
            rul[k][f] = o[f]

# ---------- layout ----------
TOK = re.compile(r"\[\[(\d+)\.(\d+)\]\]|\[\[(\w+)\]\]")


def tw(s, font, size):
    return width(TOK.sub("000", s), font, size)


def wrap(s, font, size, w):
    lines, cur = [], ""
    for word in s.split():
        t = f"{cur} {word}" if cur else word
        if tw(t, font, size) > w and cur:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + [cur] if cur else lines


FS, LD = 10.5, 13.2
for k, r in rul.items():
    r["lines"] = wrap(smart(r["text"]), "T", FS, R - COL)
    r["mod_lines"] = wrap(smart(r["m"]["name"]), "H", 7.8, COL - L - 12)
    r["note_lines"] = wrap(smart(r.get("note", "")), "TI", 8.6, COL - L - 14)
    left = 12 + 9.4 * len(r["mod_lines"]) + (4 + 9.6 * len(r["note_lines"]) if r["note_lines"] else 0)
    r["h"] = max(LD * len(r["lines"]) + 13, left)
for s in scen:
    s["tl"] = wrap(smart(s["title"]), "C", 13.5, R - L - 74)
    s["fl"] = wrap(smart(s["facts"]), "T", FS, R - L)
    s["ol"] = wrap(smart(f"Drift as measured: {metres(s['cm'])}. Property of origin: {s['origin']}. Charter section {s['sec']}."), "H", 7.8, R - L)
    s["h"] = 16 + 17 * len(s["tl"]) + LD * len(s["fl"]) + 6 + 10 * len(s["ol"]) + 12
for d in divisions:
    d["il"] = wrap(smart(d["intro"]), "TI", 12, R - L - 30)
    d["h"] = 76 + 15.5 * len(d["il"]) + 14

PLATES = {  # full pages slipped in at the first page break after a ruling
    (36, 31): "blank", (54, 31): "opposite", (90, 31): "declaration", (107, 31): "interval", (143, 31): "blank2", (161, 31): "withdrawn", (179, 31): "tidy",
}


def paginate(tight, loose=0, until=0):
    """Rulings before position `until` get the loose gap, the rest the tight one."""
    pages, cur, y = [], [], TOP
    waiting = []

    def flush():
        nonlocal cur, y
        pages.append(("body", cur, y))
        for w in waiting:
            pages.append(("plate", w, 0))
        waiting.clear()
        cur, y = [], TOP

    for i, key in enumerate(order):
        s, m = key
        gap = loose if i < until else tight
        need = rul[key]["h"] + gap
        S = scen[s - 1]
        head = []
        if m == 1:
            if S["n"] == divisions[S["div"] - 1]["first"]:
                head.append(("div", divisions[S["div"] - 1]))
            head.append(("scen", S))
        block = sum(h[1]["h"] for h in head) + need
        if y - block < BOT - gap:
            flush()
        for h in head:
            cur.append((h[0], h[1], y))
            y -= h[1]["h"]
        cur.append(("rul", key, y))
        y -= need
        if key in PLATES:
            waiting.append(PLATES[key])
    flush()
    return pages


FRONT, BACK = 11, 10
want = TOTAL - FRONT - BACK
lo, hi = 0.0, 60.0
for _ in range(40):
    g = (lo + hi) / 2
    if len(paginate(g)) > want:
        hi = g
    else:
        lo = g
# The count can jump past the target in one step, so the last few pages are won ruling by ruling.
a, b = 0, len(order)
while b - a > 1:
    mid = (a + b) // 2
    if len(paginate(lo, lo + 1, mid)) > want:
        b = mid
    else:
        a = mid
body = next(x for x in (paginate(lo, lo + 1, a + i) for i in range(-400, 400) if a + i >= 0) if len(x) == want)
print(f"gap {lo:.2f}, body pages {len(body)}")

pageno, scenpage, divpage, platepage = {}, {}, {}, {}
for i, (kind, items, _) in enumerate(body):
    pg = FRONT + 1 + i
    if kind == "plate":
        platepage[items] = pg
        continue
    for t, x, y in items:
        if t == "rul":
            pageno[x] = pg
        elif t == "scen":
            scenpage[x["n"]] = pg
        else:
            divpage[divisions.index(x) + 1] = pg
BACK1 = FRONT + len(body) + 1
named = dict(scen95=scenpage[95], malicious=BACK1, tables=BACK1 + 3, index=BACK1 + 5, errata=BACK1 + 8, last=TOTAL, modifiers=6, table1=5, contents=3,
             **{"plate_" + k: v for k, v in platepage.items()})


def res(m):
    if m[3]:
        return str(named[m[3]])
    return str(pageno[int(m[1]), int(m[2])])


pages = []


def new(range_=""):
    p = pdf.Page()
    pages.append(p)
    n = len(pages)
    p.text(L, 760, smart("Lunar Residential Charter of 1973, Volume IV"), "H", 7.5, GREY)
    p.text(306 - width("Appendix Q", "HB", 7.5) / 2, 760, "Appendix Q", "HB", 7.5, GREEN)
    if range_:
        p.text(R - width(range_, "H", 7.5), 760, range_, "H", 7.5, GREY)
    p.line(L, 753, R, 753, GREEN, 0.7)
    p.line(L, 44, R, 44, (0.75, 0.75, 0.72), 0.5)
    p.text(L, 32, PARODY, "HB", 7.5, RED)
    t = f"Page {n} of {TOTAL}"
    p.text(R - width(t, "H", 7.5), 32, t, "H", 7.5, GREY)
    return p


def put(p, x, y, line, font, size, color=INK):
    """Draws a line, resolving page tokens and linking them."""
    out, pos = "", 0
    for m in TOK.finditer(line):
        out += line[pos:m.start()]
        t = res(m)
        x0 = x + width(out, font, size)
        p.link(x0 - 1, y - 2, width(t, font, size) + 2, size + 1, int(t))
        out += t
        pos = m.end()
    p.text(x, y, out + line[pos:], font, size, color)


def para(p, y, s, font="T", size=10.5, lead=13.6, x=L, w=R - L, color=INK, after=7):
    for ln in wrap(smart(s), font, size, w):
        put(p, x, y, ln, font, size, color)
        y -= lead
    return y - after


def head(p, y, s, size=17, color=GREEN, after=10):
    for ln in wrap(smart(s), "C", size, R - L):
        p.text(L, y, ln, "C", size, color)
        y -= size * 1.25
    return y - after


def items(p, y, rows, label=lambda i: f"{i}.", ind=24, **kw):
    for i, s in enumerate(rows, 1):
        p.text(L, y, label(i), "HB", 8.5, GREEN)
        y = para(p, y, s, x=L + ind, w=R - L - ind, **kw)
    return y


def centre(p, y, s, font="T", size=11, color=INK):
    s = smart(s)
    put(p, 306 - tw(s, font, size) / 2, y, s, font, size, color)


# ---- front matter ----
p = new()  # 1 cover
p.circle(306, 622, 46, GREEN)
p.circle(324, 630, 38, (1, 1, 1))
for a, b in ((-34, 34), (34, -34)):
    p.line(306 + a, 582, 306 + b, 655, (0.45, 0.33, 0.15), 3)
    p.line(306 + b * 1.0, 655, 306 + b * 1.28, 675, (0.8, 0.66, 0.3), 9)
centre(p, 536, "MOON HOMEOWNERS ASSOCIATION", "HB", 10, GREEN)
centre(p, 522, "Order. Albedo. Compliance.", "TI", 11, GREY)
centre(p, 470, "The Dust Drift", "C", 31, INK)
centre(p, 432, "Liability Matrix", "C", 31, INK)
centre(p, 398, "Appendix Q to the Lunar Residential Charter of 1973, Rev. 7", "T", 13)
centre(p, 381, "being the whole of Volume IV", "TI", 12)
centre(p, 322, "214 scenarios. 31 meteorological modifiers. 6,634 rulings.", "HB", 10, INK)
centre(p, 306, "One section on malicious drift, which the Board does not discuss.", "H", 9, GREY)
centre(p, 236, "This volume is required reading (section 8.4.2).", "T", 11)
centre(p, 221, "Residents are advised to keep their dust contained, or to begin now.", "T", 11)
centre(p, 120, PARODY, "HB", 10.5, RED)
centre(p, 105, "The Moon has no homeowners association. It is quite dusty.", "H", 8.5, GREY)

p = new()  # 2
y = head(p, 712, "Notice to the reader")
for s in [
    "Section 3.2.3 of the Charter states that Appendix Q is 847 pages long. Residents have from time to time expressed the view that it is not, that nobody has ever seen it, and that the figure was chosen to discourage. The Board has now had it bound.",
    "The figure was indeed chosen to discourage. The pages are, however, all here. They are numbered, at the foot, so that those who doubt it may check, and they should be checked in order.",
    "The volume states what happens when regolith goes from one property to another. There are 214 ways in which this may come about and 31 conditions in which it may do so. Each is considered with each. No two of the 6,634 rulings are the same, although a good many of them have the same resident in mind.",
    "The Moon has no weather. The Board is aware of this. As with sound (section 4.1.1), the Board considers it irrelevant. The modifiers apply regardless.",
    "Drift between scenarios is not permitted.",
    "Residents who find their own lot described in these pages are asked not to write in to say so. The Board knew when it wrote it.",
]:
    y = para(p, y, s, size=11.5, lead=15.5, after=10)
y = para(p, y - 6, "Issued by the Lunar Residential Authority for the Moon Homeowners Association. Countersigned:", "TI", 11, 15)
for s in ["Eugenia B. Holloway-Crater, Chairperson (twice)", "T. Aldrinsworth III, Deputy Director of Surface Standards", "Keeper of the Dust Drift Ledger: [Position Vacant — Intent Endorsed]"]:
    y = para(p, y, s, "T", 11, 15, after=1)
y = para(p, y - 14, "The office of the Keeper would ordinarily have had charge of this volume. It has been kept, in the meantime, on the Keeper's chair.", "TI", 11, 15)

p = new()  # 3 contents
y = head(p, 712, "Contents")


def row(y, a, b, pg, bold=False):
    f = "TB" if bold else "T"
    p.text(L, y, a, "HB", 8.5, GREEN)
    p.text(L + 72, y, smart(b), f, 11)
    x0 = L + 72 + width(smart(b), f, 11) + 5
    t = str(pg)
    x1 = R - width(t, "T", 11)
    n = int((x1 - 5 - x0) // width(" .", "T", 11))
    if n > 0:
        p.text(x1 - 4 - n * width(" .", "T", 11), y, " ." * n, "T", 11, (0.65, 0.65, 0.63))
    p.text(x1, y, t, "T", 11)
    p.link(L, y - 3, R - L, 14, pg)
    return y - 17


y = row(y, "", "Notice to the reader", 2)
y = row(y, "", "The Dust Trajectory Analysis protocol", 4)
y = row(y, "TABLE 1", "Tiers and fines", 5)
y = row(y, "TABLE 2", "The 31 meteorological modifiers", 6)
y = row(y, "", "Reading a ruling, with an example", 10)
y -= 6
for i, d in enumerate(divisions, 1):
    y = row(y, f"DIVISION {i}", f"{d['title']} ({d['first']} to {divisions[i]['first'] - 1 if i < 12 else 214})", divpage[i])
y = row(y, "DIVISION 13", "Malicious Drift", named["malicious"])
y -= 6
y = row(y, "TABLE 3", "Outcomes by division", named["tables"])
y = row(y, "TABLE 4", "Outcomes by modifier", named["tables"] + 1)
y = row(y, "", "Index of scenarios", named["index"])
y = row(y, "", "Errata", named["errata"])
y = row(y, "", "The last page", TOTAL)
y = para(p, y - 14, "Two pages of this volume have been left blank on purpose. A third was left blank by accident and has had a sentence put on it to make it look deliberate.", "TI", 11, 15)

p = new()  # 4 protocol
y = head(p, 712, "The Dust Trajectory Analysis protocol")
y = para(p, y, "Referred to in section 3.2.3 and used wherever the origin of a drift is disputed, which is wherever there is a drift.")
y = items(p, y, [
    "Find the boundary marker. If it cannot be found, stop. There is a scenario for that (Scenario 95, page [[scen95]]).",
    "Stand at the marker with the property of origin behind you. The occupant will be behind you as well. Do not turn round.",
    "Measure from the marker to the furthest regolith that has crossed, along the ground, in metres, to the nearest centimetre. \"Loads\" is not a distance (section 6.7.1).",
    "Establish the scenario. Where more than one applies, use the one that the resident does not mention. Where none applies, use Scenario 214.",
    "Establish the modifier. There is one modifier to a ruling. Where conditions were perfectly calm, use Modifier 29. Conditions were perfectly calm.",
    "Apply the modifier to the distance as shown in Table 2, rounding half a centimetre upward. A modifier modifies. Where there is no drift it has nothing to modify, and the distance stays at nil.",
    "Compare the result with Table 1. This is the tier. It is found by distance alone. Tone, remorse and soup are not distances.",
    "Assign liability to the property of origin (section 3.2.3). Where the origin is disputed, trace the regolith. There is no air to steer it or to hold it up, so each grain leaves on a curve, follows the curve, and lands. In principle the path of every grain can be worked out backward. In practice there is usually a broom at the other end.",
    "Read the ruling. It has already been written. Residents sometimes find this unsettling.",
    "If the ruling is not acceptable, return to step 4 and choose a different scenario. The distance will be the same.",
    "Thank everybody.",
], after=5)

p = new()  # 5 Table 1
y = head(p, 712, "Table 1: Tiers and fines")
y = para(p, y, "Distances are from section 3.2.2 and fines from the Schedule in section 6.2. Nothing in this Appendix alters either of them. Drift is measured within a single lunar day.")


def table(p, y, cols, rows, size=9.5, lead=15, headfill=GREEN):
    """cols: (heading, x, align, wrap width)."""
    p.rect(L, y - 5, R - L, 17, headfill)
    for h, x, a, w in cols:
        p.text(x if a == "l" else x - width(h, "HB", 8), y, h, "HB", 8, (1, 1, 1))
    y -= 20
    for rw in rows:
        cells = [wrap(smart(str(c)), "T", size, w) for c, (h, x, a, w) in zip(rw, cols)]
        n = max(map(len, cells))
        for c, (h, x, a, w) in zip(cells, cols):
            for i, ln in enumerate(c):
                put(p, x if a == "l" else x - tw(ln, "T", size), y - i * (size + 2), ln, "T", size)
        y -= (n - 1) * (size + 2) + lead
        p.line(L, y + lead - size * 0.45 - 1.5, R, y + lead - size * 0.45 - 1.5, (0.85, 0.85, 0.82), 0.4)
    return y


y = table(p, y - 4, [("Assessed distance", L + 6, "l", 130), ("Result", 190, "l", 130), ("Fine", 330, "l", 50), ("With", 390, "l", 165)], [
    ("Up to and including 0.30 metres", "Within tolerance. No violation.", "None", "Nothing, or a look."),
    ("Over 0.30, up to 1 metre", "Tier 1", "20 OC", "A letter."),
    ("Over 1 metre, up to 3 metres", "Tier 2", "60 OC", "A longer letter."),
    ("Over 3 metres", "Tier 3: a Dust Event", "200 OC", "Mandatory remediation, and what residents informally call a very bad situation."),
])
y = para(p, y - 16, "OC are Oxygen Credits. The Board reserves the right to apply a discretionary uplift for repeated violations, for aggravated circumstances, or for a general attitude problem (section 6.2). No uplift is included in the rulings, which assume a resident of ordinary attitude.")
y = para(p, y, "A second offence is charged at the Tier 2 rate whatever its distance (section 6.2). The rulings are for first offences. The Board admires the optimism of this and has left it in.")
y = head(p, y - 8, "The threshold", 13)
y = para(p, y, "The threshold is 0.30 metres and not 0.31. The Board is often asked why. In 1973 it was the length of the ruler.")
y = head(p, y - 8, "Pleas", 13)
y = para(p, y, "Pleas made by residents are recorded in the rulings because the Charter does not say that they must not be. They have no effect on the distance. A reader looking for one that worked should allow a full afternoon, and should then look at Scenario 203.")

for block in (mods[:9], mods[9:18], mods[18:26], mods[26:]):  # 6-9 Table 2
    p = new()
    y = 712
    if block[0]["n"] == 1:
        y = head(p, y, "Table 2: The 31 meteorological modifiers")
        y = para(p, y, "\"Nil\" means that the modifier has been considered, that it does not alter the distance, and that the resident was told so.")
    else:
        y = para(p, y, "Table 2, continued.", "TI", 10.5, after=8)
    for m in block:
        p.text(L, y, str(m["n"]), "HB", 15, GREEN)
        p.text(L + 34, y, smart(m["name"]), "C", 12.5, INK)
        e = {"nil": "Nil", "half": "÷ 2", "x2": "× 2", "x1.5": "× 1.5"}.get(m["op"]) or f"{'+' if m['op'][0] == '+' else '–'} 0.{m['op'][1:].zfill(2)} m"
        p.text(R - width(e, "HB", 10), y, e, "HB", 10, RED if m["op"] != "nil" else GREY)
        y = para(p, y - 16, m["desc"], x=L + 34, w=400, size=11, lead=14)
        y -= 10
    if block[-1]["n"] == 31:
        y = para(p, y - 10, "Residents have proposed further modifiers. \"Drizzle\" was rejected as a kind of rain. \"Bad luck\" was rejected as a kind of resident. \"Autumn\" is with a committee.", "TI", 11, 15)

p = new()  # 10 example
y = head(p, 712, "Reading a ruling, with an example")
y = para(p, y, "Rulings are numbered by scenario and then by modifier. Ruling 19.23 is Scenario 19 (Rover, Only Passing) under Modifier 23 (Passing Rover). It is on page [[19.23]], and it is as follows.")
EX = (p, y - 6)
y -= 96
y = items(p, y, [
    "The large number is the ruling. It should be quoted in all correspondence and never in conversation.",
    "Beneath it is the modifier. A note beneath that, in italics, is a marginal note. Marginal notes have no legal standing. Several are by the typesetter, a contracted professional based on Earth (section 6.4.2), who was asked for corrections.",
    "The text gives the Board's reasoning. It may be skipped by those who only wish to know the result, and the Board will know that it was.",
    "The last line shows the distance measured, the modifier, the distance assessed, the tier, the fine, and the property liable. This is the ruling. Everything above it is manners.",
    "The numbers at the top right of each page show the first and last rulings on it, as in a dictionary, or a prison.",
    "Where a ruling refers to another by page, the page is correct. The Board has checked every one of them, there being little else on.",
], after=5)
y = para(p, y - 6, "Exceptions. In a very small number of rulings the liability or the fine departs from the ordinary rule. They are not listed anywhere. The Board would prefer not to encourage hope in general.", "TI", 11, 15)

p = new()  # 11
y = head(p, 712, "Before proceeding")
for s in ["The rulings begin overleaf and continue for some time.",
          "The reader is advised to sit down, to have a drink to hand, and to let somebody know where they are.",
          "At one ruling a minute, without pauses, the volume takes 110 hours and 34 minutes to read. This is less than a third of a lunar night. The Board mentions it because residents often say that there is nothing to do.",
          "Reading aloud is permitted at any hour, since it cannot be heard (section 4.1.1), and is subject to the Noise Ordinance, since that makes no difference (also section 4.1.1)."]:
    y = para(p, y, s, size=12.5, lead=17, after=12)
assert len(pages) == FRONT

# ---- body ----
NAMES = {}


def draw_ruling(p, k, y):
    r = rul[k]
    p.text(L, y - 10, f"{k[0]}.{k[1]}", "HB", 11, GREEN)
    yy = y - 21
    for ln in r["mod_lines"]:
        p.text(L, yy, ln, "H", 7.8, GREY)
        yy -= 9.4
    yy -= 3
    for ln in r["note_lines"]:
        put(p, L, yy, ln, "TI", 8.6, RED)
        yy -= 9.6
    yy = y - 10
    for ln in r["lines"]:
        put(p, COL, yy, ln, "T", FS)
        yy -= LD
    op = r["m"]["op"]
    d = r["d"] - r["b"]
    if op == "nil" or d == 0:
        calc = f"{m2(r['d'])} m"
    elif op in ("x2", "x1.5", "half"):
        calc = f"{m2(r['b'])} m {dict(half='÷ 2', x2='× 2').get(op, '× 1.5')} = {m2(r['d'])} m"
    else:
        calc = f"{m2(r['b'])} m {'+' if d > 0 else '–'} {m2(abs(d))} m = {m2(r['d'])} m"
    t = r["t"]
    if t == 0:
        rest = "   Within tolerance   No fine"
    else:
        rest = f"   {'Tier 3, Dust Event' if t == 3 else f'Tier {t}'}   {r.get('fine') or f'{FINE[t]} OC'}   "
    r["calc"], r["result"] = calc, rest.strip()
    p.text(COL, yy - 0.5, calc + rest, "HB", 7.6, TIERC[t])
    if t:
        x = COL + width(calc + rest, "HB", 7.6)
        s = smart("Liable: " + r.get("liable", r["s"]["origin"]))
        p.text(x, yy - 0.5, s, "H", 7.6, GREY)
        assert x + width(s, "H", 7.6) < R + 4, (k, s)


def plate(p, name):
    if name in ("blank", "blank2"):
        centre(p, 400, "This page has been left blank on purpose.", "TI", 12, GREY)
    elif name == "opposite":
        centre(p, 412, f"The purpose of page {platepage['blank']} was to be blank.", "TI", 12, GREY)
        centre(p, 396, "This page has been used to explain it, and so cannot be.", "TI", 12, GREY)
    elif name == "withdrawn":
        centre(p, 412, "This page replaces an earlier page, which said the opposite.", "TI", 12, GREY)
        centre(p, 396, "Residents who relied on the earlier page should not have.", "TI", 12, GREY)
    elif name == "tidy":
        centre(p, 412, "A margin has been left around this sentence for the use of tidy people.", "TI", 12, GREY)
    elif name == "interval":
        centre(p, 470, "Interval", "C", 28, GREEN)
        for i, s in enumerate(["The reader may stand up. The interval lasts for as long as this page.",
                               "Refreshments are tepid. The swimming pool is not available.", "",
                               "Residents are asked to use the interval to look at their own boundary",
                               "and to return to their seats without disturbing it."]):
            centre(p, 430 - 17 * i, s, "T", 12)
    elif name == "declaration":
        y = head(p, 640, "Reader's declaration")
        y = para(p, y, "To be completed by any resident who has reached this page by reading, and by any resident who has not.", size=11.5, lead=15)
        for s in ["I have read every page before this one.", "I have read the page numbers.", "I opened the volume here and am as surprised as the Board.",
                  "I am looking for my own lot.", "I am looking for my neighbour's lot.", "I was told that there is a romance. (There is. It is in Division 10.)"]:
            p.line(L, y + 8, L + 9, y + 8, INK, 0.8); p.line(L, y - 1, L + 9, y - 1, INK, 0.8)
            p.line(L, y - 1, L, y + 8, INK, 0.8); p.line(L + 9, y - 1, L + 9, y + 8, INK, 0.8)
            y = para(p, y, s, x=L + 20, size=11.5, lead=15, after=9)
        y = para(p, y - 14, "The declaration is not to be sent anywhere. It should be made facing the marker.", "TI", 11.5, 15)


for kind, its, _ in body:
    if kind == "plate":
        plate(new(), its)
        continue
    ks = [x for t, x, _ in its if t == "rul"]
    p = new(f"{ks[0][0]}.{ks[0][1]} to {ks[-1][0]}.{ks[-1][1]}")
    # share out what is left at the foot of the page
    lastk, lasty = its[-1][1], its[-1][2]
    slack = lasty - rul[lastk]["h"] - BOT
    n = len(its) - 1
    extra = max(0, min(slack / n, 9)) if n else 0
    for i, (t, x, y) in enumerate(its):
        y -= i * extra
        if t == "rul":
            draw_ruling(p, x, y)
        elif t == "scen":
            p.line(L, y - 2, R, y - 2, GREEN, 0.9)
            yy = y - 19
            p.text(L, yy, f"SCENARIO {x['n']}", "HB", 8.5, GREEN)
            for ln in x["tl"]:
                p.text(L + 74, yy, ln, "C", 13.5, INK)
                yy -= 17
            yy -= 1
            for ln in x["fl"]:
                p.text(L, yy, ln, "T", FS)
                yy -= LD
            yy -= 2
            for ln in x["ol"]:
                p.text(L, yy, ln, "H", 7.8, GREY)
                yy -= 10
        else:
            i_ = divisions.index(x) + 1
            p.rect(L, y - 46, R - L, 42, GREEN)
            p.text(L + 12, y - 19, f"DIVISION {i_}", "HB", 8, (1, 1, 1))
            p.text(L + 12, y - 36, smart(x["title"]), "C", 15, (1, 1, 1))
            yy = y - 66
            for ln in x["il"]:
                p.text(L + 12, yy, ln, "TI", 12)
                yy -= 15.5
draw_ruling(EX[0], (19, 23), EX[1])
assert len(pages) == BACK1 - 1

# ---- Division 13 ----
def bars(p, y, s, size=11.5, lead=16, under=None):
    """{n} in the text is a black bar n points wide. It covers nothing. What it is hiding was never written down."""
    x = L
    for w in smart(s).split():
        m = re.fullmatch(r"“?\{(\d+)\}(.*)", w)
        ww = int(m[1]) if m else width(w, "T", size)
        if x + ww > R:
            x, y = L, y - lead
        if m:
            if w[0] == "“":
                p.text(x, y, "“", "T", size)
                x += width("“", "T", size)
            p.rect(x, y - 2.5, ww, size, (0, 0, 0))
            lab = under or "[redacted]"
            p.text(x + 1, y, lab, "H", min(6, (ww - 2) / max(width(lab, "H", 1), 0.1)), (0, 0, 0))
            if m[2]:
                p.text(x + ww, y, m[2], "T", size)
                ww += width(m[2], "T", size)
        else:
            p.text(x, y, w, "T", size)
        x += ww + width(" ", "T", size)
    return y - lead - 9


p = new("Division 13")
p.rect(L, 690, R - L, 42, GREEN)
p.text(L + 12, 717, "DIVISION 13", "HB", 8, (1, 1, 1))
p.text(L + 12, 700, "Malicious Drift", "C", 15, (1, 1, 1))
y = para(p, 668, "Malicious drift is drift that somebody meant. The provisions of this Division have been used in only one case, which the Board does not discuss. It is set out here in full, so that the Board need not be asked about it.", "TI", 12, 15.5, after=14)
y = head(p, y, "13.1 Definition", 13, after=4)
y = para(p, y, "Drift is malicious where the regolith was moved on purpose, by a resident who knew where the boundary was, in the direction of someone in particular. All three must be shown. Any two of them together describe an ordinary weekend.", size=11.5, lead=15)
y = head(p, y - 4, "13.2 Standard of proof", 13, after=4)
y = para(p, y, "The Board must be sure. In every other Division it need only be the Board.", size=11.5, lead=15)
y = head(p, y - 4, "13.3 What is not malice", 13, after=4)
y = para(p, y, "The following have been considered and are not malicious: haste; poor eyesight; a large rover; enthusiasm; a wedding; sweeping in a marked manner; sweeping while making eye contact (this was close); and humming.", size=11.5, lead=15)
y = head(p, y - 4, "13.4 The modifiers", 13, after=4)
y = para(p, y, "The 31 modifiers do not apply to malicious drift. Weather has never meant anything by it.", size=11.5, lead=15)
y = head(p, y - 4, "13.5 The case", 13, after=4)
y = para(p, y, "The record of the case begins on the next page. Names, lots, dates, distances, the instrument, the motive and the punctuation have been removed. Residents holding the page to the light will see the other side of it.", size=11.5, lead=15)

p = new("Division 13")
y = head(p, 712, "The case")
for s in ["On {74} {40} the {110} of {62} was observed by {130} to be {58}, and not for the first time.",
          "The {90} was {44} metres. It was also {86}. The Assessor wrote \"{150}\" and then sat down.",
          "Asked whether it had been deliberate, {80} replied \"{36}\".",
          "The Board then heard from {96}, from {120}, from {54} (again), and from a {68}, which had been brought in on a trolley.",
          "{200} {180} {90} {240} {130} {70} {160} {210} {44} {120} {260} {150} the {88} {190} {230} {60} {140} and a spoon.",
          "{120} {260} {90} {170} {200} {110} {240} {66} {150} {180} {100} {220} {130}",
          "In all its years the Board had never {170} {98}, and it hopes never to {52} one again."]:
    y = bars(p, y, s)
y = bars(p, y, "The sentence that follows was agreed by every member and has been left in: The Board was very surprised.")
y = bars(p, y, "{300} {180} {240} {240} {410} {70} {160} {300}", under="[The Board has recorded that this was selected.]")

p = new("Division 13")
y = head(p, 712, "Findings")
y = bars(p, y, "1. That there was {84} and that it was {60}.")
y = bars(p, y, "2. That {110} knew.")
y = bars(p, y, "3. That the {140} should be returned to {74}, washed.")
y = bars(p, y, "4. That this Division was necessary after all, there having been some doubt.")
y = head(p, y - 6, "Penalty", 13, after=4)
y = bars(p, y, "{240}, for a period of {60}, and never again on a {52}.")
y = head(p, y - 6, "Costs", 13, after=4)
y = bars(p, y, "The spoon was returned.")
y = head(p, y - 6, "Publication", 13, after=4)
y = para(p, y, "This record is published under section 8.4, which requires the volume to exist, and is withheld under section 5.2.1, which allows the Board to decline to explain it. The Board has met both obligations on the same three pages.", size=11.5, lead=15)
y = para(p, y, "The position held at the time by any person mentioned in this Division is not to be inferred from the size of the bar. Two of the bars are for show.", size=11.5, lead=15)
y = para(p, y, "There has not been a second case. Residents are thanked for this.", size=11.5, lead=15)

# ---- Tables 3 and 4 ----
def outcomes(sel):
    c = Counter(r["t"] for k, r in rul.items() if sel(k, r))
    return [c[0], c[1], c[2], c[3], sum(c.values()), sum(FINE[t] * n for t, n in c.items())]


tcols = [("Rulings", 0), ("Within", 0), ("Tier 1", 0), ("Tier 2", 0), ("Tier 3", 0), ("Fines (OC)", 0)]
xs = [326, 368, 410, 452, 494, 552]


def outcome_table(p, y, label, rows):
    cols = [(label, L + 6, "l", 240)] + [(h, x, "r", 60) for (h, _), x in zip(tcols, xs)]
    fmt = [(a, f"{o[4]:,}", f"{o[0]:,}", f"{o[1]:,}", f"{o[2]:,}", f"{o[3]:,}", f"{o[5]:,}") for a, o in rows]
    return table(p, y, cols, fmt, 9.5, 14.6 if len(rows) > 20 else 19)


allo = outcomes(lambda k, r: True)
p = new("Tables")
y = head(p, 712, "Table 3: Outcomes by division")
t3 = [(f"{i}. {d['title']}", outcomes(lambda k, r, i=i: r["s"]["div"] == i)) for i, d in enumerate(divisions, 1)]
y = outcome_table(p, y - 4, "Division", t3 + [("All divisions", allo)])
low = min(t3, key=lambda x: x[1][5] / x[1][4])
high = max(t3, key=lambda x: x[1][5] / x[1][4])
ratio = allo[5] / 200
y = para(p, y - 12, f"If every ruling in this volume were to be applied once, the fines would come to {allo[5]:,} oxygen credits, which is the annual dues of {allo[5] // 200:,} residents. The Treasurer has asked for this sentence to be read slowly. Two fines are included at their usual amount although they were not in the end collected in the usual way.")
y = para(p, y, f"The gentlest division, by average fine, is Division {low[0].split('.')[0]}, and the harshest is Division {high[0].split('.')[0]}. Division 13 is not included. There was one ruling and it was {chr(0x2014)} the Board does not discuss it.")
p = new("Tables")
y = head(p, 712, "Table 4: Outcomes by modifier", after=4)
t4 = [(f"{m['n']}. {m['name']}", outcomes(lambda k, r, m=m: r["m"] is m)) for m in mods]
y = outcome_table(p, y, "Modifier", t4 + [("All modifiers", allo)])
nils = sum(m["op"] == "nil" for m in mods)
y = para(p, y - 6, f"{nils} of the 31 modifiers have the same row, because there is no weather. The Board draws no conclusion from this and has printed them all.", "TI", 10.5)

# ---- index: 214 entries over 3 pages, 2 columns ----
idx = sorted(scen, key=lambda s: re.sub(r"^The ", "", s["title"]).lower())
per = 36
for pg in range(3):
    p = new("Index")
    y0 = head(p, 712, "Index of scenarios" if pg == 0 else "Index of scenarios, continued", 15)
    if pg == 0:
        y0 = para(p, y0, "In alphabetical order, ignoring \"The\", and ignoring any objection.", "TI", 10.5)
    for c in range(2):
        x = L + c * 258
        y = y0
        for s in idx[(pg * 2 + c) * per:(pg * 2 + c + 1) * per]:
            t = re.sub(r"^The (.*)", r"\1, The", s["title"])
            t = smart(t)
            size = 9.6
            while width(t, "T", size) > 196:
                size -= 0.2
            p.text(x, y, t, "T", size)
            a = f"{s['n']}"
            p.text(x + 216 - width(a, "HB", 8), y, a, "HB", 8, GREEN)
            b = str(scenpage[s["n"]])
            p.text(x + 246 - width(b, "T", 9.6), y, b, "T", 9.6)
            p.link(x, y - 3, 246, 14, scenpage[s["n"]])
            y -= 16.4
assert per * 6 >= 214

p = new("Errata")
y = head(p, 712, "Errata")
y = para(p, y, "The following errors were found after printing, and it was too late to correct them, although not too late to add a page.")
y = items(p, y, [
    "Page [[contents]]. For \"The last page\" read \"The last page (see page 847)\".",
    "Page [[plate_blank]]. This page is said to have been left blank on purpose. It says so, and is therefore not blank.",
    "Page [[52.28]], margin. The typesetter's question should not have been printed. The answer is yes.",
    "Page [[88.19]]. For \"page [[23.7]]\" read \"page [[23.7]]\". The Board has checked, and it does.",
    "Page [[126.31]]. The two readers wish it to be known that they are now engaged in other activities.",
    "Page [[199.1]], margin. For \"kite\" read \"kite\". The Board had assumed that this was a mistake and has had it explained.",
    "Page [[203.29]]. For \"remitted\" some copies read \"admitted\". Both are true.",
    "Throughout. For \"wind\" read nothing.",
    "This page. For \"errors\" in the first line read \"features\".",
], after=8)
y = head(p, y - 8, "Errata to the errata", 13)
y = para(p, y, "Item 9 above is withdrawn. For \"features\" read \"errors\".")

p = new()  # 847
centre(p, 560, "Page 847", "C", 30, GREEN)
for i, s in enumerate(["The Charter said that there would be 847 pages. This is the last of them.", "",
                       "The Board did not expect to see anyone here and has not prepared anything.", "",
                       "Residents who arrived by reading are in Good Standing, subject to section 2.5.",
                       "Residents who arrived by scrolling are residents, and the Board has met them before.", "",
                       "The volume should now be closed, dusted, and put back where it was found,",
                       "with none of it over the line."]):
    centre(p, 505 - 18 * i, s, "T", 12.5)
centre(p, 300, "END OF APPENDIX Q", "HB", 9, GREEN)
centre(p, 283, "Volume V begins below this one, and goes down.", "TI", 11.5, GREY)
centre(p, 200, "Keeper of the Dust Drift Ledger: [Position Vacant — Intent Endorsed]", "T", 11)
assert len(pages) == TOTAL, len(pages)

outline = [("Notice to the reader", 2, []), ("Contents", 3, []), ("The Dust Trajectory Analysis protocol", 4, []), ("Table 1: Tiers and fines", 5, []), ("Table 2: The 31 modifiers", 6, []), ("Reading a ruling", 10, [])]
for i, d in enumerate(divisions, 1):
    outline.append((f"{i}. {smart(d['title'])}", divpage[i], [(f"{s['n']}. {smart(s['title'])}", scenpage[s['n']], []) for s in scen if s["div"] == i]))
outline += [("13. Malicious Drift", named["malicious"], []), ("Tables 3 and 4", named["tables"], []), ("Index of scenarios", named["index"], []), ("Errata", named["errata"], []), ("Page 847", 847, [])]
size = pdf.write(OUT, pages, "Appendix Q: The Dust Drift Liability Matrix (parody)", PARODY, outline)
print(f"{len(pages)} pages, {len(rul)} rulings, {size / 1e6:.2f} MB, {len(refs)} cross-references, {len(RULINGS)} hand-written rulings, {len(NOTES)} margin notes")
if len(sys.argv) > 2:
    pathlib.Path(sys.argv[2]).write_text(json.dumps(dict(
        rulings=[dict(k=k, b=r["b"], d=r["d"], t=r["t"], op=r["m"]["op"], text=r["text"], page=pageno[k], calc=r["calc"], result=r["result"], title=r["s"]["title"],
                      origin=r["s"]["origin"], liable=r.get("liable"), fine=r.get("fine"), odd=r.get("odd", False)) for k, r in rul.items()],
        refs=refs, scenpage=scenpage, divpage=divpage, named=named, t3=t3, t4=t4, all=allo)))
