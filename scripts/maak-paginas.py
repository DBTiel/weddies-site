#!/usr/bin/env python3
"""Maakt de inhoudspagina's in NL, EN en DE: groundhopping, overstappen van Futbology en de stadions per competitie.

  python3 scripts/maak-paginas.py --ophalen   # eerst verse data van weddies-data halen (naar data/stadions.json)
  python3 scripts/maak-paginas.py             # alleen de pagina's opnieuw maken

De GitHub Action `.github/workflows/stadions.yml` draait dit elke dag. Pagina's niet met de hand wijzigen:
pas de teksten hier aan. Draait aan het eind ook maak-talen.py (en/, de/ en sitemap.xml).
"""
import html, json, re, subprocess, sys, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "stadions.json"
BRON = "https://kithaversweddies.github.io/weddies-data/"
SITE = "https://weddiesapp.com/"
STORE = "https://apps.apple.com/app/weddies-groundhopping/id6825059918"
TALEN = ("nl", "en", "de")

# API-Football-ID: (adres, naam, land-sleutel)
COMPETITIES = {
    88: ("eredivisie", "Eredivisie", "nl"), 89: ("eerste-divisie", "Eerste Divisie", "nl"),
    144: ("jupiler-pro-league", "Jupiler Pro League", "be"),
    39: ("premier-league", "Premier League", "eng"), 40: ("championship", "Championship", "eng"),
    41: ("league-one", "League One", "eng"), 42: ("league-two", "League Two", "eng"),
    78: ("bundesliga", "Bundesliga", "de"), 79: ("2-bundesliga", "2. Bundesliga", "de"), 80: ("3-liga", "3. Liga", "de"),
    179: ("scottish-premiership", "Scottish Premiership", "sco"),
    61: ("ligue-1", "Ligue 1", "fr"), 140: ("la-liga", "La Liga", "es"), 135: ("serie-a", "Serie A", "it"),
}
THE_92 = (39, 40, 41, 42)
LAND = {
    "nl": {"nl": "Nederland", "be": "België", "eng": "Engeland", "de": "Duitsland", "sco": "Schotland", "fr": "Frankrijk", "es": "Spanje", "it": "Italië"},
    "en": {"nl": "the Netherlands", "be": "Belgium", "eng": "England", "de": "Germany", "sco": "Scotland", "fr": "France", "es": "Spain", "it": "Italy"},
    "de": {"nl": "den Niederlanden", "be": "Belgien", "eng": "England", "de": "Deutschland", "sco": "Schottland", "fr": "Frankreich", "es": "Spanien", "it": "Italien"},
}
# Schrijfwijzen in de brondata die we rechtzetten
HERSTEL = {
    "GO Ahead Eagles": "Go Ahead Eagles", "FC OSS": "FC Oss", "Jong PSV U21": "Jong PSV", "Accrington ST": "Accrington Stanley",
    "ST Johnstone": "St Johnstone", "ST Mirren": "St Mirren", "Heart Of Midlothian": "Heart of Midlothian", "Estac Troyes": "Troyes",
    "Alaves": "Alavés", "Atletico Madrid": "Atlético Madrid", "Deportivo La Coruna": "Deportivo La Coruña", "Standard Liege": "Standard Liège",
    "Sitard": "Sittard", "'S-Hertogenbosch": "'s-Hertogenbosch", "La Louviere": "La Louvière", "Monchengladbach": "Mönchengladbach",
    "Osnabruck": "Osnabrück", "Dusseldorf": "Düsseldorf", "Munster": "Münster", "Wurzburger": "Würzburg", "Stoke-On-Trent": "Stoke-on-Trent",
    "Stoke on Trent": "Stoke-on-Trent", "La Coruna": "A Coruña", "Malaga": "Málaga", "San Sebastian": "San Sebastián",
    "Cornella de Llobregat": "Cornellà de Llobregat",
}
# Clubs waarvan de plaats in de brondata ontbreekt
PLAATS_CLUB = {"Standard Liège": "Liège"}
# Plaatsnamen per taal (sleutel = naam in de brondata)
PLAATS = {
    "nl": {"The Hague": "Den Haag", "Brussels": "Brussel", "Liège": "Luik", "Cologne": "Keulen", "Munich": "München", "Nuremberg": "Neurenberg", "London": "Londen",
           "Milan": "Milaan", "Turin": "Turijn", "Venice": "Venetië", "Naples": "Napels", "Genoa": "Genua", "Lille": "Rijsel", "Strasbourg": "Straatsburg"},
    "en": {"Den Haag": "The Hague", "Brugge": "Bruges", "Gent": "Ghent", "Sevilla": "Seville", "Hannover": "Hanover"},
    "de": {"The Hague": "Den Haag", "Brussels": "Brüssel", "Brugge": "Brügge", "Liège": "Lüttich", "Cologne": "Köln", "Munich": "München", "Nuremberg": "Nürnberg",
           "Milan": "Mailand", "Rome": "Rom", "Venice": "Venedig", "Naples": "Neapel", "Genoa": "Genua", "Florence": "Florenz", "Strasbourg": "Straßburg", "Nice": "Nizza"},
}
MAAND = {
    "nl": "jan feb mrt apr mei jun jul aug sep okt nov dec".split(),
    "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
    "de": "Jan. Feb. März Apr. Mai Juni Juli Aug. Sept. Okt. Nov. Dez.".split(),
}
LANGE_DAG = {"nl": "maandag dinsdag woensdag donderdag vrijdag zaterdag zondag".split(), "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
             "de": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()}
