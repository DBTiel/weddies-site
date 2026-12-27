// Donker of licht. Het vroege script in de <head> zet het thema al vóór het tekenen; dit bestand doet de knoppen in het menu.
// Volgorde: eigen keuze (localStorage "thema"), anders de instelling van het apparaat, anders donker.
(function () {
  var d = document.documentElement;
  var licht = window.matchMedia ? matchMedia("(prefers-color-scheme: light)") : { matches: false };
  var meta = document.querySelector('meta[name="theme-color"]');
  var donkerKleur = meta ? meta.content : "";

  function apparaat() { return licht.matches ? "licht" : "donker"; }
  function bewaard() { try { return localStorage.getItem("thema"); } catch (e) { return null; } }
  function zet(thema) {
    d.setAttribute("data-thema", thema);
    if (meta) meta.content = thema === "licht" ? "#DCEBDD" : donkerKleur;
    document.querySelectorAll("[data-kies-thema]").forEach(function (k) {
      k.setAttribute("aria-pressed", k.getAttribute("data-kies-thema") === thema ? "true" : "false");
    });
  }

  document.querySelectorAll("[data-kies-thema]").forEach(function (k) {
    k.addEventListener("click", function () {
      var thema = k.getAttribute("data-kies-thema");
      // Zelfde als het apparaat? Dan niets bewaren: de site blijft het apparaat volgen
      try { if (thema === apparaat()) localStorage.removeItem("thema"); else localStorage.setItem("thema", thema); } catch (e) {}
      zet(thema);
    });
  });
  if (licht.addEventListener) licht.addEventListener("change", function () { if (!bewaard()) zet(apparaat()); });
  window.addEventListener("storage", function (e) { if (e.key === "thema") zet(bewaard() || apparaat()); });
  zet(d.getAttribute("data-thema") || "donker");
})();
