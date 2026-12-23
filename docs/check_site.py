#!/usr/bin/env python3
"""Controleert de statische site: interne links, ankers, dubbele id's, title/lang/alt.

Gebruik: python3 docs/check_site.py   (exit 1 bij fouten, alleen standaardbibliotheek)
"""
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
HOSTS = {"", "cafferata.info", "www.cafferata.info"}
# Mappen die wel op de server staan, maar vanuit een andere repo komen.
EXTERN = {"molenwind", "og-consent"}


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.fouten = [], [], []
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "html" and not a.get("lang"):
            self.fouten.append("<html> zonder lang")
        if tag == "img" and "alt" not in a:
            self.fouten.append(f"<img> zonder alt: {a.get('src')}")
        self.links += [a[k] for k in ("href", "src", "poster") if a.get(k)]


def lees(pad):
    p = Pagina()
    p.feed(pad.read_text(encoding="utf-8"))
    return p


def main():
    # Het Google-verificatiebestand is geen echte HTML-pagina.
    paden = [p for p in sorted(ROOT.rglob("*.html"))
             if ".git" not in p.parts and not p.name.startswith("google")]
    paginas = {p.resolve(): lees(p) for p in paden}
    fouten = []
    for pad, pagina in paginas.items():
        fout = list(pagina.fouten)
        if "title" not in pagina.tags:
            fout.append("geen <title>")
        fout += [f"dubbel id: {i}" for i in sorted(set(pagina.ids)) if pagina.ids.count(i) > 1]
        for link in pagina.links:
            u = urlsplit(link)
            if u.scheme not in ("", "http", "https") or u.netloc not in HOSTS:
                continue
            pad_url = unquote(u.path)
            if not pad_url and not u.netloc:
                doel = pad
            else:
                basis = ROOT if u.netloc or pad_url.startswith("/") else pad.parent
                doel = (basis / pad_url.lstrip("/")).resolve()
            if not doel.is_relative_to(ROOT):
                fout.append(f"link buiten de site: {link}")
                continue
            if doel.relative_to(ROOT).parts[:1] and doel.relative_to(ROOT).parts[0] in EXTERN:
                continue
            if doel.is_dir():
                doel /= "index.html"
            if not doel.is_file():
                fout.append(f"dode link: {link}")
            elif u.fragment and doel in paginas and unquote(u.fragment) not in paginas[doel].ids + ["top"]:
                fout.append(f"anker bestaat niet: {link}")
        fouten += [f"{pad.relative_to(ROOT)}: {f}" for f in fout]
    print("\n".join(fouten) or f"OK: {len(paginas)} pagina's gecontroleerd")
    return bool(fouten)


if __name__ == "__main__":
    sys.exit(main())