DAG = {"nl": "ma di wo do vr za zo".split(), "en": "Mon Tue Wed Thu Fri Sat Sun".split(), "de": "Mo. Di. Mi. Do. Fr. Sa. So.".split()}
TIJDZONE = {"eng": "Europe/London", "sco": "Europe/London"}
PAD = {
    "nl": {"thuis": "", "hop": "groundhopping", "over": "overstappen", "std": "stadions/"},
    "en": {"thuis": "en/", "hop": "en/groundhopping", "over": "en/switch-from-futbology", "std": "en/grounds/"},
    "de": {"thuis": "de/", "hop": "de/groundhopping", "over": "de/wechsel-von-futbology", "std": "de/stadien/"},
}
# Aantal competities in de app: totaal en per land (zelfde cijfers als op de voorpagina)
IN_APP, IN_APP_LAND = 157, {"nl": 4, "be": 6, "de": 22, "eng": 11, "sco": 6, "fr": 6, "es": 27, "it": 14}
T = {
    "nl": dict(eerst="Eerstvolgende wedstrijd", kaartknop="Bekijk op de kaart in Weddies", tegen="tegen", straks="Daarna", kaart="Stippenkaart van alle stadions in Weddies in", stip="Elke stip is een stadion in Weddies", clubs="clubs", app_kop="Vink ze af in de app", app_kop2="Begin je eigen logboek", app_tekst="Leg elk bezoek vast in Weddies en zie per competitie hoeveel stadions je nog moet.", app_alt="Het paspoort in Weddies met bezochte stadions op de kaart", club="Club", stadion="Stadion", plaats="Plaats", volgende="Volgende thuiswedstrijd", geen="nog niet bekend", komend="Eerstvolgende wedstrijden",
               knop="Download Weddies gratis", tijden="Tijden zijn lokale tijd bij het stadion en kunnen nog wijzigen.", bij="Bijgewerkt op", meer="Meer competities",
               alle="Stadions per competitie", ook="Lees ook"),
    "en": dict(eerst="Next match", kaartknop="See it on the map in Weddies", tegen="v", straks="Coming up", kaart="Dot map of every ground in Weddies in", stip="Every dot is a ground in Weddies", clubs="clubs", app_kop="Tick them off in the app", app_kop2="Start your own logbook", app_tekst="Log every visit in Weddies and see how many grounds you have left in each league.", app_alt="The Weddies passport with visited grounds on the map", club="Club", stadion="Ground", plaats="Town or city", volgende="Next home match", geen="to be confirmed", komend="Next matches",
               knop="Download Weddies for free", tijden="Times are local to the ground and may still change.", bij="Updated on", meer="More leagues",
               alle="Grounds by league", ook="Read next"),
    "de": dict(eerst="Nächstes Spiel", kaartknop="In Weddies auf der Karte ansehen", tegen="gegen", straks="Danach", kaart="Punktekarte aller Stadien in Weddies in", stip="Jeder Punkt ist ein Stadion in Weddies", clubs="Vereine", app_kop="Hake sie in der App ab", app_kop2="Starte dein eigenes Logbuch", app_tekst="Trage jeden Besuch in Weddies ein und sieh pro Liga, wie viele Stadien dir noch fehlen.", app_alt="Der Weddies-Pass mit besuchten Stadien auf der Karte", club="Verein", stadion="Stadion", plaats="Ort", volgende="Nächstes Heimspiel", geen="noch nicht bekannt", komend="Nächste Spiele",
               knop="Weddies kostenlos laden", tijden="Alle Zeiten sind Ortszeiten am Stadion und können sich noch ändern.", bij="Aktualisiert am", meer="Weitere Ligen",
               alle="Stadien nach Liga", ook="Weiterlesen"),
}
esc = lambda s: html.escape(str(s))


# ---------- Data ----------
def haal(pad):
    with urllib.request.urlopen(BRON + pad, timeout=60) as r:
        return json.load(r)


def goed(x):
    """Zet schrijfwijzen recht, ook in geneste data."""
    if isinstance(x, dict):
        return {k: goed(v) for k, v in x.items()}
    if isinstance(x, list):
        return [goed(v) for v in x]
    return HERSTEL.get(x, x) if isinstance(x, str) else x


def plaats(c, taal):
    p = c["plaats"] or PLAATS_CLUB.get(c["club"], "")
    return PLAATS[taal].get(p, p)


