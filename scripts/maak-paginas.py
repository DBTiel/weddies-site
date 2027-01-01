#!/usr/bin/env python3
"""Maakt de inhoudspagina's in NL, EN en DE: groundhopping, overstappen van Futbology en de stadions per competitie.

  python3 scripts/maak-paginas.py --ophalen   # eerst verse data van weddies-data halen (naar data/stadions.json)
  python3 scripts/maak-paginas.py             # alleen de pagina's opnieuw maken

De GitHub Action `.github/workflows/stadions.yml` draait dit elke dag. Pagina's niet met de hand wijzigen:
pas de teksten hier aan. Draait aan het eind ook maak-talen.py (en/, de/ en sitemap.xml).
"""
import html, io, json, math, re, subprocess, sys, urllib.request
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
    492: ("tweede-divisie", "Tweede Divisie", "nl"), 92: ("derde-divisie", "Derde Divisie", "nl"),
    144: ("jupiler-pro-league", "Jupiler Pro League", "be"), 145: ("challenger-pro-league", "Challenger Pro League", "be"),
    39: ("premier-league", "Premier League", "eng"), 40: ("championship", "Championship", "eng"),
    41: ("league-one", "League One", "eng"), 42: ("league-two", "League Two", "eng"),
    43: ("national-league", "National League", "eng"), 50: ("national-league-north", "National League North", "eng"),
    51: ("national-league-south", "National League South", "eng"),
    78: ("bundesliga", "Bundesliga", "de"), 79: ("2-bundesliga", "2. Bundesliga", "de"), 80: ("3-liga", "3. Liga", "de"),
    84: ("regionalliga-nord", "Regionalliga Nord", "de"), 85: ("regionalliga-nordost", "Regionalliga Nordost", "de"),
    87: ("regionalliga-west", "Regionalliga West", "de"), 86: ("regionalliga-suedwest", "Regionalliga Südwest", "de"),
    83: ("regionalliga-bayern", "Regionalliga Bayern", "de"),
    179: ("scottish-premiership", "Scottish Premiership", "sco"), 180: ("scottish-championship", "Scottish Championship", "sco"),
    183: ("scottish-league-one", "Scottish League One", "sco"), 184: ("scottish-league-two", "Scottish League Two", "sco"),
    730: ("highland-league", "Highland League", "sco"),
    61: ("ligue-1", "Ligue 1", "fr"), 62: ("ligue-2", "Ligue 2", "fr"),
    140: ("la-liga", "La Liga", "es"), 141: ("segunda-division", "Segunda División", "es"),
    135: ("serie-a", "Serie A", "it"), 136: ("serie-b", "Serie B", "it"),
    119: ("superliga", "Superliga", "dk"), 94: ("primeira-liga", "Primeira Liga", "pt"),
    218: ("austrian-bundesliga", "Bundesliga", "at"), 207: ("swiss-super-league", "Super League", "ch"),
    106: ("ekstraklasa", "Ekstraklasa", "pl"), 345: ("czech-first-league", "Chance Liga", "cz"),
    113: ("allsvenskan", "Allsvenskan", "se"), 103: ("eliteserien", "Eliteserien", "no"),
}
# Namen die zonder land verwarrend zijn, per taal
NAAM = {
    218: {"nl": "Oostenrijkse Bundesliga", "en": "Austrian Bundesliga", "de": "Österreichische Bundesliga"},
    207: {"nl": "Zwitserse Super League", "en": "Swiss Super League", "de": "Schweizer Super League"},
    119: {"nl": "Deense Superliga", "en": "Danish Superliga", "de": "Dänische Superliga"},
    345: {"nl": "Tsjechische Eerste Liga", "en": "Czech First League", "de": "Tschechische Erste Liga"},
}
KALENDERJAAR = ("se", "no")  # hier is een seizoen één kalenderjaar
LANDCODE = {"eng": "GB", "sco": "GB"}  # voor structured data; de rest is de landsleutel in hoofdletters


def cnaam(cid, taal):
    return NAAM.get(cid, {}).get(taal, COMPETITIES[cid][1])


ZOEK_CLUBS = {"championship", "national-league-north", "national-league-south"}
THE_92 = (39, 40, 41, 42)
LAND = {
    "nl": {"nl": "Nederland", "be": "België", "eng": "Engeland", "de": "Duitsland", "sco": "Schotland", "fr": "Frankrijk", "es": "Spanje", "it": "Italië", "dk": "Denemarken", "pt": "Portugal", "at": "Oostenrijk", "ch": "Zwitserland", "pl": "Polen", "cz": "Tsjechië", "se": "Zweden", "no": "Noorwegen"},
    "en": {"nl": "the Netherlands", "be": "Belgium", "eng": "England", "de": "Germany", "sco": "Scotland", "fr": "France", "es": "Spain", "it": "Italy", "dk": "Denmark", "pt": "Portugal", "at": "Austria", "ch": "Switzerland", "pl": "Poland", "cz": "the Czech Republic", "se": "Sweden", "no": "Norway"},
    "de": {"nl": "den Niederlanden", "be": "Belgien", "eng": "England", "de": "Deutschland", "sco": "Schottland", "fr": "Frankreich", "es": "Spanien", "it": "Italien", "dk": "Dänemark", "pt": "Portugal", "at": "Österreich", "ch": "der Schweiz", "pl": "Polen", "cz": "Tschechien", "se": "Schweden", "no": "Norwegen"},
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
    "Ijsselmeervogels": "IJsselmeervogels", "PAU": "Pau", "RED Star FC 93": "Red Star FC", "Saint Etienne": "Saint-Étienne", "Montbeliard": "Montbéliard",
    "GIL Vicente": "Gil Vicente", "Famalicao": "Famalicão", "Vila Nova de Famalicao": "Vila Nova de Famalicão", "Estadio Municipal de Famalicao": "Estádio Municipal de Famalicão",
    "Maritimo": "Marítimo", "Academico Viseu": "Académico de Viseu", "Moreira de Conegos": "Moreira de Cónegos",
    "Cadiz": "Cádiz", "Almeria": "Almería", "Cordoba": "Córdoba", "Leganes": "Leganés", "Sporting Gijon": "Sporting Gijón", "Gijon": "Gijón", "Castellon": "Castellón",
    "Sudtirol": "Südtirol", "Brondby": "Brøndby", "FC Nordsjaelland": "FC Nordsjælland", "Sonderjyske": "Sønderjyske",
    "FC ST. Gallen": "FC St. Gallen", "FC Zurich": "FC Zürich", "Zurich": "Zürich", "Stade de la Tuiliere": "Stade de la Tuilière",
    "Austria Vienna": "Austria Wien", "Rapid Vienna": "Rapid Wien", "Lask Linz": "LASK", "Reed": "Ried im Innkreis",
    "Krakow": "Kraków", "Cracovia Krakow": "Cracovia", "Wisla Krakow": "Wisła Kraków", "Lodz": "Łódź", "Poznan": "Poznań", "Lech Poznan": "Lech Poznań", "Stadion Poznan": "Stadion Poznań",
    "Slask Wroclaw": "Śląsk Wrocław", "Wroclaw": "Wrocław", "Gornik Zabrze": "Górnik Zabrze", "Bialystok": "Białystok", "Wisla Plock": "Wisła Płock", "Plock": "Płock",
    "Pogon Szczecin": "Pogoń Szczecin", "Zaglebie Lubin": "Zagłębie Lubin", "KGHM Zaglebie Arena": "KGHM Zagłębie Arena",
    "Plzen": "Plzeň", "Hradec Kralove": "Hradec Králové", "Uherske Hradiste": "Uherské Hradiště", "Zlin": "Zlín", "Mlada Boleslav": "Mladá Boleslav",
}
# Clubs waarvan de plaats in de brondata ontbreekt of niet klopt
PLAATS_CLUB = {"Standard Liège": "Liège", "AFC Amsterdam": "Amsterdam", "Barendrecht": "Barendrecht", "Sparta Rotterdam II": "Rotterdam",
               "King's Lynn Town": "King's Lynn", "Scarborough Athletic": "Scarborough", "Spalding United": "Spalding", "Harborough Town": "Market Harborough",
               "Chelmsford City": "Chelmsford", "Truro City": "Truro", "Billericay Town": "Billericay", "Walton & Hersham": "Walton-on-Thames",
               "Weston-super-Mare": "Weston-super-Mare", "Raków Częstochowa": "Częstochowa"}
