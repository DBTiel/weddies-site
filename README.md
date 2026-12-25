# weddiesapp.com

De website van Weddies: een voorpagina (NL/EN/DE) met de privacy-, support- en uitnodigingspagina. Gewone HTML, CSS en
een klein scriptje voor de taal (`taal.js`), zonder bouwstap. GitHub Pages zet de `main`-branch online op
https://dbtiel.github.io/weddies-site/. Komt het domein weddiesapp.com erbij: bestand `CNAME` met `weddiesapp.com`
terugzetten en bij Pages het eigen domein invullen.

- `index.html` voorpagina. Zodra de app in de App Store staat: vul `APP_STORE_URL` in, dan wordt de knop klikbaar.
- `en/index.html`, `de/index.html`, `sitemap.xml` worden gemaakt uit `index.html`: draai `python3 scripts/maak-talen.py`
  na elke wijziging in `index.html` of de voettekst in `taal.js`, en commit het resultaat. Zo heeft elke taal een eigen adres voor Google.
- `privacy.html`, `support.html` drie talen; bij verschil geldt de Nederlandse tekst.
- `vriend.html` uitnodiging voor vrienden (`/vriend?u=<gebruikersnaam>` opent `weddies://vriend?u=…`).
- `beweging.js` meebewegende banner, blokken die verschijnen, band met competities (respecteert "beperk beweging").
- `img/` logo en screenshots (nu Engels: `en-*.jpg`).

Na een wijziging in `style.css`, `taal.js` of `beweging.js`: verhoog `?v=` in de links op alle pagina's, anders gebruiken browsers nog de oude versie uit hun cache.

## Instellingen bovenaan het script in `index.html`
- `APP_STORE_URL`: de App Store-link (sinds 2026-12-10 ingevuld: id6825059918). De knoppen op alle pagina's
  linken er direct naartoe; de `apple-itunes-app`-regel in de `<head>` toont in Safari de downloadbalk.
- `BETA_URL`: openbare TestFlight-link; dan verschijnt "Doe mee aan de bèta".
- `AANMELD_URL` / `AANMELD_SLEUTEL`: mail bij lancering (zie `weddies/appstore/Website - mail bij lancering.md`).
- `SCHERMEN`: welke Nederlandse/Duitse screenshots er zijn (`img/nl-kaart.webp` enz.); anders de Engelse.

## Inhoudspagina's (groundhopping, overstappen, stadions per competitie)
Teksten staan in `scripts/maak-paginas.py`. De Action `stadions.yml` haalt elke ochtend de data uit weddies-data, maakt de
pagina's opnieuw en publiceert ze. Zelf draaien: `python3 scripts/maak-paginas.py` (met `--ophalen` voor verse data).

## Android-wachtlijst
Zonder Supabase opent de knop een mail met onderwerp "Android-wachtlijst (taal)". Vul je de stappen hieronder in, dan komt er
vanzelf een formulier voor in de plaats.

1. Vul eerst het privacybeleid aan (e-mailadres en taal, bewaard tot de mail over de Android-app).
2. Maak in Supabase de tabel (SQL Editor). Bezoekers mogen alleen toevoegen, niet lezen:
   ```sql
   create table public.lancering_aanmeldingen (
     email text primary key check (char_length(email) <= 254),
     taal text check (taal in ('nl','en','de')),
     aangemaakt timestamptz not null default now()
   );
   alter table public.lancering_aanmeldingen enable row level security;
   grant insert (email, taal) on public.lancering_aanmeldingen to anon;
   create policy "aanmelden" on public.lancering_aanmeldingen for insert to anon with check (true);
   ```
3. Vul `AANMELD_URL` en `AANMELD_SLEUTEL` (de publieke sleutel, nooit de service-sleutel) in `index.html` in en draai `maak-talen.py`.

## Overige bestanden
- `downloadbalk.js` vaste downloadknop onderaan op de telefoon.
- `extra.js` opstelling, stadionkaart, bèta, aanmelden, screenshots per taal. `live.js` wedstrijden van vandaag (uit weddies-data).
- `img/stadionkaart.svg` alle stadions als stippen (gemaakt uit `stadions.json` van de app, zonder de Canarische Eilanden).
- `img/og.jpg` het deelplaatje voor WhatsApp/Instagram.