def ophalen():
    """Per club het stadion waar de meeste thuiswedstrijden zijn, plus de eerstvolgende wedstrijden."""
    seizoen, uit, nu = haal("seizoen.json")["competities"], {}, datetime.now(timezone.utc)
    for cid in COMPETITIES:
        info = seizoen.get(str(cid))
        if not info:
            print(f"Let op: competitie {cid} ontbreekt in seizoen.json")
            continue
        wedstrijden = haal(f"competities/{cid}.json")["wedstrijden"]
        komend = sorted((m for m in wedstrijden if m["status"] == "NS" and datetime.fromisoformat(m["aftrap"]) > nu),
                        key=lambda m: m["aftrap"])
        clubs = []
        for club, naam in info["clubs"].items():
            thuis = [m for m in wedstrijden if str(m["thuis"]["id"]) == club and m.get("stadion")]
            if not thuis:
                continue
            stadion = Counter(m["stadion"] for m in thuis).most_common(1)[0][0]
            plek = Counter(m["plaats"] for m in thuis if m["stadion"] == stadion and m.get("plaats")).most_common(1)
            v = next((m for m in komend if str(m["thuis"]["id"]) == club), None)
            clubs.append({"id": int(club), "club": goed(naam), "stadion": goed(stadion), "plaats": goed(plek[0][0]) if plek else "",
                          "volgende": v and {"aftrap": v["aftrap"], "uit": goed(v["uit"]["naam"]), "uit_id": v["uit"]["id"]}})
        uit[str(cid)] = {
            "seizoen": info["seizoen"], "clubs": sorted(clubs, key=lambda c: c["club"].lower()),
            "komend": [{"aftrap": m["aftrap"], "thuis": goed(m["thuis"]["naam"]), "thuis_id": m["thuis"]["id"], "uit": goed(m["uit"]["naam"]), "uit_id": m["uit"]["id"],
                        "stadion": goed(m.get("stadion", ""))} for m in komend[:8]]}
    if len(uit) < len(COMPETITIES) - 2:
        sys.exit("Te weinig competities gevonden: de oude pagina's blijven staan.")
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps({"op": nu.astimezone(ZoneInfo("Europe/Amsterdam")).date().isoformat(), "competities": uit},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def logos_ophalen():
    """Clublogo's (dezelfde bron als de app) één keer naar img/clubs/ halen, zodat bezoekers niets bij derden laden."""
    map_ = ROOT / "img" / "clubs"
    map_.mkdir(parents=True, exist_ok=True)
    for c in json.loads(DATA.read_text(encoding="utf-8"))["competities"].values():
        for club in c["clubs"]:
            f = map_ / f'{club["id"]}.png'
            if f.exists():
                continue
            try:
                with urllib.request.urlopen(f'https://media.api-sports.io/football/teams/{club["id"]}.png', timeout=30) as r:
                    b = r.read()
                if b[:4] == b"\x89PNG":
                    f.write_bytes(b)
            except OSError as e:
                print(f'Geen logo voor {club["club"]}: {e}')


def logo(cid, naam, klasse=""):
    """Logo in een crème cirkel, zoals op de kaart in de app. Zonder logo: de eerste letter."""
    if cid and (ROOT / "img" / "clubs" / f"{cid}.png").exists():
        return f'<span class="logo {klasse}"><img src="{{op}}img/clubs/{cid}.png" alt="" width="150" height="150" loading="lazy"></span>'
    return f'<span class="logo {klasse}" aria-hidden="true">{esc(naam[0])}</span>'


def datum(d, taal, jaar=False):
    m = MAAND[taal][d.month - 1]
    s = f"{d.day}. {m}" if taal == "de" else f"{d.day} {m}"
    return s + (f" {d.year}" if jaar else "")


def moment(iso, taal, land):
    d = datetime.fromisoformat(iso).astimezone(ZoneInfo(TIJDZONE.get(land, "Europe/Amsterdam")))
    return f"{DAG[taal][d.weekday()]} {datum(d, taal)}, {d:%H:%M}"


# ---------- Pagina's ----------
def gedeeld(taal):
    js = (ROOT / "taal.js").read_text(encoding="utf-8")
    return dict(re.findall(r'(\w+): "([^"]*)"', re.search(r"\n    %s: \{(.*?)\}" % taal, js, re.S).group(1)))


SUPPORT = (ROOT / "support.html").read_text(encoding="utf-8")
KOP = re.search(r'(<div class="kaartlaag".*?)<section class="paginakop">', SUPPORT, re.S).group(1)
VOET = re.search(r'<footer class="voet">.*?</footer>', SUPPORT, re.S).group(0)
SCRIPTS = "".join(re.findall(r'<script src="[^"]+"></script>\n', SUPPORT)) + '<script src="downloadbalk.js?v=2"></script>\n'
CSS = re.search(r'style\.css\?v=\d+', SUPPORT).group(0)


def schrijf(taal, paden, titel, omschrijving, h1, intro, inhoud, kruimel=None, beeld="", vlag=None, segment=""):
    """paden: adres per taal. Schrijft één pagina met kop, voet, canonical en hreflang."""
    pad, g = paden[taal], gedeeld(taal)
    if "<section" not in inhoud:
        inhoud = f'<section class="pag-sectie"><div class="pag-in artikel">{inhoud}</div></section>'
    op = "../" * pad.count("/")
    adres = lambda p: SITE + p

    def lokaal(stuk):
        stuk = re.sub(r'(<(\w+)\b[^>]*\bdata-t="(\w+)"[^>]*>)([^<]*)(</\2>)', lambda m: m[1] + esc(g.get(m[3], m[4])) + m[5], stuk)
        stuk = re.sub(r'<a ([^>]*?)href="[^"]*"([^>]*?)data-pad="(\w+)"', lambda m: f'<a {m[1]}href="{op}{PAD[taal][m[3]]}"{m[2]}data-pad="{m[3]}"', stuk)
        stuk = re.sub(r'href="\./(#functies)?"', lambda m: f'href="{(op + PAD[taal]["thuis"]) or "./"}{m[1] or ""}"', stuk)
        stuk = re.sub(r'\bhref="(support|privacy|regels)"', rf'href="{op}\1"', stuk)
        return re.sub(r'\bsrc="(img/|\w+\.js)', rf'src="{op}\1', stuk)
    talen = "\n        ".join(
        f'<a href="{(op + paden[t]) or "./"}" hreflang="{t}" data-kies="{t}"{" aria-current=" + chr(34) + "true" + chr(34) if t == taal else ""}>{t.upper()}</a>' for t in TALEN)
    kop = re.sub(r'<button type="button" data-kies="nl".*?DE</button>', lambda m: talen, KOP, flags=re.S)
    ld = [{"@type": "WebPage", "@id": adres(pad), "url": adres(pad), "name": titel, "description": omschrijving, "inLanguage": taal,
           "isPartOf": {"@id": SITE + "#website"}, "about": {"@id": SITE + "#app"}}]
    if kruimel:
        ld.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": adres(p)} for i, (n, p) in enumerate(kruimel)]})
    alt = "\n".join(f'<link rel="alternate" hreflang="{t}" href="{adres(p)}">' for t, p in [*paden.items(), ("x-default", paden["en"])])
    pad_links = ('<nav class="pag-pad" aria-label="Breadcrumb">' + "".join(f'<a href="{(op + q) or "./"}">{esc(n)}</a>' for n, q in kruimel[:-1]) + "</nav>") if kruimel else ""
    s = f"""<!doctype html>
<!-- Gemaakt door scripts/maak-paginas.py. Niet met de hand wijzigen. -->
<html lang="{taal}" data-vaste-taal>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(titel)}</title>
<meta name="description" content="{esc(omschrijving)}">
<meta name="theme-color" content="#033F28">
<link rel="canonical" href="{adres(pad)}">
{alt}
<link rel="icon" type="image/png" href="{op}img/favicon-64.png">
<link rel="apple-touch-icon" href="{op}img/apple-touch-icon.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Weddies">
<meta property="og:title" content="{esc(titel)}">
<meta property="og:description" content="{esc(omschrijving)}">
<meta property="og:image" content="{SITE}img/og.jpg">
<meta property="og:url" content="{adres(pad)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="apple-itunes-app" content="app-id=6825059918">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>
<script>document.documentElement.classList.add("js");</script>
<link rel="stylesheet" href="{op}{CSS}">
</head>
<body class="voorpagina subpagina">
{lokaal(kop)}<main class="pag">
<header class="pag-kop"><div class="pag-in{' met-beeld' if beeld else ''}">
  <div class="pag-koptekst">
    {pad_links}
    <h1>{f'<img class="vlag" src="{op}img/vlag/{vlag}.svg" alt="" width="48" height="32">' if vlag else ""}{esc(h1)}</h1>
    <p class="pag-intro">{intro}</p>
    {segment.replace("{op}", op)}
  </div>
  {beeld.replace("{op}", op)}
</div></header>
<div class="pag-vlak">
{inhoud.replace("{op}", op)}
<section class="pag-app"><div class="pag-in"><div class="app-kaart">
  <div>
    <h2>{T[taal]["app_kop" if kruimel else "app_kop2"]}</h2>
    <p>{T[taal]["app_tekst"]}</p>
    <a class="knop-store pil" href="{STORE}">{T[taal]["knop"]}</a>
  </div>
  <div class="telefoon"><img src="{op}img/en-paspoort.webp" width="640" height="1387" loading="lazy" alt="{T[taal]["app_alt"]}"></div>
</div></div></section>
</div>
</main>
{lokaal(VOET)}
{lokaal(SCRIPTS)}</body>
</html>
"""
    doel = ROOT / (pad + "index.html" if pad.endswith("/") or not pad else pad + ".html")
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text(s, encoding="utf-8")


def lokaal_moment(iso, land):
    return datetime.fromisoformat(iso).astimezone(ZoneInfo(TIJDZONE.get(land, "Europe/Amsterdam")))


def lijst(clubs, taal, land):
    """Stadions als lijst, zoals het logboek in de app: logo, stadion, club en plaats, en de volgende thuiswedstrijd."""
    t, uit = T[taal], []
    for c in clubs:
        v = c["volgende"]
        if v:
            d = lokaal_moment(v["aftrap"], land)
            straks = (f'<span class="straks"><span class="sr">{t["volgende"]}: </span><time datetime="{v["aftrap"]}">{DAG[taal][d.weekday()]} {datum(d, taal)}</time>'
                      f'<span class="tegen">{t["tegen"]} {esc(v["uit"])}</span></span>')
        else:
            straks = f'<span class="straks"><span class="tegen">{t["geen"]}</span></span>'
        uit.append(f'<li>{logo(c.get("id"), c["club"])}<span class="wat"><strong>{esc(c["stadion"])}</strong><span>{esc(c["club"])}</span>'
                   + (f'<small>{esc(plaats(c, taal))}</small>' if plaats(c, taal) not in c["club"] else "") + f'</span>{straks}</li>')
    return '<ul class="lijst grounds">' + "\n".join(uit) + "</ul>"


def volgende_kaart(m, taal, land, naam):
    """De groene wedstrijdkaart uit de app met de eerstvolgende wedstrijd."""
    d = lokaal_moment(m["aftrap"], land)
    club = lambda z: f'<span class="ploeg">{logo(m.get(z + "_id"), m[z], "groot")}<strong>{esc(m[z])}</strong></span>'
    return (f'<div class="wedstrijdkaart"><p class="kaart-kop">{T[taal]["eerst"]}</p><p class="kaart-dag">{LANGE_DAG[taal][d.weekday()]} {datum(d, taal)}</p>'
            f'<div class="affiche">{club("thuis")}<time datetime="{m["aftrap"]}">{d:%H:%M}</time>{club("uit")}</div>'
            f'<p class="kaart-stadion">{esc(m["stadion"])}</p><a class="pil" href="{STORE}">{T[taal]["kaartknop"]}</a></div>')


def schema(wedstrijden, taal, land):
    """Komende wedstrijden zoals "Coming up" in de app: datum links, tijd in een pil rechts."""
    uit = []
    for m in wedstrijden:
        d = lokaal_moment(m["aftrap"], land)
        uit.append(f'<li><span class="datum"><strong>{d.day}</strong>{MAAND[taal][d.month - 1]}</span><span class="wat"><strong>{esc(m["thuis"])} – {esc(m["uit"])}</strong>'
                   f'<small>{esc(m["stadion"])}</small></span><time class="tijdpil" datetime="{m["aftrap"]}">{d:%H:%M}</time></li>')
    return '<ul class="lijst komend">' + "".join(uit) + "</ul>"


def kaartbeeld(taal, land, naam):
    """Stippenkaart van één land (of Europa), uitgeknipt uit img/stadionkaart.svg."""
    bron = (ROOT / "img" / "stadionkaart.svg").read_text(encoding="utf-8")
    groep = re.search(rf'<g class="land land-{land}">(.*?)</g>', bron, re.S).group(1) if land else bron
    punten = [(float(x), float(y)) for x, y in re.findall(r'cx="([\d.]+)" cy="([\d.]+)"', groep)]
    xs, ys = zip(*punten)
    straal = max(max(xs) - min(xs), max(ys) - min(ys)) / (260 if land is None else 85)
    m = straal * 2
    b, h = max(xs) - min(xs) + 2 * m, max(ys) - min(ys) + 2 * m
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min(xs) - m:.1f} {min(ys) - m:.1f} {b:.1f} {h:.1f}" width="{b * 4:.0f}" height="{h * 4:.0f}" fill="#6BCC99">'
           + "".join(f'<circle cx="{x}" cy="{y}" r="{straal:.2f}"/>' for x, y in punten) + "</svg>\n")
    f = ROOT / "img" / f"kaart-{land or 'europa'}.svg"
    if not f.exists() or f.read_text(encoding="utf-8") != svg:
        f.write_text(svg, encoding="utf-8")
    alt = f'{T[taal]["kaart"]} {naam}'
    return (f'<figure class="pag-kaart"><img src="{{op}}img/{f.name}" width="{b * 4:.0f}" height="{h * 4:.0f}" alt="{esc(alt)}"><figcaption>{T[taal]["stip"]}</figcaption></figure>')


