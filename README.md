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
- `SCHERMEN`: welke Nederlandse/Duitse screenshots er zijn (`img/nl-kaart.webp` enz.); anders de Engelse.

## Inhoudspagina's (groundhopping, overstappen, stadions per competitie)
Teksten staan in `scripts/maak-paginas.py`. De Action `stadions.yml` haalt elke ochtend de data uit weddies-data, maakt de
pagina's opnieuw en publiceert ze. Zelf draaien: `python3 scripts/maak-paginas.py` (met `--ophalen` voor verse data).

## Android-wachtlijst
Het formulier op de voorpagina mailt via [FormSubmit](https://formsubmit.co) naar weddiesapp@gmail.com, onderwerp
"Android-wachtlijst (taal)". Eenmalig: verstuur het formulier één keer op weddiesapp.com en klik op de activatielink in die
mailbox. Tot die tijd krijgen bezoekers de knop om zelf te mailen. Staat de Android-app online: mail de lijst en wis de adressen.

## Beveiliging
Elke pagina heeft een Content Security Policy (gemaakt door `scripts/maak-talen.py`). Pas je een `<script>` in een HTML-bestand
aan, draai dan `python3 scripts/maak-talen.py` vóór je commit, anders weigert de browser dat script. Laadt een pagina straks
iets van een nieuw adres, voeg dat adres dan toe in de functie `beveilig()`.

## Overige bestanden
- `downloadbalk.js` vaste downloadknop onderaan op de telefoon.
- `extra.js` opstelling, stadionkaart, bèta, aanmelden, screenshots per taal. `live.js` wedstrijden van vandaag (uit weddies-data).
- `img/stadionkaart.svg` alle stadions als stippen (gemaakt uit `stadions.json` van de app, zonder de Canarische Eilanden).
- `img/og.jpg` het deelplaatje voor WhatsApp/Instagram.

## Stadionkaarten

Elke competitiepagina krijgt een kaart als van álle clubs de plek bekend is in `data/coordinaten.json` (club-id → breedte, lengte; uit de stadiontabel van de app). Ontbreekt er een, dan meldt `maak-paginas.py` welke en komt er geen kaart. Landsgrenzen: `data/landen.json` (Natural Earth). Zoomen en slepen: `kaart.js`.
