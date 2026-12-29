// weddiesapp.com/index toont dezelfde pagina als weddiesapp.com/. GitHub Pages kan niet doorsturen, dus dat doen we hier.
if (/\/index(\.html)?$/.test(location.pathname)) location.replace(location.pathname.replace(/index(\.html)?$/, "") + location.search + location.hash);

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

/* Veelgestelde vragen: soepel open- en dichtschuiven. Zonder dit script werken ze gewoon, maar dan zonder beweging. */
document.querySelectorAll("details.vraag").forEach(function (vraag) {
  var kop = vraag.querySelector("summary"), beweging = null;
  kop.addEventListener("click", function (e) {
    if (!vraag.animate || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    e.preventDefault();
    var van = vraag.offsetHeight, openen = !vraag.open || vraag.classList.contains("sluit");
    if (beweging) beweging.cancel();
    vraag.open = true;
    vraag.classList.toggle("sluit", !openen);
    var rand = vraag.offsetHeight - vraag.clientHeight;
    var naar = openen ? vraag.offsetHeight : kop.offsetHeight + rand;
    vraag.style.overflow = "hidden";
    beweging = vraag.animate({ height: [van + "px", naar + "px"] }, { duration: 280, easing: "cubic-bezier(.3,.7,.2,1)" });
    beweging.onfinish = function () {
      beweging = null;
      if (!openen) vraag.open = false;
      vraag.classList.remove("sluit");
      vraag.style.overflow = "";
    };
  });
});