def sectie(kop, inhoud, klasse=""):
    return f'<section class="pag-sectie {klasse}"><div class="pag-in"><h2>{kop}</h2>\n{inhoud}\n</div></section>'


def grounds(clubs):
    return len({(c["stadion"], c["plaats"]) for c in clubs})


def stadionpaginas(d):
    comps = {int(k): v for k, v in d["competities"].items()}
    dag = datetime.fromisoformat(d["op"])
    vakken = [("the-92", "The 92", "eng")] + [COMPETITIES[c] for c in COMPETITIES if c in comps]

    def segment(taal, slug, land):
        """Wisselknop naar de andere competities in hetzelfde land."""
        rij = [(x, n) for x, n, v in vakken if v == land]
        if len(rij) < 2:
            return ""
        return '<nav class="segment">' + "".join(f'<a href="{{op}}{PAD[taal]["std"]}{x}"{" aria-current=" + chr(34) + "page" + chr(34) if x == slug else ""}>{n}</a>' for x, n in rij) + "</nav>"

    def melding(taal, land=None):
        """Duidelijk maken dat de site een selectie toont en de app alles."""
        n, m = len(comps), IN_APP_LAND.get(land)
        kop, tekst, knop = {
            "nl": (f"Hier zie je {n} van de {IN_APP} competities", "In de app vind je ze allemaal, tot ver in de lagere divisies" + (f". Alleen al in {LAND['nl'][land]} zijn dat er {m}." if m else " en in zestien landen."), "Bekijk alles in de app"),
            "en": (f"You’re seeing {n} of {IN_APP} leagues", "The app has them all, well down into the lower divisions" + (f". That includes {m} in {LAND['en'][land]} alone." if m else " and across sixteen countries."), "See them all in the app"),
            "de": (f"Hier siehst du {n} von {IN_APP} Ligen", "In der App findest du alle, bis weit in die unteren Klassen" + (f". Allein in {LAND['de'][land]} sind es {m}." if m else " und in sechzehn Ländern."), "Alle in der App ansehen"),
        }[taal]
        return f'<div class="app-melding"><div><h2>{kop}</h2><p>{tekst}</p></div><a class="pil" href="{STORE}">{knop}</a></div>'

    def links(taal, niet):
        eigen = next(v for x, _, v in vakken if x == niet)
        return '<ul class="competities">' + "".join(
            f'<li><a href="{{op}}{PAD[taal]["std"]}{x}"><img class="vlag" src="{{op}}img/vlag/{v}.svg" alt="" width="24" height="16">{n}</a></li>'
            for x, n, v in vakken if v != eigen) + "</ul>"

    voet = lambda taal, niet: (f'<section class="pag-sectie"><div class="pag-in">{melding(taal, next(v for x, _, v in vakken if x == niet))}</div></section>'
                               + sectie(T[taal]["meer"], links(taal, niet)))
    noot = lambda taal: f'<p class="noot">{T[taal]["tijden"]} {T[taal]["bij"]} {datum(dag, taal, True)}.</p>'
    kruimel = lambda taal, naam, pad: [("Weddies", PAD[taal]["thuis"]), (T[taal]["alle"], PAD[taal]["std"]), (naam, pad)]

    for cid, c in comps.items():
        slug, naam, land = COMPETITIES[cid]
        paden = {t: PAD[t]["std"] + slug for t in TALEN}
        jaar, n, g = f'{c["seizoen"]}/{(c["seizoen"] + 1) % 100:02d}', len(c["clubs"]), grounds(c["clubs"])
        for taal in TALEN:
            L = LAND[taal][land]
            gedeeld_std = {"nl": f" Sommige clubs delen een stadion, dus je hebt {g} grounds nodig om de competitie compleet te maken.",
                           "en": f" Some clubs share a ground, so you need {g} grounds to complete the league.",
                           "de": f" Einige Vereine teilen sich ein Stadion, du brauchst also {g} Grounds für die komplette Liga."}[taal] if g < n else ""
            titel, oms, h1, intro, kop = {
                "nl": (f"Alle {naam}-stadions {jaar}: lijst voor groundhoppers", f"Alle {n} clubs in de {naam} {jaar} met hun stadion, plaats en volgende thuiswedstrijd. Handig om je volgende ground te kiezen.",
                       f"Alle stadions van de {naam}", f"De {naam} in {L} telt in {jaar} {n} clubs. Hier vind je van elke club het stadion, de plaats en de volgende thuiswedstrijd.{gedeeld_std}", f"Stadions in de {naam} {jaar}"),
                "en": (f"All {naam} grounds {jaar}: a groundhopper’s list", f"All {n} {naam} clubs in {jaar} with their ground, location and next home match. Pick your next ground.",
                       f"Every {naam} ground", f"The {naam} in {L} has {n} clubs in {jaar}. Here is each club’s ground, where it is and the next home match.{gedeeld_std}", f"{naam} grounds {jaar}"),
                "de": (f"Alle Stadien: {naam} {jaar} für Groundhopper", f"Alle {n} Vereine der Liga {naam} {jaar} mit Stadion, Ort und nächstem Heimspiel. So findest du deinen nächsten Ground.",
                       f"Alle Stadien: {naam}", f"In der Saison {jaar} spielen {n} Vereine in der Liga {naam} in {L}. Hier findest du zu jedem Verein Stadion, Ort und nächstes Heimspiel.{gedeeld_std}", f"Stadien {jaar}"),
            }[taal]
            k = c["komend"]
            zij = f'<aside><h2>{T[taal]["straks"]}</h2>{schema(k[1:], taal, land)}</aside>' if len(k) > 1 else ""
            inhoud = (f'<section class="pag-sectie"><div class="pag-in twee"><div><h2>{kop}</h2>{lijst(c["clubs"], taal, land)}{noot(taal)}</div>{zij}</div></section>' + voet(taal, slug))
            beeld = volgende_kaart(k[0], taal, land, naam) if k else kaartbeeld(taal, land, L)
            schrijf(taal, paden, titel, oms, h1, intro, inhoud, kruimel(taal, naam, paden[taal]), beeld, land, segment(taal, slug, land))

    # The 92
    paden = {t: PAD[t]["std"] + "the-92" for t in TALEN}
    if all(c in comps for c in THE_92):
        for taal in TALEN:
            titel, oms, h1, intro = {
                "nl": ("The 92: alle stadions van de Engelse profdivisies", "De 92 clubs van de Premier League, Championship, League One en League Two met hun stadion en volgende thuiswedstrijd.", "The 92: alle stadions op een rij",
                       "Groundhoppers noemen de 92 clubs in de vier hoogste Engelse divisies samen “The 92”. Het doel: in elk van die stadions een wedstrijd zien. Omdat er elk jaar clubs promoveren en degraderen, verandert de lijst elk seizoen."),
                "en": ("The 92: every Premier League and EFL ground", "All 92 clubs in the Premier League, Championship, League One and League Two with their ground and next home match.", "The 92: every ground on the list",
                       "The 92 are the clubs in the top four divisions of English football. The goal: see a match at every one of their grounds. Clubs go up and down each year, so the list changes every season."),
                "de": ("The 92: alle Stadien der englischen Profiligen", "Alle 92 Vereine aus Premier League, Championship, League One und League Two mit Stadion und nächstem Heimspiel.", "The 92: alle Stadien im Überblick",
                       "„The 92“ sind die 92 Vereine der vier höchsten englischen Ligen. Das Ziel: in jedem dieser Stadien ein Spiel sehen. Durch Auf- und Abstieg ändert sich die Liste jede Saison."),
            }[taal]
            eerst = min((m for c in THE_92 for m in comps[c]["komend"]), key=lambda m: m["aftrap"], default=None)
            inhoud = "\n".join(sectie(COMPETITIES[c][1], lijst(comps[c]["clubs"], taal, "eng")).replace("<section", f'<section id="{COMPETITIES[c][0]}"', 1) for c in THE_92)
            schrijf(taal, paden, titel, oms, h1, intro, inhoud + f'<div class="pag-in">{noot(taal)}</div>' + voet(taal, "the-92"),
                    kruimel(taal, "The 92", paden[taal]), volgende_kaart(eerst, taal, "eng", "The 92") if eerst else kaartbeeld(taal, "eng", LAND[taal]["eng"]), "eng", segment(taal, "the-92", "eng"))

    # Overzicht: per land de competities
    def overzicht(taal):
        landen = {}
        for cid in comps:
            landen.setdefault(COMPETITIES[cid][2], []).append(cid)
        extra = {"nl": "Alle 92 stadions van de vier hoogste Engelse divisies op één lijst.", "en": "All 92 grounds in England’s top four divisions on one list.", "de": "Alle 92 Stadien der vier höchsten englischen Ligen auf einer Liste."}[taal]
        uit = []
        for land, cids in landen.items():
            naam = {"nl": {"nl": "Nederland"}, "en": {"nl": "The Netherlands"}, "de": {"nl": "Niederlande"}}[taal].get(land, LAND[taal][land])
            rijen = "".join(f'<li><a href="{{op}}{PAD[taal]["std"]}{COMPETITIES[c][0]}"><span class="wat"><strong>{COMPETITIES[c][1]}</strong></span><span class="aantal">{len(comps[c]["clubs"])} {T[taal]["clubs"]}</span></a></li>' for c in cids)
            if land == "eng":
                rijen += f'<li><a href="{{op}}{PAD[taal]["std"]}the-92"><span class="wat"><strong>The 92</strong><small>{extra}</small></span></a></li>'
            uit.append(f'<div class="land-rij"><h2><img class="vlag" src="{{op}}img/vlag/{land}.svg" alt="" width="36" height="24">{naam}</h2><ul class="lijst">{rijen}</ul></div>')
        return '<section class="pag-sectie"><div class="pag-in">' + melding(taal) + '</div><div class="pag-in landen-raster">' + "".join(uit) + "</div></section>"

    for taal in TALEN:
        titel, oms, h1, intro = {
            "nl": ("Voetbalstadions per competitie: lijsten voor groundhoppers", "Alle stadions van onder andere de Eredivisie, Premier League en Bundesliga, met plaats en volgende thuiswedstrijd.", "Stadions per competitie", "Kies een competitie en zie van elke club het stadion, de plaats en de volgende thuiswedstrijd. Dit is een selectie: alle 157 competities staan in de app."),
            "en": ("Football grounds by league: lists for groundhoppers", "Every ground in the Premier League, Bundesliga, Eredivisie and more, with location and next home match.", "Grounds by league", "Pick a league to see each club’s ground, where it is and the next home match. This is a selection: all 157 leagues are in the app."),
            "de": ("Fußballstadien nach Liga: Listen für Groundhopper", "Alle Stadien der Bundesliga, Premier League, Eredivisie und weiterer Ligen mit Ort und nächstem Heimspiel.", "Stadien nach Liga", "Wähle eine Liga und sieh zu jedem Verein Stadion, Ort und nächstes Heimspiel. Das ist eine Auswahl: Alle 157 Ligen findest du in der App."),
        }[taal]
        schrijf(taal, {t: PAD[t]["std"] for t in TALEN}, titel, oms, h1, intro, overzicht(taal), None, kaartbeeld(taal, None, "Europa" if taal != "en" else "Europe"))


