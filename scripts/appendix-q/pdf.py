"""A small PDF writer: standard fonts, one embedded TrueType font, links, bookmarks. No dependencies."""
import json, pathlib, re, zlib

HERE = pathlib.Path(__file__).parent
_m = json.loads((HERE / "metrics.json").read_text())
WIDTHS = _m["widths"]
BASE = {"T": "Times-Roman", "TB": "Times-Bold", "TI": "Times-Italic",
        "H": "Helvetica", "HB": "Helvetica-Bold", "HI": "Helvetica-Oblique"}


def smart(s):
    """Straight quotes to typographic ones."""
    s = re.sub(r'(^|[\s(\[—])"', r"\1“", s).replace('"', "”")
    s = re.sub(r"(^|[\s(\[“])'", r"\1‘", s)
    return s.replace("'", "’")


def width(s, font, size):
    w = WIDTHS[font]
    return sum(w[b] for b in s.encode("cp1252")) * size / 1000


def esc(s):
    return s.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def num(x):
    return ("%.2f" % x).rstrip("0").rstrip(".").encode()


def ustr(s):
    return b"<" + ("\ufeff" + s).encode("utf-16-be").hex().encode() + b">"


class Page:
    def __init__(self):
        self.ops, self.links = [], []
        self.state = (None, None)

    def text(self, x, y, s, font="T", size=10.5, color=None):
        color = color or (0.09, 0.13, 0.17)
        op = b""
        if self.state[0] != color:
            op += b" ".join(num(c) for c in color) + b" rg "
        op += b"BT /" + font.encode() + b" " + num(size) + b" Tf " + num(x) + b" " + num(y) + b" Td (" + esc(s) + b") Tj ET"
        self.state = (color, None)
        self.ops.append(op)

    def rect(self, x, y, w, h, color):
        self.ops.append(b" ".join(num(c) for c in color) + b" rg " + b" ".join(map(num, (x, y, w, h))) + b" re f")
        self.state = (color, None)

    def line(self, x1, y1, x2, y2, color=(0.7, 0.7, 0.68), w=0.5):
        self.ops.append(b" ".join(num(c) for c in color) + b" RG " + num(w) + b" w " + num(x1) + b" " + num(y1) + b" m " + num(x2) + b" " + num(y2) + b" l S")

    def circle(self, x, y, r, color, fill=True):
        k = 0.5523 * r
        c = b" ".join(num(v) for v in color)
        p = [(x + r, y), (x + r, y + k, x + k, y + r, x, y + r), (x - k, y + r, x - r, y + k, x - r, y),
             (x - r, y - k, x - k, y - r, x, y - r), (x + k, y - r, x + r, y - k, x + r, y)]
        s = b" ".join(map(num, p[0])) + b" m " + b" ".join(b" ".join(map(num, q)) + b" c" for q in p[1:])
        self.ops.append(c + (b" rg " if fill else b" RG 1.2 w ") + s + (b" f" if fill else b" S"))
        self.state = (None, None)

    def link(self, x, y, w, h, page):
        self.links.append((x, y, w, h, page))


def write(path, pages, title, subject, outline, size=(612, 792)):
    """outline: list of (title, page number, children)."""
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)

    def stream(data, extra=b""):
        z = zlib.compress(data, 9)
        return b"<<" + extra + b"/Filter/FlateDecode/Length " + str(len(z)).encode() + b">>stream\n" + z + b"\nendstream"

    catalog, tree, info = add(None), add(None), add(None)
    fonts = {}
    for key, name in BASE.items():
        fonts[key] = add(b"<</Type/Font/Subtype/Type1/BaseFont/" + name.encode() + b"/Encoding/WinAnsiEncoding>>")
    ttf = (HERE / "../../assets/fonts/LibreCaslonText.ttf").read_bytes()
    ff = add(stream(ttf, b"/Length1 " + str(len(ttf)).encode()))
    c = _m["caslon"]
    fd = add(b"<</Type/FontDescriptor/FontName/LibreCaslonText/Flags 32/FontBBox[%d %d %d %d]/ItalicAngle 0/Ascent %d/Descent %d/CapHeight 700/StemV 80/FontFile2 %d 0 R>>"
             % (*c["bbox"], c["ascent"], c["descent"], ff))
    fonts["C"] = add(b"<</Type/Font/Subtype/TrueType/BaseFont/LibreCaslonText/Encoding/WinAnsiEncoding/FirstChar 32/LastChar 255/Widths["
                     + b" ".join(str(w).encode() for w in WIDTHS["C"][32:]) + b"]/FontDescriptor %d 0 R>>" % fd)
    res = add(b"<</Font<<" + b"".join(b"/%s %d 0 R" % (k.encode(), v) for k, v in fonts.items()) + b">>>>")
    first = len(objs) + 1
    ids = [first + 2 * i for i in range(len(pages))]
    for i, p in enumerate(pages):
        annots = b""
        if p.links:
            annots = b"/Annots[" + b"".join(
                b"<</Type/Annot/Subtype/Link/Border[0 0 0]/Rect[" + b" ".join(map(num, (x, y, x + w, y + h))) + b"]/Dest[%d 0 R/Fit]>>" % ids[pg - 1]
                for x, y, w, h, pg in p.links) + b"]"
        add(b"<</Type/Page/Parent %d 0 R/MediaBox[0 0 %d %d]/Resources %d 0 R/Contents %d 0 R%s>>" % (tree, *size, res, ids[i] + 1, annots))
        add(stream(b"\n".join(p.ops)))

    def outlines(items, parent):
        got = [add(None) for _ in items]
        for i, (t, pg, kids) in enumerate(items):
            b = b"<</Title" + ustr(t) + b"/Parent %d 0 R/Dest[%d 0 R/Fit]" % (parent, ids[pg - 1])
            if i:
                b += b"/Prev %d 0 R" % got[i - 1]
            if i + 1 < len(items):
                b += b"/Next %d 0 R" % got[i + 1]
            if kids:
                k = outlines(kids, got[i])
                b += b"/First %d 0 R/Last %d 0 R/Count -%d" % (k[0], k[-1], len(k))
            objs[got[i] - 1] = b + b">>"
        return got

    root = add(None)
    top = outlines(outline, root)
    objs[root - 1] = b"<</Type/Outlines/First %d 0 R/Last %d 0 R/Count %d>>" % (top[0], top[-1], len(top))
    objs[catalog - 1] = b"<</Type/Catalog/Pages %d 0 R/Outlines %d 0 R/PageMode/UseNone/Lang(en-GB)/ViewerPreferences<</DisplayDocTitle true>>>>" % (tree, root)
    objs[tree - 1] = b"<</Type/Pages/Count %d/Kids[" % len(pages) + b" ".join(b"%d 0 R" % i for i in ids) + b"]>>"
    objs[info - 1] = b"<</Title" + ustr(title) + b"/Subject" + ustr(subject) + b"/Author" + ustr("Moon Homeowners Association (parody)") + b"/CreationDate(D:20261224000000Z)>>"
    out, offs = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<</Size %d/Root %d 0 R/Info %d 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, catalog, info, xref)
    pathlib.Path(path).write_bytes(out)
    return len(out)
