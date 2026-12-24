"""Fail the build on broken internal links or retired content. Usage: check_site.py public"""
import pathlib, re, sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

root = pathlib.Path(sys.argv[1])
SITE = "moonhoa.com"
RETIRED = re.compile(r"\b20(69|88)\b")
problems = []


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value:
                self.ids.add(value)
            elif key in ("href", "src", "data-share", "content") and value:
                if key != "content" or value.startswith("https://" + SITE):
                    self.urls.append(value)


pages = {}
for path in root.rglob("*.html"):
    parser = Links()
    text = path.read_text(encoding="utf-8")
    parser.feed(text)
    pages[path] = parser
    if RETIRED.search(text):
        problems.append(f"{path}: mentions a retired year")

for path, parser in pages.items():
    for url in parser.urls:
        parts = urlsplit(url)
        if parts.scheme in ("mailto", "data") or (parts.netloc and parts.netloc != SITE):
            continue
        if not parts.path:
            target = path
        elif parts.path.startswith("/"):
            target = root / unquote(parts.path).lstrip("/")
        else:
            target = path.parent / unquote(parts.path)
        if target.is_dir():
            target /= "index.html"
        if not target.exists():
            problems.append(f"{path}: broken link {url}")
        elif parts.fragment and target in pages and parts.fragment not in pages[target].ids:
            problems.append(f"{path}: missing anchor {url}")

print("\n".join(problems) or f"OK: {len(pages)} pages checked")
sys.exit(1 if problems else 0)