def vaste_paginas():
    hop = {t: PAD[t]["hop"] for t in TALEN}
    over = {t: PAD[t]["over"] for t in TALEN}
    schrijf("nl", hop, "Wat is groundhopping? Uitleg en tips om te beginnen", "Groundhopping is zoveel mogelijk voetbalstadions bezoeken en bijhouden. Lees wat een ground is, wanneer hij telt en hoe je begint.",
            "Wat is groundhopping?", "Groundhopping is de hobby waarbij je wedstrijden bezoekt in zoveel mogelijk verschillende stadions, en bijhoudt waar je bent geweest.", """
<h2>Wat is een ground?</h2>
<p>Een ground is een stadion of voetbalveld waar je een wedstrijd hebt gezien. Een vol stadion in de Premier League telt net zo goed als een veld met één tribune in de Derde Divisie.</p>
<h2>Wanneer telt een bezoek?</h2>
<p>Er is geen officiële regel. De meeste groundhoppers tellen een ground pas als ze er een wedstrijd hebben gezien; een stadiontour telt dan niet. Sommigen willen de volle negentig minuten zien, anderen zijn minder streng. Kies je eigen regels en houd je eraan.</p>
<h2>Hoe begin je?</h2>
<ol class="stappen">
<li><strong>Schrijf op waar je al bent geweest.</strong> Je hebt er vaak meer dan je denkt.</li>
<li><strong>Kijk dichtbij.</strong> In de lagere divisies zijn kaartjes goedkoop en vaak gewoon aan de kassa te koop.</li>
<li><strong>Combineer.</strong> Wedstrijden op vrijdag, zaterdag en zondag maken van een weekend zo drie grounds.</li>
<li><strong>Kies een doel.</strong> Bijvoorbeeld <a href="{op}stadions/eredivisie">alle stadions van de Eredivisie</a> of <a href="{op}stadions/the-92">The 92</a> in Engeland.</li>
</ol>
<h2>Hoe houd je je grounds bij?</h2>
<p>Dat kan in een schrift, een spreadsheet of een app. <a href="{op}">Weddies</a> is een gratis groundhopping-app voor iPhone: je ziet wedstrijden in de buurt op een kaart, legt je bezoek met één tik vast en ziet je voortgang per competitie.</p>
<h2>Lees ook</h2>
<ul><li><a href="{op}stadions/">Stadions per competitie</a></li><li><a href="{op}overstappen">Overstappen van Futbology naar Weddies</a></li></ul>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="De kaart van Weddies met wedstrijden in Londen"></div>')
    schrijf("en", hop, "What is groundhopping? A beginner’s guide", "Groundhopping means watching football at as many different grounds as you can. Find out what counts as a ground and how to get started.",
            "What is groundhopping?", "Groundhopping is the hobby of watching matches at as many different grounds as possible, and keeping track of where you’ve been.", """
<h2>What counts as a ground?</h2>
<p>Any stadium or pitch where you’ve watched a match. A packed Premier League stadium counts just as much as a non-league ground with a single stand.</p>
<h2>When can you tick it off?</h2>
<p>There’s no official rule. Most groundhoppers only count a ground once they’ve seen a match there, so a stadium tour doesn’t count. Some insist on the full ninety minutes, others are more relaxed. Pick your own rules and stick to them.</p>
<h2>How do you start?</h2>
<ol class="stappen">
<li><strong>Write down where you’ve already been.</strong> It’s often more than you think.</li>
<li><strong>Look close to home.</strong> Lower-league tickets are cheap, and you can often pay at the gate.</li>
<li><strong>Combine matches.</strong> Games on Friday, Saturday and Sunday can turn one weekend into three grounds.</li>
<li><strong>Set a goal.</strong> Try <a href="{op}en/grounds/the-92">The 92</a> or <a href="{op}en/grounds/bundesliga">every Bundesliga ground</a>.</li>
</ol>
<h2>How do you keep track?</h2>
<p>Use a notebook, a spreadsheet or an app. <a href="{op}en/">Weddies</a> is a free groundhopping app for iPhone: see matches near you on a map, log a visit in one tap and follow your progress through each league.</p>
<h2>Read next</h2>
<ul><li><a href="{op}en/grounds/">Grounds by league</a></li><li><a href="{op}en/switch-from-futbology">Switching from Futbology to Weddies</a></li></ul>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="The Weddies map with matches in London"></div>')
    schrijf("de", hop, "Was ist Groundhopping? Erklärung und Tipps", "Groundhopping heißt, Fußball in möglichst vielen Stadien zu sehen. Was als Ground zählt und wie du anfängst.",
            "Was ist Groundhopping?", "Beim Groundhopping besuchst du Spiele in möglichst vielen verschiedenen Stadien und hältst fest, wo du schon warst.", """
<h2>Was ist ein Ground?</h2>
<p>Ein Ground ist ein Stadion oder Sportplatz, auf dem du ein Spiel gesehen hast. Ein volles Bundesligastadion zählt genauso wie ein Platz mit nur einer Tribüne in der Oberliga.</p>
<h2>Wann zählt ein Besuch?</h2>
<p>Eine offizielle Regel gibt es nicht. Die meisten Groundhopper zählen einen Ground erst, wenn sie dort ein Spiel gesehen haben; eine Stadionführung reicht also nicht. Manche bestehen auf vollen neunzig Minuten, andere sehen das lockerer. Leg deine eigenen Regeln fest und bleib dabei.</p>
<h2>Wie fängst du an?</h2>
<ol class="stappen">
<li><strong>Schreib auf, wo du schon warst.</strong> Oft sind es mehr Grounds, als du denkst.</li>
<li><strong>Schau in deiner Nähe.</strong> In den unteren Ligen sind Karten günstig und oft noch an der Tageskasse zu haben.</li>
<li><strong>Kombiniere Spiele.</strong> Mit Spielen am Freitag, Samstag und Sonntag schaffst du drei Grounds an einem Wochenende.</li>
<li><strong>Setz dir ein Ziel.</strong> Zum Beispiel <a href="{op}de/stadien/bundesliga">alle Stadien der Bundesliga</a> oder <a href="{op}de/stadien/the-92">The 92</a> in England.</li>
</ol>
<h2>Wie hältst du deine Grounds fest?</h2>
<p>Im Notizbuch, in einer Tabelle oder in einer App. <a href="{op}de/">Weddies</a> ist eine kostenlose Groundhopping-App fürs iPhone: Du siehst Spiele in deiner Nähe auf einer Karte, trägst deinen Besuch mit einem Tipp ein und verfolgst deinen Fortschritt pro Liga.</p>
<h2>Weiterlesen</h2>
<ul><li><a href="{op}de/stadien/">Stadien nach Liga</a></li><li><a href="{op}de/wechsel-von-futbology">Von Futbology zu Weddies wechseln</a></li></ul>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="Die Weddies-Karte mit Spielen in London"></div>')

    schrijf("nl", over, "Overstappen van Futbology naar Weddies", "Neem je bezochte wedstrijden mee van Futbology naar Weddies met een CSV-bestand. Zo werkt het, en dit zijn de verschillen.",
            "Van Futbology naar Weddies", "Je hoeft niet opnieuw te beginnen. Exporteer je wedstrijden uit Futbology als CSV-bestand en haal ze binnen in Weddies.", """
<h2>Zo stap je over</h2>
<ol class="stappen">
<li>Open Futbology en ga naar je statistieken (<strong>Stats</strong>).</li>
<li>Tik op <strong>All my matches</strong> en daarna rechtsboven op <strong>Export</strong>.</li>
<li>Bewaar het CSV-bestand in Bestanden op je iPhone.</li>
<li>Open Weddies en importeer het bestand.</li>
<li>Loop je bezoeken na. Weddies kent 157 competities in zestien landen, dus niet elke wedstrijd wordt misschien herkend.</li>
</ol>
<p>Bewaar het CSV-bestand als reservekopie. De knoppen in Futbology kunnen na een update anders heten.</p>
<h2>Wanneer past Weddies bij je?</h2>
<ul>
<li>Je wilt snel zien welke wedstrijden er bij jou in de buurt zijn, op één kaart.</li>
<li>Je wilt zonder account beginnen, zonder reclame en zonder tracking.</li>
<li>Je wilt sfeer, eten en bier een cijfer geven en je bezoek delen als story.</li>
</ul>
<h2>Wanneer blijf je beter bij Futbology?</h2>
<ul>
<li>Je hebt een Android-telefoon. Weddies is er nu alleen voor iPhone; Android wordt in 2027 verwacht.</li>
<li>Je bezoekt vooral wedstrijden buiten de zestien landen in Weddies.</li>
</ul>
<p>Lukt het importeren niet? <a href="{op}support">Neem contact op</a>, dan kijken we mee.</p>
<p class="klein">Weddies is niet verbonden aan Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-logboek.webp" width="640" height="1387" alt="Het logboek in Weddies met de laatste bezoeken"></div>')
    schrijf("en", over, "Switch from Futbology to Weddies", "Bring your matches from Futbology to Weddies with a CSV file. Here’s how it works and how the apps differ.",
            "From Futbology to Weddies", "You don’t have to start from scratch. Export your matches from Futbology as a CSV file and bring them into Weddies.", """
<h2>How to switch</h2>
<ol class="stappen">
<li>Open Futbology and go to <strong>Stats</strong>.</li>
<li>Tap <strong>All my matches</strong>, then <strong>Export</strong> in the top right.</li>
<li>Save the CSV file to Files on your iPhone.</li>
<li>Open Weddies and import the file.</li>
<li>Check your visits. Weddies covers 157 leagues in sixteen countries, so some matches may not be recognised.</li>
</ol>
<p>Keep the CSV file as a backup. Button names in Futbology may change after an update.</p>
<h2>When is Weddies a good fit?</h2>
<ul>
<li>You want to see at a glance which matches are near you, on one map.</li>
<li>You want to start without an account, ads or tracking.</li>
<li>You want to rate the atmosphere, food and beer, and share your visit as a story.</li>
</ul>
<h2>When should you stay with Futbology?</h2>
<ul>
<li>You have an Android phone. Weddies is iPhone-only for now; Android is expected in 2027.</li>
<li>You mostly watch football outside the sixteen countries in Weddies.</li>
</ul>
<p>Import not working? <a href="{op}support">Get in touch</a> and we’ll help.</p>
<p class="klein">Weddies is not affiliated with Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-logboek.webp" width="640" height="1387" alt="The Weddies logbook with the latest visits"></div>')
    schrijf("de", over, "Von Futbology zu Weddies wechseln", "Nimm deine Spiele per CSV-Datei von Futbology zu Weddies mit. So geht’s, und das sind die Unterschiede.",
            "Von Futbology zu Weddies", "Du musst nicht von vorn anfangen. Exportiere deine Spiele aus Futbology als CSV-Datei und importiere sie in Weddies.", """
<h2>So wechselst du</h2>
<ol class="stappen">
<li>Öffne Futbology und geh zu deinen Statistiken (<strong>Stats</strong>).</li>
<li>Tippe auf <strong>All my matches</strong> und dann oben rechts auf <strong>Export</strong>.</li>
<li>Sichere die CSV-Datei in „Dateien“ auf deinem iPhone.</li>
<li>Öffne Weddies und importiere die Datei.</li>
<li>Prüfe deine Besuche. Weddies kennt 157 Ligen in sechzehn Ländern, deshalb werden vielleicht nicht alle Spiele erkannt.</li>
</ol>
<p>Behalte die CSV-Datei als Sicherung. Nach einem Update können die Schaltflächen in Futbology anders heißen.</p>
<h2>Wann passt Weddies zu dir?</h2>
<ul>
<li>Du willst auf einer Karte sofort sehen, welche Spiele in deiner Nähe stattfinden.</li>
<li>Du willst ohne Account, Werbung und Tracking starten.</li>
<li>Du willst Stimmung, Essen und Bier bewerten und deinen Besuch als Story teilen.</li>
</ul>
<h2>Wann bleibst du besser bei Futbology?</h2>
<ul>
<li>Du hast ein Android-Handy. Weddies gibt es bisher nur fürs iPhone; Android wird 2027 erwartet.</li>
<li>Du siehst vor allem Spiele außerhalb der sechzehn Länder in Weddies.</li>
</ul>
<p>Der Import klappt nicht? <a href="{op}support">Schreib uns</a>, wir helfen dir.</p>
<p class="klein">Weddies steht in keiner Verbindung zu Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-logboek.webp" width="640" height="1387" alt="Das Weddies-Logbuch mit den letzten Besuchen"></div>')


if "--ophalen" in sys.argv:
    ophalen()
    logos_ophalen()
vaste_paginas()
if DATA.exists():
    stadionpaginas(goed(json.loads(DATA.read_text(encoding="utf-8"))))
subprocess.run([sys.executable, str(ROOT / "scripts" / "maak-talen.py")], check=True)