# Plaatsnamen per taal (sleutel = naam in de brondata)
PLAATS = {
    "nl": {"Vienna": "Wenen", "Warsaw": "Warschau", "Prague": "Praag", "Lisbon": "Lissabon", "Copenhagen": "Kopenhagen", "Geneva": "Genève", "Antwerp": "Antwerpen", "Bruges": "Brugge", "The Hague": "Den Haag", "Brussels": "Brussel", "Liège": "Luik", "Cologne": "Keulen", "Munich": "München", "Nuremberg": "Neurenberg", "London": "Londen",
           "Milan": "Milaan", "Turin": "Turijn", "Venice": "Venetië", "Naples": "Napels", "Genoa": "Genua", "Lille": "Rijsel", "Strasbourg": "Straatsburg"},
    "en": {"Den Haag": "The Hague", "Brugge": "Bruges", "Gent": "Ghent", "Sevilla": "Seville", "Hannover": "Hanover"},
    "de": {"Vienna": "Wien", "Warsaw": "Warschau", "Prague": "Prag", "Lisbon": "Lissabon", "Copenhagen": "Kopenhagen", "Geneva": "Genf", "Antwerp": "Antwerpen", "Bruges": "Brügge", "The Hague": "Den Haag", "Brussels": "Brüssel", "Brugge": "Brügge", "Liège": "Lüttich", "Cologne": "Köln", "Munich": "München", "Nuremberg": "Nürnberg",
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
TIJDZONE = {"pt": "Europe/Lisbon", "eng": "Europe/London", "sco": "Europe/London"}
PAD = {
    "nl": {"thuis": "", "hop": "groundhopping", "over": "overstappen", "std": "stadions/", "ons": "over-ons"},
    "en": {"thuis": "en/", "hop": "en/groundhopping", "over": "en/switch-from-futbology", "std": "en/grounds/", "ons": "en/about"},
    "de": {"thuis": "de/", "hop": "de/groundhopping", "over": "de/wechsel-von-futbology", "std": "de/stadien/", "ons": "de/ueber-uns"},
}
# Aantal competities in de app: totaal en per land (zelfde cijfers als op de voorpagina)
IN_APP, IN_APP_LAND = 157, {"nl": 4, "be": 6, "de": 22, "eng": 11, "sco": 6, "fr": 6, "es": 27, "it": 14, "dk": 4, "pt": 7, "at": 6, "ch": 6, "pl": 7, "cz": 11, "se": 10, "no": 10}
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
    p = PLAATS_CLUB.get(c["club"]) or c["plaats"]
    return PLAATS[taal].get(p, p)


def ophalen():
    """Per club het stadion waar de meeste thuiswedstrijden zijn, plus de eerstvolgende wedstrijden."""
    oud = json.loads(DATA.read_text(encoding="utf-8"))["competities"] if DATA.exists() else {}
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
        # Alleen competities waarvan we elk stadion kennen: een halve lijst helpt niemand. Was hij eerder wel compleet, dan blijft die staan.
        if len(clubs) < len(info["clubs"]):
            print(f"{COMPETITIES[cid][1]}: {len(clubs)} van de {len(info['clubs'])} stadions bekend, {'oude lijst blijft' if str(cid) in oud else 'geen pagina'}")
            if str(cid) in oud:
                uit[str(cid)] = oud[str(cid)]
            continue
        uit[str(cid)] = {
            "seizoen": info["seizoen"], "clubs": sorted(clubs, key=lambda c: c["club"].lower()),
            "komend": [{"aftrap": m["aftrap"], "thuis": goed(m["thuis"]["naam"]), "thuis_id": m["thuis"]["id"], "uit": goed(m["uit"]["naam"]), "uit_id": m["uit"]["id"],
                        "stadion": goed(m.get("stadion", ""))} for m in komend[:8]]}
    if len(uit) < 20:
        sys.exit("Te weinig competities gevonden: de oude pagina's blijven staan.")
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps({"op": nu.astimezone(ZoneInfo("Europe/Amsterdam")).date().isoformat(), "competities": uit},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def klein(b):
    """Logo verkleinen naar 120 pixels (met Pillow; zonder Pillow blijft het origineel staan)."""
    try:
        from PIL import Image
    except ImportError:
        return b
    im, uit = Image.open(io.BytesIO(b)).convert("RGBA"), io.BytesIO()
    im.thumbnail((120, 120))
    im.quantize(128, method=Image.Quantize.FASTOCTREE).save(uit, format="PNG", optimize=True)
    return min(uit.getvalue(), b, key=len)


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
                    f.write_bytes(klein(b))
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


# Jaartal in de voettekst: de dagelijkse taak zet het op 1 januari vanzelf goed
for f in ROOT.rglob("*.html"):
    oud = f.read_text(encoding="utf-8")
    nieuw = re.sub(r"© 20\d\d Weddies", f"© {datetime.now(ZoneInfo('Europe/Amsterdam')).year} Weddies", oud)
    if nieuw != oud:
        f.write_text(nieuw, encoding="utf-8")

SUPPORT = (ROOT / "support.html").read_text(encoding="utf-8")
KOP = re.search(r'(<div class="kaartlaag".*?)<main class="pag">', SUPPORT, re.S).group(1)
VOET = re.search(r'<footer class="voet">.*?</footer>', SUPPORT, re.S).group(0)
SCRIPTS = "".join(re.findall(r'<script src="[^"]+"></script>\n', SUPPORT)) + '<script src="downloadbalk.js?v=2"></script>\n'
CSS = re.search(r'style\.css\?v=\d+', SUPPORT).group(0)


def schrijf(taal, paden, titel, omschrijving, h1, intro, inhoud, kruimel=None, beeld="", vlag=None, segment="", ld_extra=(), datum_=None):
    """paden: adres per taal. Schrijft één pagina met kop, voet, canonical en hreflang."""
    pad, g = paden[taal], gedeeld(taal)
    if "<section" not in inhoud:
        inhoud = f'<section class="pag-sectie"><div class="pag-in artikel">{inhoud}</div></section>'
    op = "../" * pad.count("/")
    adres = lambda p: SITE + p

    def lokaal(stuk):
        stuk = re.sub(r'(<(\w+)\b[^>]*\bdata-t="(\w+)"[^>]*>)([^<]*)(</\2>)', lambda m: m[1] + esc(g.get(m[3], m[4])) + m[5], stuk)
        stuk = re.sub(r'<a ([^>]*?)href="[^"]*"([^>]*?)data-pad="(\w+)"', lambda m: f'<a {m[1]}href="{op}{PAD[taal][m[3]]}"{m[2]}data-pad="{m[3]}"', stuk)
        stuk = re.sub(r'href="\./(#functies|#android)?"', lambda m: f'href="{(op + PAD[taal]["thuis"]) or "./"}{m[1] or ""}"', stuk)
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
    ld += ld_extra
    if datum_:
        ld[0]["dateModified"] = datum_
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
<meta property="og:type" content="article">{chr(10) + f'<meta property="article:modified_time" content="{datum_}">' if datum_ else ""}
<meta property="og:site_name" content="Weddies">
<meta property="og:title" content="{esc(titel)}">
<meta property="og:description" content="{esc(omschrijving)}">
<meta property="og:image" content="{SITE}img/og.jpg">
<meta property="og:url" content="{adres(pad)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="apple-itunes-app" content="app-id=6825059918">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>
<script>
(function (d) {{
  d.classList.add("js");
  // Thema: eigen keuze, anders de instelling van het apparaat, anders donker (thema.js doet de knoppen)
  var t; try {{ t = localStorage.getItem("thema"); }} catch (e) {{}}
  if (t !== "licht" && t !== "donker") t = window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches ? "licht" : "donker";
  d.setAttribute("data-thema", t);
}})(document.documentElement);
</script>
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
        uit.append(f'<li id="c{c.get("id")}">{logo(c.get("id"), c["club"])}<span class="wat"><strong>{esc(c["stadion"])}</strong><span>{esc(c["club"])}</span>'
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


# ---------- Kaart met alle stadions van een competitie ----------
LAGEN = json.loads((ROOT / "data" / "landen.json").read_text(encoding="utf-8"))
EIGEN = {"eng": ("eng", "wal"), "sco": ("sco",)}  # Welshe clubs spelen in de Engelse competities
PUNTEN = json.loads((ROOT / "data" / "coordinaten.json").read_text(encoding="utf-8"))["clubs"]
KAARTTEKST = {
    "nl": dict(kop="Kaart: alle stadions {van} {jaar}", tip="Tik op een club voor het stadion en de volgende thuiswedstrijd.", inz="Inzoomen", uitz="Uitzoomen", heel="Hele kaart", groep="stadions, zoom in", eiland="Canarias",
               bron="Kaartgegevens: Natural Earth, GeoNames, Wikidata en © OpenStreetMap-bijdragers", app="Alle wedstrijden bij jou in de buurt zie je op de kaart in Weddies.", knop="Download gratis"),
    "en": dict(kop="Map of all {van} stadiums {jaar}", tip="Tap a club to see its ground and next home match.", inz="Zoom in", uitz="Zoom out", heel="Whole map", groep="grounds, zoom in", eiland="Canarias",
               bron="Map data: Natural Earth, GeoNames, Wikidata and © OpenStreetMap contributors", app="Every match near you is on the map in Weddies.", knop="Get the app"),
    "de": dict(kop="Karte: alle Stadien {van} {jaar}", tip="Tippe auf einen Verein für Stadion und nächstes Heimspiel.", inz="Vergrößern", uitz="Verkleinern", heel="Ganze Karte", groep="Stadien, vergrößern", eiland="Canarias",
               bron="Kartendaten: Natural Earth, GeoNames, Wikidata und © OpenStreetMap-Mitwirkende", app="Alle Spiele in deiner Nähe siehst du auf der Karte in Weddies.", knop="Zur App"),
}


def knip(ring, x0, y0, x1, y1):
    """Een ring afsnijden op een rechthoek (Sutherland-Hodgman)."""
    for as_, grens, binnen in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        uit = []
        for i, b in enumerate(ring):
            a = ring[i - 1]
            ia, ib = (a[as_] - grens) * binnen >= 0, (b[as_] - grens) * binnen >= 0
            if ia != ib:
                t = (grens - a[as_]) / (b[as_] - a[as_])
                uit.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            if ib:
                uit.append(b)
        ring = uit
    return ring


def knip_lijn(lijn, x0, y0, x1, y1):
    """Een lijn opknippen in de stukken die (deels) binnen de rechthoek liggen."""
    stukken, nu = [], []
    for a, b in zip(lijn, lijn[1:]):
        if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1:
            if nu:
                stukken.append(nu)
            nu = []
        else:
            nu = (nu or [a]) + [b]
    return stukken + ([nu] if nu else [])


def pad(punten, dicht):
    """SVG-pad met hele tienden en relatieve stappen: dat scheelt de helft in bestandsgrootte."""
    d, vorig = "", None
    for i, (x, y) in enumerate(punten):
        p = (round(x * 10), round(y * 10))
        if vorig is None:
            d = f"M{p[0]} {p[1]}l"
        elif abs(p[0] - vorig[0]) + abs(p[1] - vorig[1]) >= 5 or (i == len(punten) - 1 and not dicht and p != vorig):
            d += f"{p[0] - vorig[0]} {p[1] - vorig[1]} "
        else:
            continue
        vorig = p
    return "" if d.count(" ") < (4 if dicht else 2) else d.strip().replace(" -", "-") + ("z" if dicht else "")


def stadionkaart(clubs, taal, land, slug, van, jaar):
    """Kaart met elke club op zijn plek. De landsgrenzen staan in img/kaart/<slug>.svg, de clubs zijn links naar de lijst; kaart.js maakt hem zoombaar."""
    if any(str(c.get("id")) not in PUNTEN for c in clubs):
        print(f"Geen kaart voor {slug}: coördinaten ontbreken in data/coordinaten.json van", ", ".join(c["club"] for c in clubs if str(c.get("id")) not in PUNTEN))
        return ""
    t = KAARTTEKST[taal]
    mx, my = lambda lon: math.radians(lon), lambda lat: -math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    plek = {c["id"]: (mx(PUNTEN[str(c["id"])][1]), my(PUNTEN[str(c["id"])][0])) for c in clubs}
    ver = [i for i, p in plek.items() if p[0] < mx(-12)]  # Canarische Eilanden: apart vakje, anders wordt Spanje piepklein
    xs, ys = zip(*(p for i, p in plek.items() if i not in ver))
    b, h = max(xs) - min(xs), max(ys) - min(ys)
    rand = .11 * max(b, h)
    b, h = b + 2 * rand, h + 2 * rand
    b, h = max(b, h / 1.25), max(h, b * .8)
    x0, y0 = (min(xs) + max(xs) - b) / 2, (min(ys) + max(ys) - h) / 2
    H = round(1000 * h / b)
    naar = lambda p: ((p[0] - x0) / b * 1000, (p[1] - y0) / h * H)
    punten = lambda rij: [naar((mx(rij[i] / 1e4), my(rij[i + 1] / 1e4))) for i in range(0, len(rij), 2)]
    kader = (-20, -20, 1020, H + 20)
    vlak = lambda ringen: "".join(pad(knip(punten(r), *kader), True) for r in ringen)
    lijn = lambda rijen: "".join(pad(d, False) for r in rijen for d in knip_lijn(punten(r), *kader))
    thuis = EIGEN.get(land, (land,))
    land2 = "gb" if land in EIGEN else land
    graden = b / math.radians(1)  # breedte van de kaart in lengtegraden: hoe kleiner het gebied, hoe meer rivieren
    lagen = {"b": vlak(r for k, v in LAGEN["landen"].items() if k not in thuis for r in v), "e": vlak(r for k in thuis for r in LAGEN["landen"][k]),
             "u": vlak(LAGEN["steden"]), "m": vlak(LAGEN["meren"]), "r": lijn(r for n, r in LAGEN["rivieren"] if n <= (12 if graden < 9 else 10)),
             "g": lijn(r for v in LAGEN["regios"].values() for r in v), "w": lijn(r for n, r in LAGEN["wegen"])}
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {H}">'
           + "".join(f'<path id="{i}" transform="scale(.1)" vector-effect="non-scaling-stroke" fill-rule="evenodd" d="{d}"/>' for i, d in lagen.items()) + "</svg>\n")
    f = ROOT / "img" / "kaart" / f"{slug}.svg"
    f.parent.mkdir(exist_ok=True)
    if not f.exists() or f.read_text(encoding="utf-8") != svg:
        f.write_text(svg, encoding="utf-8")
    spelden = []
    for c in sorted(clubs, key=lambda c: plek[c["id"]][1]):
        if c["id"] in ver:
            x, y = 40 + 160 * (ver.index(c["id"]) + .5) / len(ver), H - 78
        else:
            x, y = naar(plek[c["id"]])
        spelden.append(f'<a class="speld" href="#c{c["id"]}" style="left:{x / 10:.3f}%;top:{y / H * 100:.3f}%" aria-label="{esc(c["club"])}, {esc(c["stadion"])}">{logo(c["id"], c["club"])}</a>')
    vak = f'<span class="eilanden" style="left:3%;bottom:{30 / H * 100:.2f}%;width:18%;height:{96 / H * 100:.2f}%"><small>{t["eiland"]}</small></span>' if ver else ""
    kop = t["kop"].format(van=van, jaar=jaar).strip()
    lagen = "".join(f'<use class="{k}" href="{{op}}img/kaart/{slug}.svg?v=2#{i}"/>' for k, i in (("buren", "b"), ("eigen", "e"), ("bebouwd", "u"), ("rivier", "r"), ("meer", "m"), ("regio", "g"), ("weg", "w")))
    # Plaatsnamen: de grootste eerst, kaart.js laat zien wat er bij het zoomniveau past
    namen = []
    for code, rijen in LAGEN["plaatsen"].items():
        for rij in rijen:
            x, y = naar((mx(rij[4]), my(rij[3])))
            if 0 < x < 1000 and 0 < y < H and (code == land2 or rij[5] > 250000):
                namen.append((rij[5], rij[TALEN.index(taal)], x, y))
    namen = "".join(f'<span class="plaats{" groot" if n > 400000 else ""}" style="left:{x / 10:.2f}%;top:{y / H * 100:.2f}%" hidden>{esc(naam)}</span>' for n, naam, x, y in sorted(namen, reverse=True)[:110])
    return (f'<section class="pag-sectie" id="kaart"><div class="pag-in"><h2>{kop}</h2><div class="kaartblok" data-groep="{t["groep"]}">'
            f'<div class="sk-venster" style="aspect-ratio:1000/{H}"><div class="sk-blad"><svg viewBox="0 0 1000 {H}" role="img" aria-label="{esc(kop)}">{lagen}</svg><div aria-hidden="true">{namen}</div>{vak}{"".join(spelden)}</div>'
            f'<div class="sk-knoppen" hidden><button type="button" data-zoom="in" aria-label="{t["inz"]}">+</button><button type="button" data-zoom="uit" aria-label="{t["uitz"]}">−</button><button type="button" data-zoom="heel" aria-label="{t["heel"]}">⤢</button></div></div>'
            f'<div class="sk-onder"><div class="sk-info" aria-live="polite"><p>{t["tip"]}</p></div><p class="sk-app">{t["app"]} <a href="{STORE}">{t["knop"]}</a></p></div></div>'
            f'<p class="noot">{t["bron"]}.</p></div></section><script src="{{op}}kaart.js?v=2" defer></script>')


def sectie(kop, inhoud, klasse=""):
    return f'<section class="pag-sectie {klasse}"><div class="pag-in"><h2>{kop}</h2>\n{inhoud}\n</div></section>'


def grounds(clubs):
    return len({(c["stadion"], c["plaats"]) for c in clubs})


def past(*opties, maximum=60):
    """De eerste titel die volledig in de zoekresultaten past, anders de kortste."""
    return next((o for o in opties if len(o) <= maximum), min(opties, key=len))


def opsomming(rij, taal):
    en = {"nl": "en", "en": "and", "de": "und"}[taal]
    return rij[0] if len(rij) == 1 else ", ".join(rij[:-1]) + f" {en} {rij[-1]}"


def weetjes(c, taal, naam, jaar, n, g):
    """Antwoorden op vragen die groundhoppers zoeken, berekend uit de stadionlijst."""
    per_plaats, per_stadion = {}, {}
    for x in c["clubs"]:
        if plaats(x, taal):
            per_plaats.setdefault(plaats(x, taal), []).append(x["club"])
        per_stadion.setdefault((x["stadion"], x["plaats"]), []).append(x["club"])
    steden = sorted(((p, v) for p, v in per_plaats.items() if len(v) > 1), key=lambda x: (-len(x[1]), x[0]))[:5]
    samen = [(s, v) for (s, _), v in per_stadion.items() if len(v) > 1]
    v = []
    v.append({"nl": (f"Hoeveel stadions telt de {naam}?", f"In {jaar} spelen er {n} clubs in {g} verschillende stadions. Heb je ze allemaal bezocht, dan is de competitie compleet."),
              "en": (f"How many stadiums are there in the {naam}?", f"In {jaar} there are {n} clubs playing at {g} different grounds. Visit them all and you’ve completed the league."),
              "de": (f"Wie viele Stadien gibt es ({naam})?", f"In der Saison {jaar} spielen {n} Vereine in {g} verschiedenen Stadien. Hast du alle besucht, ist die Liga komplett.")}[taal])
    if steden:
        rij = "; ".join(f"{p} ({opsomming(cl, taal)})" for p, cl in steden)
        v.append({"nl": ("In welke steden kun je meerdere grounds combineren?", f"Meer dan één club vind je in {rij}. Handig voor een weekend met twee wedstrijden."),
                  "en": ("Which cities let you combine several grounds?", f"You’ll find more than one club in {rij}. Handy for a weekend with two matches."),
                  "de": ("In welchen Städten kannst du mehrere Grounds verbinden?", f"Mehr als einen Verein findest du in {rij}. Praktisch für ein Wochenende mit zwei Spielen.")}[taal])
    if samen:
        rij = "; ".join(f"{s} ({opsomming(cl, taal)})" for s, cl in samen)
        v.append({"nl": ("Welke clubs delen een stadion?", f"{rij}. Dat telt voor de meeste hoppers als één ground."),
                  "en": ("Which clubs share a stadium?", f"{rij}. Most hoppers count that as one ground."),
                  "de": ("Welche Vereine teilen sich ein Stadion?", f"{rij}. Für die meisten Hopper zählt das als ein Ground.")}[taal])
    kop = {"nl": "Goed om te weten", "en": "Good to know", "de": "Gut zu wissen"}[taal]
    lees = {"nl": ("Nieuw met grounds verzamelen? Lees", "wat groundhopping is"), "en": ("New to collecting grounds? Read", "what groundhopping is"), "de": ("Neu beim Sammeln von Grounds? Lies,", "was Groundhopping ist")}[taal]
    return sectie(kop, '<div class="weetjes">' + "".join(f"<div><h3>{esc(a)}</h3><p>{esc(b)}</p></div>" for a, b in v)
                  + f'</div><p class="noot">{lees[0]} <a href="{{op}}{PAD[taal]["hop"]}">{lees[1]}</a>.</p>')


def ld_stadions(c, taal, land, kop, naam):
    """Structured data: de stadionlijst en de eerstvolgende wedstrijden, precies zoals ze op de pagina staan."""
    code = LANDCODE.get(land, land.upper())
    def stadion(s, p):
        return {"@type": "StadiumOrArena", "name": s, "address": {"@type": "PostalAddress", **({"addressLocality": p} if p else {}), "addressCountry": code}}
    uniek = {}
    for x in c["clubs"]:
        uniek.setdefault((x["stadion"], x["plaats"]), x)
    thuis = {x["club"]: plaats(x, taal) for x in c["clubs"]}
    uit = [{"@type": "ItemList", "name": kop, "numberOfItems": len(uniek), "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "item": stadion(x["stadion"], plaats(x, taal))} for i, x in enumerate(uniek.values())]}]
    for m in c["komend"]:
        if m["stadion"]:
            ploeg = lambda n: {"@type": "SportsTeam", "name": n}
            uit.append({"@type": "SportsEvent", "name": f'{m["thuis"]} – {m["uit"]}', "description": f'{naam}: {m["thuis"]} – {m["uit"]}', "sport": "Football", "startDate": m["aftrap"],
                        "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                        "location": stadion(m["stadion"], thuis.get(m["thuis"], "")), "homeTeam": ploeg(m["thuis"]), "awayTeam": ploeg(m["uit"])})
    return uit


def stadionpaginas(d):
    comps = {int(k): v for k, v in d["competities"].items()}
    dag = datetime.fromisoformat(d["op"])
    vakken = [("the-92", "The 92", "eng")] + [COMPETITIES[c] for c in COMPETITIES if c in comps]
    slug_id = {v[0]: k for k, v in COMPETITIES.items()}
    label = lambda x, n, taal: cnaam(slug_id[x], taal) if x in slug_id else n
    top = {v: next(x for x, _, w in vakken[1:] if w == v) for _, _, v in vakken}  # hoogste divisie per land

    def segment(taal, slug, land):
        """Wisselknop naar de andere competities in hetzelfde land."""
        rij = [(x, n) for x, n, v in vakken if v == land]
        if len(rij) < 2:
            return ""
        return '<nav class="segment">' + "".join(f'<a href="{{op}}{PAD[taal]["std"]}{x}"{" aria-current=" + chr(34) + "page" + chr(34) if x == slug else ""}>{label(x, n, taal)}</a>' for x, n in rij) + "</nav>"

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
            f'<li><a href="{{op}}{PAD[taal]["std"]}{x}"><img class="vlag" src="{{op}}img/vlag/{v}.svg" alt="" width="24" height="16">{label(x, n, taal)}</a></li>'
            for x, n, v in vakken if v != eigen and x == top[v]) + f'<li><a href="{{op}}{PAD[taal]["std"]}">{T[taal]["alle"]}</a></li></ul>'

    voet = lambda taal, niet: (f'<section class="pag-sectie"><div class="pag-in">{melding(taal, next(v for x, _, v in vakken if x == niet))}</div></section>'
                               + sectie(T[taal]["meer"], links(taal, niet)))
    noot = lambda taal: f'<p class="noot">{T[taal]["tijden"]} {T[taal]["bij"]} {datum(dag, taal, True)}.</p>'
    kruimel = lambda taal, naam, pad: [("Weddies", PAD[taal]["thuis"]), (T[taal]["alle"], PAD[taal]["std"]), (naam, pad)]

    for cid, c in comps.items():
        slug, _, land = COMPETITIES[cid]
        paden = {t: PAD[t]["std"] + slug for t in TALEN}
        jaar = str(c["seizoen"]) if land in KALENDERJAAR else f'{c["seizoen"]}/{(c["seizoen"] + 1) % 100:02d}'
        n, g = len(c["clubs"]), grounds(c["clubs"])
        for taal in TALEN:
            L, naam = LAND[taal][land], cnaam(cid, taal)
            titel, oms, h1, intro, kop = {
                "nl": (past(f"{naam}: alle stadions {jaar} op een rij | Weddies", f"{naam}: alle stadions {jaar} | Weddies"),
                       f"Alle {n} clubs in de {naam} {jaar} met stadion, plaats en volgende thuiswedstrijd. Kies je volgende ground en vink hem af.",
                       f"Alle stadions van de {naam}", f"De {naam} in {L} telt in {jaar} {n} clubs. Hier vind je van elke club het stadion, de plaats en de volgende thuiswedstrijd.", f"Stadions in de {naam} {jaar}"),
                "en": (past(f"{naam} stadiums {jaar}: every ground listed | Weddies", f"{naam} stadiums {jaar} | Weddies"),
                       f"All {n} {naam} clubs in {jaar} with their stadium, location and next home match. Pick your next ground and tick it off.",
                       f"Every {naam} ground", f"The {naam} in {L} has {n} clubs in {jaar}. Here is each club’s stadium, where it is and the next home match.", f"{naam} stadiums {jaar}"),
                "de": (past(f"{naam}: alle Stadien {jaar} im Überblick | Weddies", f"{naam}: alle Stadien {jaar} | Weddies"),
                       f"Alle {n} Vereine: {naam} {jaar} mit Stadion, Ort und nächstem Heimspiel. Finde deinen nächsten Ground und hake ihn ab.",
                       f"Alle Stadien: {naam}", f"In der Saison {jaar} spielen {n} Vereine in dieser Liga in {L}. Hier findest du zu jedem Verein Stadion, Ort und nächstes Heimspiel.", f"Stadien {jaar}"),
            }[taal]
            if taal == "en" and slug in ZOEK_CLUBS:  # hier zoeken mensen op "clubs" en "list", niet op "stadiums"
                titel = past(f"{naam} clubs {jaar}: all {n} teams and grounds | Weddies", f"{naam} clubs {jaar}: all {n} teams and grounds", f"{naam} {jaar}: all {n} clubs and grounds")
                oms = f"List of all {n} {naam} clubs in {jaar}: every team’s stadium, where it is and the next home match. Free, updated daily."
                h1 = f"All {n} {naam} clubs and grounds"
            k = c["komend"]
            zij = f'<aside><h2>{T[taal]["straks"]}</h2>{schema(k[1:], taal, land)}</aside>' if len(k) > 1 else ""
            van = {"nl": f"van de {naam}", "en": naam, "de": f"der {naam}" if land in ("de", "at") else naam}[taal]
            inhoud = (stadionkaart(c["clubs"], taal, land, slug, van, jaar)
                      + f'<section class="pag-sectie"><div class="pag-in twee"><div><h2>{kop}</h2>{lijst(c["clubs"], taal, land)}{noot(taal)}</div>{zij}</div></section>'
                      + weetjes(c, taal, naam, jaar, n, g) + voet(taal, slug))
            beeld = volgende_kaart(k[0], taal, land, naam) if k else kaartbeeld(taal, land, L)
            schrijf(taal, paden, titel, oms, h1, intro, inhoud, kruimel(taal, naam, paden[taal]), beeld, land, segment(taal, slug, land),
                    ld_extra=ld_stadions(c, taal, land, kop, naam), datum_=d["op"])

    # The 92
    paden = {t: PAD[t]["std"] + "the-92" for t in TALEN}
    if all(c in comps for c in THE_92):
        jaar92 = f'{comps[THE_92[0]]["seizoen"]}/{(comps[THE_92[0]]["seizoen"] + 1) % 100:02d}'
        for taal in TALEN:
            titel, oms, h1, intro = {
                "nl": ("The 92: alle stadions van de Engelse profdivisies", "De 92 clubs van de Premier League, Championship, League One en League Two met hun stadion en volgende thuiswedstrijd.", "The 92: alle stadions op een rij",
                       "Groundhoppers noemen de 92 clubs in de vier hoogste Engelse divisies samen “The 92”. Het doel: in elk van die stadions een wedstrijd zien. Omdat er elk jaar clubs promoveren en degraderen, verandert de lijst elk seizoen."),
                "en": (f"All 92 English football teams and grounds: {jaar92} list", "List of all 92 English football teams in the Premier League, Championship, League One and League Two, with every ground and next home match. Updated daily.", "The 92: all English league teams and their grounds",
                       "The 92 are the clubs in the top four divisions of English football. The goal: see a match at every one of their grounds. Clubs go up and down each year, so the list changes every season."),
                "de": ("The 92: alle Stadien der englischen Profiligen", "Alle 92 Vereine aus Premier League, Championship, League One und League Two mit Stadion und nächstem Heimspiel.", "The 92: alle Stadien im Überblick",
                       "„The 92“ sind die 92 Vereine der vier höchsten englischen Ligen. Das Ziel: in jedem dieser Stadien ein Spiel sehen. Durch Auf- und Abstieg ändert sich die Liste jede Saison."),
            }[taal]
            eerst = min((m for c in THE_92 for m in comps[c]["komend"]), key=lambda m: m["aftrap"], default=None)
            kaart = stadionkaart([x for c in THE_92 for x in comps[c]["clubs"]], taal, "eng", "the-92", {"nl": "van The 92", "en": "92 Premier League and EFL", "de": "von The 92"}[taal], jaar92)
            inhoud = kaart + "\n".join(sectie(COMPETITIES[c][1], lijst(comps[c]["clubs"], taal, "eng")).replace("<section", f'<section id="{COMPETITIES[c][0]}"', 1) for c in THE_92)
            schrijf(taal, paden, titel, oms, h1, intro, inhoud + f'<div class="pag-in">{noot(taal)}</div>' + voet(taal, "the-92"),
                    kruimel(taal, "The 92", paden[taal]), volgende_kaart(eerst, taal, "eng", "The 92") if eerst else kaartbeeld(taal, "eng", LAND[taal]["eng"]), "eng", segment(taal, "the-92", "eng"), datum_=d["op"])

    # Pagina's van competities die er niet meer bij zijn, weghalen
    goede = {"index", "the-92"} | {COMPETITIES[c][0] for c in comps}
    for t in TALEN:
        for f in (ROOT / PAD[t]["std"]).glob("*.html"):
            if f.stem not in goede:
                f.unlink()

    # Overzicht: per land de competities
    def overzicht(taal):
        landen = {}
        for cid in comps:
            landen.setdefault(COMPETITIES[cid][2], []).append(cid)
        extra = {"nl": "Alle 92 stadions van de vier hoogste Engelse divisies op één lijst.", "en": "All 92 grounds in England’s top four divisions on one list.", "de": "Alle 92 Stadien der vier höchsten englischen Ligen auf einer Liste."}[taal]
        uit = []
        for land, cids in landen.items():
            naam = {"nl": {}, "en": {"nl": "The Netherlands", "cz": "Czech Republic"}, "de": {"nl": "Niederlande", "ch": "Schweiz"}}[taal].get(land, LAND[taal][land])
            rijen = "".join(f'<li><a href="{{op}}{PAD[taal]["std"]}{COMPETITIES[c][0]}"><span class="wat"><strong>{cnaam(c, taal)}</strong></span><span class="aantal">{len(comps[c]["clubs"])} {T[taal]["clubs"]}</span></a></li>' for c in cids)
            if land == "eng":
                rijen += f'<li><a href="{{op}}{PAD[taal]["std"]}the-92"><span class="wat"><strong>The 92</strong><small>{extra}</small></span></a></li>'
            uit.append(f'<div class="land-rij"><h2><img class="vlag" src="{{op}}img/vlag/{land}.svg" alt="" width="36" height="24">{naam}</h2><ul class="lijst">{rijen}</ul></div>')
        return '<section class="pag-sectie"><div class="pag-in">' + melding(taal) + '</div><div class="pag-in landen-raster">' + "".join(uit) + "</div></section>" + sectie(*{
            "nl": ("Hoe werken deze lijsten?", "<div class='weetjes'><div><h3>Waar komt het stadion vandaan?</h3><p>Per club tonen we het stadion waar dit seizoen de meeste thuiswedstrijden zijn. Speelt een club tijdelijk ergens anders, dan kan dat dus afwijken.</p></div><div><h3>Hoe actueel zijn de lijsten?</h3><p>We werken de stadions en komende wedstrijden elke dag bij. Aftraptijden kunnen nog veranderen, dus check ze voor je vertrekt.</p></div><div><h3>Mis je een competitie?</h3><p>In de app staan alle 157 competities, van de Premier League tot de Tercera División in Spanje en de Oberliga in Duitsland.</p></div></div>"),
            "en": ("How do these lists work?", "<div class='weetjes'><div><h3>How do we pick the stadium?</h3><p>For each club we show the ground that hosts most of its home matches this season. If a club is temporarily playing elsewhere, it may differ.</p></div><div><h3>How up to date are the lists?</h3><p>We update grounds and upcoming matches every day. Kick-off times can still change, so check before you travel.</p></div><div><h3>Missing a league?</h3><p>The app has all 157 leagues, from the Premier League to the Tercera División in Spain and the Oberliga in Germany.</p></div></div>"),
            "de": ("Wie funktionieren diese Listen?", "<div class='weetjes'><div><h3>Woher kommt das Stadion?</h3><p>Pro Verein zeigen wir das Stadion, in dem diese Saison die meisten Heimspiele stattfinden. Spielt ein Verein vorübergehend woanders, kann das abweichen.</p></div><div><h3>Wie aktuell sind die Listen?</h3><p>Wir aktualisieren Stadien und kommende Spiele jeden Tag. Anstoßzeiten können sich noch ändern, also prüfe sie vor der Abfahrt.</p></div><div><h3>Fehlt dir eine Liga?</h3><p>In der App findest du alle 157 Ligen, von der Premier League bis zur Tercera División in Spanien und zur Oberliga in Deutschland.</p></div></div>"),
        }[taal])

    for taal in TALEN:
        titel, oms, h1, intro = {
            "nl": ("Voetbalstadions per competitie: lijsten voor groundhoppers", "Alle stadions van onder andere de Eredivisie, Premier League en Bundesliga, met plaats en volgende thuiswedstrijd. Kies je volgende ground.", "Stadions per competitie", "Kies een competitie en zie van elke club het stadion, de plaats en de volgende thuiswedstrijd. Dit is een selectie: alle 157 competities staan in de app."),
            "en": ("Football grounds by league: lists for groundhoppers", "Every ground in the Premier League, Bundesliga, Eredivisie and lower leagues, with location and next home match. Pick your next ground.", "Grounds by league", "Pick a league to see each club’s ground, where it is and the next home match. This is a selection: all 157 leagues are in the app."),
            "de": ("Fußballstadien nach Liga: Listen für Groundhopper", "Alle Stadien der Bundesliga, Premier League, Eredivisie und weiterer Ligen mit Ort und nächstem Heimspiel. Finde deinen nächsten Ground.", "Stadien nach Liga", "Wähle eine Liga und sieh zu jedem Verein Stadion, Ort und nächstes Heimspiel. Das ist eine Auswahl: Alle 157 Ligen findest du in der App."),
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
<h2>Hoe plan je een groundhop?</h2>
<p>Begin met de aftraptijden, niet met de stadions. Zoek een wedstrijd die je zeker wilt zien en kijk daarna wat er eerder of later in de buurt wordt gespeeld. Reken ruim: een kwartier vertraging en een volle parkeerplaats horen erbij.</p>
<p>In Engeland trappen veel wedstrijden op zaterdag om 15.00 uur af, dus daar kies je er meestal één per middag. In Nederland en Duitsland zijn de aftraptijden meer verspreid en lukt een dubbel makkelijker. Controleer op de dag zelf altijd of de wedstrijd doorgaat, zeker bij amateurclubs in de winter.</p>
<h2>Welke woorden gebruiken groundhoppers?</h2>
<ul>
<li><strong>Ground:</strong> een stadion of veld waar je een wedstrijd hebt gezien.</li>
<li><strong>Hop of hoptrip:</strong> een reis om een of meer nieuwe grounds te bezoeken.</li>
<li><strong>Dubbel:</strong> twee wedstrijden op één dag.</li>
<li><strong>Groundspotting:</strong> een stadion bekijken zonder dat er een wedstrijd is. Dat telt voor de meeste hoppers niet mee.</li>
<li><strong>The 92:</strong> alle clubs in de vier hoogste Engelse divisies.</li>
</ul>
<h2>Wat kost groundhopping?</h2>
<p>Zoveel als je zelf wilt. Een kaartje voor een topwedstrijd en een vliegreis tikken aan, maar bij amateurclubs ben je vaak voor een paar euro binnen. Met de lagere divisies in je eigen regio heb je zo een heel seizoen aan nieuwe grounds.</p>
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
<h2>How do you plan a groundhop?</h2>
<p>Start with kick-off times, not stadiums. Pick one match you really want to see, then check what’s being played nearby earlier or later. Leave some slack: a delay and a full car park are part of the hobby.</p>
<p>In England many matches kick off at 3pm on a Saturday, so you’ll usually pick one per afternoon. In the Netherlands and Germany kick-off times are more spread out, which makes a double easier. Always check on the day that the match is still on, especially in non-league football in winter.</p>
<h2>What words do groundhoppers use?</h2>
<ul>
<li><strong>Ground:</strong> a stadium or pitch where you’ve watched a match.</li>
<li><strong>Hop or hop trip:</strong> a trip to visit one or more new grounds.</li>
<li><strong>Double:</strong> two matches in one day.</li>
<li><strong>Groundspotting:</strong> visiting a stadium without a match. Most hoppers don’t count it.</li>
<li><strong>The 92:</strong> every club in the top four divisions in England.</li>
</ul>
<h2>What does groundhopping cost?</h2>
<p>As much as you like. A big match and a flight add up, but lower-league and amateur clubs often charge very little. The lower divisions in your own area can give you a whole season of new grounds.</p>
<h2>How do you keep track?</h2>
<p>Use a notebook, a spreadsheet or an app. <a href="{op}en/">Weddies</a> is a free groundhopping app for iPhone: see matches near you on a map, log a visit in one tap and follow your progress through each league.</p>
<h2>Read next</h2>
<ul><li><a href="{op}en/grounds/">Grounds by league</a></li><li><a href="{op}en/switch-from-futbology">Switching from Futbology to Weddies</a></li></ul>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="The Weddies map with matches in London"></div>')
    schrijf("de", hop, "Groundhopping: Bedeutung, Regeln und Tipps für Einsteiger", "Was ist Groundhopping? Einfach erklärt: wann ein Ground zählt, wie du in Deutschland anfängst, was es kostet und wie du deine Stadien festhältst.",
            "Was ist Groundhopping?", "Beim Groundhopping besuchst du Spiele in möglichst vielen verschiedenen Stadien und hältst fest, wo du schon warst.", """
<h2>Was ist ein Ground?</h2>
<p>Ein Ground ist ein Stadion oder Sportplatz, auf dem du ein Spiel gesehen hast. Ein volles Bundesligastadion zählt genauso wie ein Platz mit nur einer Tribüne in der Oberliga.</p>
<h2>Welche Regeln gelten beim Groundhopping?</h2>
<p>Eine offizielle Regel gibt es nicht. Die meisten Groundhopper zählen einen Ground erst, wenn sie dort ein Spiel gesehen haben; eine Stadionführung reicht also nicht. Manche bestehen auf vollen neunzig Minuten, andere sehen das lockerer. Leg deine eigenen Regeln fest und bleib dabei.</p>
<h2>Wie fängst du an?</h2>
<ol class="stappen">
<li><strong>Schreib auf, wo du schon warst.</strong> Oft sind es mehr Grounds, als du denkst.</li>
<li><strong>Schau in deiner Nähe.</strong> In den unteren Ligen sind Karten günstig und oft noch an der Tageskasse zu haben.</li>
<li><strong>Kombiniere Spiele.</strong> Mit Spielen am Freitag, Samstag und Sonntag schaffst du drei Grounds an einem Wochenende.</li>
<li><strong>Setz dir ein Ziel.</strong> Zum Beispiel <a href="{op}de/stadien/bundesliga">alle Stadien der Bundesliga</a> oder <a href="{op}de/stadien/the-92">The 92</a> in England.</li>
</ol>
<h2>Groundhopping in Deutschland: Wo fängst du an?</h2>
<p>Die drei höchsten Ligen sind ein gutes erstes Ziel: <a href="{op}de/stadien/bundesliga">Bundesliga</a> und <a href="{op}de/stadien/2-bundesliga">2. Bundesliga</a> haben je 18 Vereine, die <a href="{op}de/stadien/3-liga">3. Liga</a> hat 20. Das sind zusammen 56 Vereine. Darunter folgen die Regionalligen und die Oberligen: Dort ist der Weg oft kürzer und die Karte günstiger.</p>
<p>Wohnst du nah an der Grenze? Dann liegen die Stadien der <a href="{op}de/stadien/eredivisie">Eredivisie</a>, der <a href="{op}de/stadien/jupiler-pro-league">belgischen Pro League</a> oder der <a href="{op}de/stadien/austrian-bundesliga">österreichischen Bundesliga</a> vielleicht näher, als du denkst.</p>
<h2>Wie planst du eine Hopping-Tour?</h2>
<p>Fang mit den Anstoßzeiten an, nicht mit den Stadien. Such dir ein Spiel aus, das du unbedingt sehen willst, und schau dann, was vorher oder nachher in der Nähe läuft. Plane Puffer ein: Verspätungen und volle Parkplätze gehören dazu.</p>
<p>In England beginnen viele Spiele samstags um 15 Uhr Ortszeit, da schaffst du meist nur eines pro Nachmittag. In Deutschland und den Niederlanden sind die Anstoßzeiten stärker verteilt, und ein Doppler klappt leichter. Prüfe am Spieltag immer, ob das Spiel stattfindet, vor allem bei Amateurvereinen im Winter.</p>
<h2>Welche Begriffe nutzen Groundhopper?</h2>
<ul>
<li><strong>Ground:</strong> ein Stadion oder Platz, auf dem du ein Spiel gesehen hast.</li>
<li><strong>Tour:</strong> eine Reise zu einem oder mehreren neuen Grounds.</li>
<li><strong>Doppler:</strong> zwei Spiele an einem Tag.</li>
<li><strong>Groundspotting:</strong> ein Stadion ohne Spiel besuchen. Für die meisten Hopper zählt das nicht.</li>
<li><strong>The 92:</strong> alle Vereine der vier höchsten englischen Ligen.</li>
</ul>
<h2>Was kostet Groundhopping?</h2>
<p>So viel, wie du möchtest. Ein Topspiel mit Flug geht ins Geld, bei Amateurvereinen kommst du oft für wenige Euro rein. Allein die unteren Ligen in deiner Region reichen für eine ganze Saison voller neuer Grounds.</p>
<h2>Wie hältst du deine Grounds fest?</h2>
<p>Im Notizbuch, in einer Tabelle oder in einer App. <a href="{op}de/">Weddies</a> ist eine kostenlose Groundhopping-App fürs iPhone: Du siehst Spiele in deiner Nähe auf einer Karte, trägst deinen Besuch mit einem Tipp ein und verfolgst deinen Fortschritt pro Liga.</p>
<h2>Weiterlesen</h2>
<ul><li><a href="{op}de/stadien/">Stadien nach Liga</a></li><li><a href="{op}de/wechsel-von-futbology">Von Futbology zu Weddies wechseln</a></li></ul>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="Die Weddies-Karte mit Spielen in London"></div>')

    schrijf("nl", over, "Overstappen van Futbology naar Weddies", "Wedstrijden bij jou in de buurt zie je in Weddies gratis op de kaart. Neem je bezoeken mee uit Futbology met een CSV-bestand. Zo werkt het.",
            "Van Futbology naar Weddies", "Alle wedstrijden bij jou in de buurt, gratis op één kaart. En je hoeft niet opnieuw te beginnen: je bezoeken uit Futbology neem je mee.", """
<h2>Wedstrijden in de buurt zijn gratis</h2>
<p>In Weddies open je de kaart en zie je meteen welke wedstrijden er bij jou in de buurt zijn, vandaag of later in de week. Zonder abonnement en zonder account. Tik op een wedstrijd voor de aftraptijd en de route.</p>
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
<li>Je bezoekt vooral wedstrijden buiten de zestien landen in Weddies, of in heel lage competities. Futbology kent veel meer competities.</li>
</ul>
<h2>Veelgestelde vragen over overstappen</h2>
<h3>Raak ik mijn gegevens in Futbology kwijt?</h3>
<p>Nee. Exporteren maakt een kopie. Je account en je wedstrijden in Futbology blijven staan totdat je ze daar zelf verwijdert.</p>
<h3>Kost overstappen geld?</h3>
<p>Weddies is gratis: de kaart, het logboek en het paspoort zitten in de gratis versie. Weddies Plus is een optioneel abonnement.</p>
<h3>Kan ik later ook weer weg bij Weddies?</h3>
<p>Ja. Je exporteert je logboek op elk moment als CSV-bestand.</p>
<p>Lukt het importeren niet? <a href="{op}support">Neem contact op</a>, dan kijken we mee.</p>
<p class="klein">Weddies is niet verbonden aan Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="De kaart in Weddies met wedstrijden rond Londen"></div>')
    schrijf("en", over, "Switch from Futbology to Weddies", "See matches near you on the map for free in Weddies, and bring your visits over from Futbology with a CSV file. Here’s how it works.",
            "From Futbology to Weddies", "Every match near you, on one map, for free. And you don’t have to start from scratch: your Futbology visits come with you.", """
<h2>Matches near you are free</h2>
<p>Open the map in Weddies and you’ll see which matches are near you, today or later in the week. No subscription and no account needed. Tap a match for the kick-off time and directions.</p>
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
<li>You mostly watch football outside the sixteen countries in Weddies, or in very low divisions. Futbology covers many more leagues.</li>
</ul>
<h2>Questions about switching</h2>
<h3>Will I lose my data in Futbology?</h3>
<p>No. Exporting makes a copy. Your account and matches stay in Futbology until you delete them there yourself.</p>
<h3>Does switching cost anything?</h3>
<p>Weddies is free: the map, logbook and passport are all in the free version. Weddies Plus is an optional subscription.</p>
<h3>Can I leave Weddies again later?</h3>
<p>Yes. You can export your logbook as a CSV file at any time.</p>
<p>Import not working? <a href="{op}support">Get in touch</a> and we’ll help.</p>
<p class="klein">Weddies is not affiliated with Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="The Weddies map with matches around London"></div>')
    schrijf("de", over, "Von Futbology zu Weddies wechseln", "Spiele in deiner Nähe siehst du in Weddies kostenlos auf der Karte. Deine Besuche aus Futbology nimmst du per CSV-Datei mit. So geht’s.",
            "Von Futbology zu Weddies", "Alle Spiele in deiner Nähe, kostenlos auf einer Karte. Und du musst nicht von vorn anfangen: Deine Besuche aus Futbology kommen mit.", """
<h2>Spiele in deiner Nähe sind kostenlos</h2>
<p>Öffne in Weddies die Karte und du siehst sofort, welche Spiele es in deiner Nähe gibt, heute oder später in der Woche. Ohne Abo und ohne Account. Tippe auf ein Spiel für Anstoßzeit und Route.</p>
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
<li>Du schaust vor allem Fußball außerhalb der sechzehn Länder in Weddies oder in sehr niedrigen Ligen. Futbology kennt viel mehr Ligen.</li>
</ul>
<h2>Fragen zum Wechsel</h2>
<h3>Verliere ich meine Daten in Futbology?</h3>
<p>Nein. Beim Export entsteht eine Kopie. Dein Account und deine Spiele bleiben in Futbology, bis du sie dort selbst löschst.</p>
<h3>Kostet der Wechsel etwas?</h3>
<p>Weddies ist kostenlos: Karte, Logbuch und Pass sind in der Gratisversion enthalten. Weddies Plus ist ein optionales Abo.</p>
<h3>Kann ich Weddies später wieder verlassen?</h3>
<p>Ja. Du kannst dein Logbuch jederzeit als CSV-Datei exportieren.</p>
<p>Der Import klappt nicht? <a href="{op}support">Schreib uns</a>, wir helfen dir.</p>
<p class="klein">Weddies steht in keiner Verbindung zu Futbology.</p>""", beeld='<div class="telefoon"><img src="{op}img/en-kaart.webp" width="640" height="1387" alt="Die Weddies-Karte mit Spielen rund um London"></div>')


def over_ons():
    """Over ons: wie Weddies maakt, waarom, en waar we voor staan. Zonder namen of foto."""
    ons = {t: PAD[t]["ons"] for t in TALEN}
    beeld = '<div class="telefoon"><img src="{op}img/en-paspoort.webp" width="640" height="1387" alt="%s"></div>'
    mail = '<a href="mailto:weddiesapp@gmail.com">weddiesapp@gmail.com</a>'
    ld = [{"@type": "Organization", "@id": SITE + "#organization", "name": "Weddies", "url": SITE, "logo": SITE + "img/logo.png", "email": "weddiesapp@gmail.com",
           "sameAs": ["https://www.instagram.com/weddiesapp/", "https://www.tiktok.com/@weddiesapp"]}]
    schrijf("nl", ons, "Over ons | Weddies groundhopping-app", "Weddies wordt gemaakt door een klein team van twee voetbalfans in Nederland. Lees waarom we de app maken en waar we voor staan.",
            "Over Weddies", "Weddies wordt gemaakt door een team van twee voetbalfans in Nederland. We bouwen de app, houden de gegevens bij en lezen elk bericht zelf.", f"""
<h2>Hoe het begon</h2>
<p>We zijn allebei voetbalfan en wilden samen wedstrijden bezoeken. Maar om te zien wat er in de buurt werd gespeeld, moesten we een hele rij websites langs of een abonnement nemen.</p>
<p>Daarom maakten we Weddies: alle wedstrijden bij jou in de buurt, gratis op één kaart. En ben je geweest, dan onthoudt de app het voor je: het stadion, de uitslag en hoe het was.</p>
<h2>Waar we voor staan</h2>
<ul>
<li><strong>De basis is gratis.</strong> De kaart, het logboek en het paspoort kosten niets.</li>
<li><strong>Geen reclame, geen tracking.</strong> Weddies Plus is een optioneel abonnement. Daarmee betalen we de app, niet met jouw gegevens.</li>
<li><strong>Je logboek is van jou.</strong> Je hebt geen account nodig en je exporteert alles wanneer je wilt.</li>
<li><strong>Elk stadion telt.</strong> Een veld met één tribune hoort net zo goed op de kaart als een stadion in de Premier League.</li>
</ul>
<h2>Weddies nu</h2>
<p>Weddies is er voor iPhone, in het Nederlands, Engels en Duits. Je vindt er {IN_APP} competities en 2.659 stadions in zestien landen. Er komen landen en competities bij, en in 2027 verwachten we de Android-versie.</p>
<h2>Contact</h2>
<p>Mis je een stadion, klopt er iets niet of heb je een idee? Mail ons op {mail}. De beste verbeteringen komen van mensen die er elk weekend op uit gaan.</p>
<p>Schrijf je over voetbal of groundhopping? We sturen je graag het logo, schermafbeeldingen en antwoord op je vragen.</p>""", beeld=beeld % "Het paspoort in Weddies met bezochte stadions op de kaart", ld_extra=ld)
    schrijf("en", ons, "About us | Weddies groundhopping app", "Weddies is made by a small team of two football fans in the Netherlands. Read why we make the app and what we stand for.",
            "About Weddies", "Weddies is made by a team of two football fans in the Netherlands. We build the app, look after the data and read every message ourselves.", f"""
<h2>How it started</h2>
<p>We’re both football fans, and we wanted to go to matches together. But to find out what was on nearby, we had to check a lot of websites or pay for a subscription.</p>
<p>So we made Weddies: every match near you, on one map, for free. And once you’ve been, the app remembers it for you: the ground, the score and what it was like.</p>
<h2>What we stand for</h2>
<ul>
<li><strong>The essentials are free.</strong> The map, the logbook and the passport cost nothing.</li>
<li><strong>No ads, no tracking.</strong> Weddies Plus is an optional subscription. That’s how we pay for the app, not with your data.</li>
<li><strong>Your logbook is yours.</strong> You don’t need an account, and you can export everything whenever you like.</li>
<li><strong>Every ground counts.</strong> A pitch with a single stand belongs on the map just as much as a Premier League stadium.</li>
</ul>
<h2>Weddies today</h2>
<p>Weddies is available for iPhone in English, Dutch and German. It covers {IN_APP} leagues and 2,659 grounds in sixteen countries. More countries and leagues are on the way, and we expect the Android version in 2027.</p>
<h2>Get in touch</h2>
<p>Missing a ground, spotted a mistake or got an idea? Email us at {mail}. The best improvements come from people who are out at a match every weekend.</p>
<p>Writing about football or groundhopping? We’re happy to send you our logo, screenshots and answers to your questions.</p>""", beeld=beeld % "The Weddies passport with visited grounds on the map", ld_extra=ld)
    schrijf("de", ons, "Über uns | Weddies Groundhopping-App", "Weddies wird von einem kleinen Team aus zwei Fußballfans in den Niederlanden gemacht. Lies, warum wir die App machen und wofür wir stehen.",
            "Über Weddies", "Weddies wird von einem Team aus zwei Fußballfans in den Niederlanden gemacht. Wir bauen die App, pflegen die Daten und lesen jede Nachricht selbst.", f"""
<h2>Wie es begann</h2>
<p>Wir sind beide Fußballfans und wollten zusammen Spiele besuchen. Aber um zu sehen, was in der Nähe gespielt wird, mussten wir viele Websites durchsuchen oder ein Abo abschließen.</p>
<p>Deshalb haben wir Weddies gemacht: alle Spiele in deiner Nähe, kostenlos auf einer Karte. Und warst du dort, merkt sich die App alles für dich: das Stadion, das Ergebnis und wie es war.</p>
<h2>Wofür wir stehen</h2>
<ul>
<li><strong>Das Wichtigste ist kostenlos.</strong> Karte, Logbuch und Pass kosten nichts.</li>
<li><strong>Keine Werbung, kein Tracking.</strong> Weddies Plus ist ein optionales Abo. Damit finanzieren wir die App, nicht mit deinen Daten.</li>
<li><strong>Dein Logbuch gehört dir.</strong> Du brauchst keinen Account und kannst jederzeit alles exportieren.</li>
<li><strong>Jeder Ground zählt.</strong> Ein Platz mit nur einer Tribüne gehört genauso auf die Karte wie ein Stadion der Premier League.</li>
</ul>
<h2>Weddies heute</h2>
<p>Weddies gibt es fürs iPhone auf Deutsch, Englisch und Niederländisch. Du findest dort {IN_APP} Ligen und 2.659 Stadien in sechzehn Ländern. Weitere Länder und Ligen folgen, und 2027 erwarten wir die Android-Version.</p>
<h2>Kontakt</h2>
<p>Fehlt ein Stadion, stimmt etwas nicht oder hast du eine Idee? Schreib uns an {mail}. Die besten Verbesserungen kommen von Leuten, die jedes Wochenende unterwegs sind.</p>
<p>Du schreibst über Fußball oder Groundhopping? Wir schicken dir gern Logo, Screenshots und Antworten auf deine Fragen.</p>""", beeld=beeld % "Der Weddies-Pass mit besuchten Stadien auf der Karte", ld_extra=ld)


if "--ophalen" in sys.argv:
    ophalen()
    logos_ophalen()
vaste_paginas()
over_ons()
if DATA.exists():
    stadionpaginas(goed(json.loads(DATA.read_text(encoding="utf-8"))))
subprocess.run([sys.executable, str(ROOT / "scripts" / "maak-talen.py")], check=True)
