#!/usr/bin/env python3
"""Validate the static documentation offline; no network access needed."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import json, re
ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
BASE = "https://niubideren111.github.io/fishing-game-source/"
PREFIX = "/fishing-game-source/"
LANGS = {"zh-CN": "", "zh-Hant": "zh-tw/", "en": "en/"}
PAGES = ("", "features.html", "architecture.html", "deployment.html", "faq.html")
expected = {BASE+p+s for p in LANGS.values() for s in PAGES}
errors = []
def check(ok, message):
    if not ok: errors.append(message)
def resolve(path):
    rel = path[len(PREFIX):] if path.startswith(PREFIX) else path
    return DOCS / (rel + "index.html" if not rel or rel.endswith("/") else rel)
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags=[]; self.json=[]; self.in_json=False; self.titles=[]; self.in_title=False
    def handle_starttag(self, tag, attrs):
        d=dict(attrs); self.tags.append((tag,d))
        if tag=="script" and d.get("type")=="application/ld+json":
            self.in_json=True; self.json.append("")
        if tag=="title": self.in_title=True; self.titles.append("")
    def handle_endtag(self, tag):
        if tag=="script": self.in_json=False
        if tag=="title": self.in_title=False
    def handle_data(self, data):
        if self.in_json:self.json[-1]+=data
        if self.in_title:self.titles[-1]+=data
    def get(self, tag, attr=None, value=None):
        return [d for t,d in self.tags if t==tag and (not attr or d.get(attr)==value)]
titles=set(); descriptions=set(); checked=0
for lang,prefix in LANGS.items():
    for slug in PAGES if prefix else PAGES+("404.html",):
        rel=prefix+slug; f=DOCS/(rel or "index.html")
        if rel.endswith("/"):f=f/"index.html"
        check(f.is_file(), f"Missing page: {f}")
        if not f.is_file():continue
        checked+=1; a=Parser();a.feed(f.read_text(encoding="utf-8"))
        is404=slug=="404.html"; canon=BASE+rel
        check(a.get("html")[0].get("lang")==lang, f"Language: {rel}")
        check(len(a.get("h1"))==1, f"H1: {rel}")
        check(len(a.titles)==1 and bool(a.titles[0].strip()), f"Title: {rel}")
        if a.titles:
            check(a.titles[0] not in titles, f"Duplicate title: {rel}")
            titles.add(a.titles[0])
        desc=a.get("meta","name","description")
        check(len(desc)==1 and bool(desc[0].get("content")), f"Description: {rel}")
        if desc:
            check(desc[0]["content"] not in descriptions, f"Duplicate description: {rel}")
            descriptions.add(desc[0]["content"])
        cs=a.get("link","rel","canonical")
        robots=a.get("meta","name","robots")
        if is404:
            check(not cs, "404 must not have canonical")
            check(robots and "noindex" in robots[0]["content"],"404 must noindex")
        else:
            check(len(cs)==1 and cs[0].get("href")==canon, f"Canonical: {rel}")
            check(robots and "noindex" not in robots[0]["content"], f"Indexing: {rel}")
            alt={d.get("hreflang"):d.get("href") for d in a.get("link","rel","alternate")}
            check(alt=={**{k:BASE+v+slug for k,v in LANGS.items()}, "x-default":BASE+slug}, f"hreflang: {rel}")
            for property_name in ("og:url","og:image","og:title","og:description"):
                m=a.get("meta","property",property_name)
                check(len(m)==1 and bool(m[0].get("content")), f"{property_name}: {rel}")
                if m and property_name=="og:url": check(m[0]["content"]==canon,f"OG canonical {rel}")
                if m and property_name=="og:image":check(resolve(urlsplit(m[0]["content"]).path).is_file(),f"OG image {rel}")
        for raw in a.json:
            try:json.loads(raw)
            except ValueError:errors.append(f"Invalid JSON-LD: {rel}")
        if not is404:check(bool(a.json), f"JSON-LD: {rel}")
        for tag,d in a.tags:
            if tag=="img":check("alt" in d,f"Missing image alt: {rel}")
            for k in ("href","src"):
                if k not in d:continue
                v=d[k]; u=urlsplit(v)
                if u.path.startswith(PREFIX) and (not u.netloc or u.netloc=="niubideren111.github.io"):
                    t=resolve(u.path);check(t.is_file(),f"Broken local reference: {rel}: {v}")
                elif not u.scheme and not v.startswith("#"):check(False,f"Unexpected relative reference: {rel}: {v}")
                if "fishing-game-source " in v:errors.append(f"Whitespace in URL: {rel}")
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9","x":"http://www.w3.org/1999/xhtml"}
s=ET.parse(DOCS/"sitemap.xml").getroot()
locs=[e.text for e in s.findall("s:url/s:loc",ns)]
check(len(locs)==len(expected) and set(locs)==expected,"Sitemap page set")
for item in s.findall("s:url",ns):
    loc=item.find("s:loc",ns).text
    check(resolve(urlsplit(loc).path).is_file(),f"Missing sitemap target: {loc}")
    slug=next((q for q in PAGES if q and loc.endswith(q)),"")
    alt={e.attrib["hreflang"]:e.attrib["href"] for e in item.findall("x:link",ns)}
    check(alt=={**{k:BASE+v+slug for k,v in LANGS.items()},"x-default":BASE+slug},f"Sitemap hreflang: {loc}")
check("Sitemap: "+BASE+"sitemap.xml" in (DOCS/"robots.txt").read_text(), "robots Sitemap")
for f in ("README.md","README.en.md","README.zh-TW.md"):
    text=(ROOT/f).read_text(encoding="utf-8")
    for match in re.findall(r"\[[^\]]*\]\(([^)]+)\)",text):
        if match.startswith(BASE):check(resolve(urlsplit(match).path).is_file(),f"{f}: {match}")
        elif not match.startswith(("https://","http://","#")):check((ROOT/match).is_file(),f"{f}: {match}")
for e in errors: print("ERROR",e)
print(f"Validated {checked} HTML pages, {len(locs)} sitemap entries, and 3 README files; {len(errors)} errors.")
raise SystemExit(bool(errors))
