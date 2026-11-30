"""Validate generated report pages without modifying the FCAJ theme."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import tomllib

ROOT = Path(sys.argv[1]).resolve()
CONFIG = tomllib.loads(Path("config.toml").read_text(encoding="utf-8"))
BASE = CONFIG["baseURL"].rstrip("/") + "/"
PREFIX = urlsplit(BASE).path
HOST = urlsplit(BASE).netloc
errors = []
images = set()

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []
        self.logo = None
        self.languages = []
        self.in_language = False
        self.search = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select" and a.get("id") == "select-language":
            self.in_language = True
        if tag == "option" and self.in_language and a.get("value"):
            self.languages.append(a["value"])
        if tag == "a" and a.get("id") == "logo":
            self.logo = a.get("href")
        if tag == "input" and a.get("id") == "search-by":
            self.search = True
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append((tag, key, a[key]))
    def handle_endtag(self, tag):
        if tag == "select":
            self.in_language = False

def target(raw, current):
    if not raw or raw.startswith("#"):
        return None
    u = urlsplit(urljoin(current, raw))
    if u.scheme not in ("http", "https") or u.netloc != HOST:
        return None
    p = unquote(u.path)
    if not p.startswith(PREFIX):
        raise ValueError("URL escapes site base path: " + raw)
    return p[len(PREFIX):]

def exists(path):
    p = ROOT / path
    return p.is_file() or (p.is_dir() and (p / "index.html").is_file())

expected = {}
for f in sorted(Path("content").rglob("_index*.md")):
    if f.name not in ("_index.md", "_index.vi.md"):
        continue
    lang = "vi" if f.name.endswith(".vi.md") else "en"
    parts = f.parent.relative_to("content").parts
    slug = "/".join(p.lower() for p in parts)
    path = (("vi/" if lang == "vi" else "") + slug).rstrip("/")
    path = path + "/" if path else ""
    expected[path] = (lang, slug)
if not expected or sum(l == "en" for l, _ in expected.values()) != sum(l == "vi" for l, _ in expected.values()):
    errors.append("Unbalanced or missing language source pages")

for path, (lang, slug) in expected.items():
    f = ROOT / path / "index.html"
    if not f.is_file():
        errors.append("Missing rendered page: " + path)
        continue
    html = f.read_text(encoding="utf-8")
    parser = Page()
    parser.feed(html)
    current = urljoin(BASE, path)
    home = "vi/" if lang == "vi" else ""
    other = ("vi/" if lang == "en" else "") + slug
    other = other.rstrip("/") + "/" if other.rstrip("/") else ""
    try:
        if target(parser.logo, current) != home:
            errors.append(path + ": incorrect logo destination")
        if other not in [target(u, current) for u in parser.languages]:
            errors.append(path + ": missing translation destination")
        if not parser.search:
            errors.append(path + ": missing search input")
        m = re.search(r'var\s+baseurl\s*=\s*["\']([^"\']+)["\']', html)
        if not m or target(m.group(1), current) != home:
            errors.append(path + ": incorrect search base URL")
        for tag, key, raw in parser.refs:
            resolved = target(raw, current)
            if resolved is None:
                continue
            if not exists(resolved):
                errors.append(path + ": missing local " + key + " " + raw)
            if tag == "img" and key == "src":
                images.add(resolved)
    except ValueError as exc:
        errors.append(path + ": " + str(exc))

for lang, prefix in (("en", ""), ("vi", "vi/")):
    try:
        index = json.loads((ROOT / prefix / "index.json").read_text(encoding="utf-8"))
        indexed = {target(item["uri"], BASE) for item in index}
        wanted = {p for p, (l, _) in expected.items() if l == lang}
        missing = wanted - indexed
        if missing:
            errors.append(lang + " search index missing: " + ", ".join(sorted(missing)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(lang + " search index: " + str(exc))

print(f"Checked {len(expected)} report pages; {len(images)} unique local images referenced.")
if errors:
    print("\n".join(sorted(set(errors))))
    sys.exit(1)
print("PASS: bilingual page output, local links/assets, logo, language switch destinations, and search index.")
