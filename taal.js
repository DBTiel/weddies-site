// Taal kiezen voor alle pagina's van weddiesapp.com.
// De voorpagina heeft per taal een eigen adres (/, /en/, /de/; gemaakt door scripts/maak-talen.py) en dus een vaste
// taal: <html data-vaste-taal>. Op de andere pagina's wisselt de taal ter plekke:
// Volgorde: ?lang=… in de link, dan de eerder gekozen taal, dan de taal van de browser, anders Engels.
// Teksten staan per pagina in window.TEKSTEN (data-t="sleutel", data-t-alt="sleutel" voor alt-teksten),
// lange teksten in blokken met data-lang="nl|en|de".
(function () {
  var TALEN = ["nl", "en", "de"];
  // Teksten die op elke pagina staan (voettekst); per pagina aangevuld met window.TEKSTEN
  var GEDEELD = {
    nl: { v_omschrijving: "Voetbalwedstrijden bij jou in de buurt en een logboek van elk stadion dat je bezoekt.",
          m_home: "Home", th_donker: "Donker", th_licht: "Licht", m_android: "Android-wachtlijst", v_ontdek: "Ontdek", v_hop: "Wat is groundhopping?", v_std: "Stadions per competitie", v_over: "Overstappen van Futbology", balk_android: "Android volgt in 2027", balk_wacht: "Wachtlijst", balk_tekst: "Gratis voor iPhone", balk_knop: "Download",
          v_app: "App", v_functies: "Functies", v_support: "Support", v_ons: "Over ons", v_juridisch: "Juridisch",
          v_privacy: "Privacybeleid", v_voorwaarden: "Gebruiksvoorwaarden", v_regels: "Regels", v_contact: "Contact",
          v_merken: "Clubnamen en -logo’s zijn eigendom van de betreffende clubs. Apple, iPhone en App Store zijn handelsmerken van Apple Inc. Google Play is een handelsmerk van Google LLC.",
          nav_functies: "Functies", nav_support: "Support", kop_store: "Download in de App Store",
          klok_aftrap: "Aftrap", klok_rust: "Rust", klok_einde: "Einde", goal: "GOAL!" },
    en: { v_omschrijving: "Football near you, and a log of every ground you visit.",
          m_home: "Home", th_donker: "Dark", th_licht: "Light", m_android: "Android waitlist", v_ontdek: "Discover", v_hop: "What is groundhopping?", v_std: "Grounds by league", v_over: "Switch from Futbology", balk_android: "Android is coming in 2027", balk_wacht: "Join waitlist", balk_tekst: "Free for iPhone", balk_knop: "Download",
          v_app: "App", v_functies: "Features", v_support: "Support", v_ons: "About us", v_juridisch: "Legal",
          v_privacy: "Privacy policy", v_voorwaarden: "Terms of use", v_regels: "Community rules", v_contact: "Contact",
          v_merken: "Club names and crests belong to their respective clubs. Apple, iPhone and App Store are trademarks of Apple Inc. Google Play is a trademark of Google LLC.",
          nav_functies: "Features", nav_support: "Support", kop_store: "Download on the App Store",
          klok_aftrap: "Kick-off", klok_rust: "Half-time", klok_einde: "Full-time", goal: "GOAL!" },
    de: { v_omschrijving: "Fußballspiele in deiner Nähe und ein Logbuch für jedes Stadion, das du besuchst.",
          m_home: "Home", th_donker: "Dunkel", th_licht: "Hell", m_android: "Android-Warteliste", v_ontdek: "Entdecken", v_hop: "Was ist Groundhopping?", v_std: "Stadien nach Liga", v_over: "Wechsel von Futbology", balk_android: "Android folgt 2027", balk_wacht: "Warteliste", balk_tekst: "Kostenlos fürs iPhone", balk_knop: "Laden",
          v_app: "App", v_functies: "Funktionen", v_support: "Support", v_ons: "Über uns", v_juridisch: "Rechtliches",
          v_privacy: "Datenschutz", v_voorwaarden: "Nutzungsbedingungen", v_regels: "Community-Regeln", v_contact: "Kontakt",
          v_merken: "Vereinsnamen und -wappen gehören den jeweiligen Vereinen. Apple, iPhone und App Store sind Marken der Apple Inc. Google Play ist eine Marke der Google LLC.",
          nav_functies: "Funktionen", nav_support: "Support", kop_store: "Im App Store laden",
          klok_aftrap: "Anpfiff", klok_rust: "Halbzeit", klok_einde: "Abpfiff", goal: "TOR!" }
  };
  // Adressen van de inhoudspagina's per taal (zelfde als PAD in scripts/maak-paginas.py)
  var PADEN = {
    nl: { hop: "groundhopping", std: "stadions/", over: "overstappen", ons: "over-ons" },
    en: { hop: "en/groundhopping", std: "en/grounds/", over: "en/switch-from-futbology", ons: "en/about" },
    de: { hop: "de/groundhopping", std: "de/stadien/", over: "de/wechsel-von-futbology", ons: "de/ueber-uns" }
  };
  var EIGEN = window.TEKSTEN || {};
  var T = {};
  TALEN.forEach(function (t) { T[t] = Object.assign({}, GEDEELD[t], EIGEN[t] || {}); });

  function bewaard() { try { return localStorage.getItem("taal"); } catch (e) { return null; } }
  function bewaar(t) { try { localStorage.setItem("taal", t); } catch (e) {} }

  var VAST = document.documentElement.hasAttribute("data-vaste-taal");
  function kies() {
    if (VAST) return document.documentElement.lang;
    return voorkeur();
  }
  function voorkeur() {
    var q = (new URLSearchParams(location.search).get("lang") || "").toLowerCase();
    if (TALEN.indexOf(q) >= 0) return q;
    var b = bewaard();
    if (TALEN.indexOf(b) >= 0) return b;
    var lijst = navigator.languages || [navigator.language || ""];
    for (var i = 0; i < lijst.length; i++) {
      var t = String(lijst[i]).slice(0, 2).toLowerCase();
      if (TALEN.indexOf(t) >= 0) return t;
    }
    return "en";
  }

  function zet(taal) {
    document.documentElement.lang = taal;
    var t = T[taal] || {};
    document.querySelectorAll("[data-t]").forEach(function (el) {
      var k = el.getAttribute("data-t");
      if (t[k] != null) el.textContent = t[k];
    });
    document.querySelectorAll("[data-t-alt]").forEach(function (el) {
      var k = el.getAttribute("data-t-alt");
      if (t[k] != null) el.alt = t[k];
    });
    document.querySelectorAll("[data-lang]").forEach(function (el) {
      el.classList.toggle("aan", el.getAttribute("data-lang") === taal);
    });
    document.querySelectorAll(".talen button").forEach(function (knop) {
      knop.setAttribute("aria-pressed", knop.getAttribute("data-kies") === taal ? "true" : "false");
    });
    // Links naar de voorpagina: meteen de versie in deze taal
    if (!VAST) document.querySelectorAll("a[data-thuis], a[href='./'], a[href='./#functies'], a[href='./#android']").forEach(function (a) {
      if (!a.hasAttribute("data-thuis")) a.setAttribute("data-thuis", a.getAttribute("href").slice(2));
      a.setAttribute("href", "./" + (taal === "nl" ? "" : taal + "/") + a.getAttribute("data-thuis"));
    });
    if (!VAST) document.querySelectorAll("a[data-pad]").forEach(function (a) {
      a.setAttribute("href", PADEN[taal][a.getAttribute("data-pad")]);
    });
    if (t.titel) document.title = t.titel;
    var d = document.querySelector('meta[name="description"]');
    if (d && t.omschrijving) d.setAttribute("content", t.omschrijving);
    document.dispatchEvent(new CustomEvent("taal", { detail: taal }));
  }

  document.querySelectorAll(".talen button").forEach(function (knop) {
    knop.addEventListener("click", function () {
      var taal = knop.getAttribute("data-kies");
      bewaar(taal);
      zet(taal);
    });
  });

  // Voorpagina: de talen zijn gewone links; onthoud de keuze
  document.querySelectorAll(".talen a, #taaltip").forEach(function (a) {
    a.addEventListener("click", function () { bewaar(a.getAttribute("data-kies")); });
  });
  // Voorpagina in een andere taal dan de browser: bied de juiste versie aan (niet automatisch doorsturen)
  var tip = document.getElementById("taaltip");
  if (VAST && tip && !bewaard()) {
    var v = voorkeur(), link = document.querySelector('.talen a[data-kies="' + v + '"]');
    if (v !== document.documentElement.lang && link) {
      tip.textContent = { nl: "Bekijk deze site in het Nederlands", en: "View this site in English", de: "Diese Seite auf Deutsch ansehen" }[v];
      tip.lang = v; tip.href = link.getAttribute("href"); tip.setAttribute("data-kies", v); tip.hidden = false;
    }
  }

  window.WeddiesTaal = {
    huidig: function () { return document.documentElement.lang; },
    tekst: function (k) { return (T[document.documentElement.lang] || {})[k] || ""; }
  };
  zet(kies());
})();
