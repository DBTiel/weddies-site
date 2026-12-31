#!/usr/bin/env python3
"""Maakt en/index.html en de/index.html uit index.html, en sitemap.xml.

Draai dit na elke wijziging in index.html:  python3 scripts/maak-talen.py
Zo staat de vertaalde tekst echt in de HTML, ook voor zoekmachines en AI-crawlers die geen JavaScript draaien.
"""
import base64, hashlib, html, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://weddiesapp.com/"
LOCALE = {"en": "en_GB", "de": "de_DE"}

bron = (ROOT / "index.html").read_text(encoding="utf-8")
teksten = json.loads(re.search(r"window\.TEKSTEN = (\{.*?\n\});", bron, re.S).group(1))
gedeeld_js = (ROOT / "taal.js").read_text(encoding="utf-8")


def gedeeld(taal):
    """De voettekst uit GEDEELD in taal.js."""
    blok = re.search(r"\n    %s: \{(.*?)\}" % taal, gedeeld_js, re.S).group(1)
    return dict(re.findall(r'(\w+): "([^"]*)"', blok))


def vervang(patroon, nieuw, s):
    s, n = re.subn(patroon, lambda m: m.group(1) + nieuw + m.group(2), s, flags=re.S)
    assert n, f"Niet gevonden in index.html: {patroon}"
    return s


def maak(taal):
    t = {**gedeeld(taal), **teksten[taal]}
    esc = lambda v: html.escape(v, quote=False)
    paden = json.loads(re.sub(r'(\w+):(?= ["{])', r'"\1":', re.search(r"var PADEN = (\{.*?\n  \});", gedeeld_js, re.S).group(1)))[taal]
    attr = lambda v: html.escape(v)
    hoofd, script = bron.split("<script>\n// Zodra Weddies", 1)
    script = '<script>\nvar BASIS = "../";\n// Zodra Weddies' + script
    s = re.sub(r"<!--alleen-nl-->.*?<!--/alleen-nl-->\n?", "", hoofd, flags=re.S)

    def tekst(m):
        assert m.group(3) in t, f"Vertaling ontbreekt ({taal}): {m.group(3)}"
        return m.group(1) + esc(t[m.group(3)]) + m.group(5)
    s = re.sub(r'(<(\w+)\b[^>]*\bdata-t="(\w+)"[^>]*>)([^<]*)(</\2>)', tekst, s)
    s = re.sub(r'data-t-alt="(\w+)" alt="[^"]*"', lambda m: f'data-t-alt="{m.group(1)}" alt="{attr(t[m.group(1)])}"', s)

    url = SITE + taal + "/"
    s = s.replace('<html lang="nl"', f'<html lang="{taal}"', 1)
    s = vervang(r"(<title>).*?(</title>)", esc(t["titel"]), s)
    for naam, waarde in [('name="description"', t["omschrijving"]), ('property="og:title"', t["titel"]),
                         ('property="og:description"', t["omschrijving"]), ('property="og:url"', url),
                         ('property="og:locale"', LOCALE[taal])]:
        s = vervang(r'(<meta %s content=")[^"]*(")' % naam, attr(waarde), s)
    s = vervang(r'(<link rel="canonical" href=")[^"]*(")', url, s)

    def ld(m):
        d = json.loads(m.group(1))
        for x in d["@graph"]:
            if x["@type"] == "MobileApplication":
                x["description"] = t["omschrijving"]
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
    s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', ld, s, flags=re.S)

    # Taalkeuze en paden (deze pagina staat een map dieper)
    s = s.replace(' aria-current="true"', "", 1)
    s = s.replace('<a href="./" hreflang="nl"', '<a href="../" hreflang="nl"')
    for x in LOCALE:
        s = s.replace(f'<a href="{x}/" hreflang', f'<a href="../{x}/" hreflang')
    s = s.replace(f'data-kies="{taal}"', f'data-kies="{taal}" aria-current="true"', 1)
    s = re.sub(r'href="stadions/([\w-]+)"', lambda m: f'href="../{paden["std"]}{m.group(1)}"', s)
    s = re.sub(r'href="[^"]*" data-pad="(\w+)"', lambda m: f'href="../{paden[m.group(1)]}" data-pad="{m.group(1)}"', s)
    s = s.replace("Android-wachtlijst (nl)", f"Android-wachtlijst ({taal})").replace("Android-wachtlijst%20(nl)", f"Android-wachtlijst%20({taal})")
    s += script
    s = re.sub(r'\b(src|href|data-bron|poster)="((?:img/|video/|style\.css|\w+\.js\?|support"|privacy"|regels"))', r'\1="../\2', s)
    s = s.replace("<!doctype html>", "<!doctype html>\n<!-- Gemaakt door scripts/maak-talen.py uit index.html. Niet met de hand wijzigen. -->", 1)
    (ROOT / taal).mkdir(exist_ok=True)
    (ROOT / taal / "index.html").write_text(s, encoding="utf-8")


def sitemap():
    """Alle pagina's met een canonical en zonder noindex; de taalversies komen uit hun hreflang-regels."""
    regels = []
    for f in sorted(ROOT.rglob("*.html")):
        kop = f.read_text(encoding="utf-8").split("</head>")[0]
        eigen = re.search(r'<link rel="canonical" href="([^"]+)"', kop)
        if not eigen or 'content="noindex"' in kop:
            continue
        alt = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{t}" href="{u}"/>'
                      for t, u in re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', kop))
        gewijzigd = re.search(r'article:modified_time" content="([^"]+)"', kop)
        mod = f"\n    <lastmod>{gewijzigd.group(1)}</lastmod>" if gewijzigd else ""
        regels.append(f"  <url>\n    <loc>{eigen.group(1)}</loc>{mod}{alt}\n  </url>")
    regels.sort()
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(regels) + "\n</urlset>\n", encoding="utf-8")


def beveilig():
    """Zet in elke pagina een Content Security Policy: alleen eigen bestanden, de wedstrijddata en FormSubmit.

    Scripts in de pagina zelf mogen alleen draaien als hun vingerafdruk (hash) in de policy staat. Verandert zo'n script,
    dan moet dit opnieuw draaien, anders weigert de browser het."""
    for f in sorted(ROOT.rglob("*.html")):
        s = oud = f.read_text(encoding="utf-8")
        s = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n', "", s)
        scripts = re.findall(r"<script>(.*?)</script>", s, re.S)
        hashes = " ".join(dict.fromkeys(
            "'sha256-" + base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() + "'" for x in scripts))
        policy = ("default-src 'self'; script-src 'self' " + hashes + "; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                  "connect-src 'self' https://fltzibppgreiyuvtssro.supabase.co https://kithaversweddies.github.io https://formsubmit.co; "
                  "form-action 'self' https://formsubmit.co; base-uri 'self'; object-src 'none'; frame-src 'none'")
        s = s.replace('<meta charset="utf-8">\n', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{policy}">\n', 1)
        if s != oud:
            f.write_text(s, encoding="utf-8")


for taal in LOCALE:
    maak(taal)
sitemap()
beveilig()
