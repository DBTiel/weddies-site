// Vaste downloadknop onderaan op de telefoon. Verschijnt na het eerste scherm en verdwijnt zodra er een
// andere App Store-knop in beeld is. Op Android wijst hij naar de wachtlijst op de voorpagina.
(function () {
  if (!("IntersectionObserver" in window)) return;
  var android = /android/i.test(navigator.userAgent);
  var knoppen = document.querySelectorAll(android ? ".knop-play, .android-in" : "a.knop-store:not(.knop-play)");
  if (!knoppen.length && !android) return;
  var balk = document.createElement("div");
  balk.className = "downloadbalk";
  var naam = document.createElement("span"), titel = document.createElement("strong"), tekst = document.createElement("small"), link = document.createElement("a");
  titel.textContent = "Weddies";
  naam.append(titel, tekst);
  link.href = "https://apps.apple.com/app/weddies-groundhopping/id6825059918";
  balk.append(naam, link);
  document.body.appendChild(balk);

  function vul() {
    var taal = window.WeddiesTaal.huidig();
    tekst.textContent = window.WeddiesTaal.tekst(android ? "balk_android" : "balk_tekst");
    link.textContent = window.WeddiesTaal.tekst(android ? "balk_wacht" : "balk_knop");
    if (android) link.href = document.getElementById("android") ? "#android" : "/" + (taal === "nl" ? "" : taal + "/") + "#android";
  }
  vul();
  document.addEventListener("taal", vul);

  var inBeeld = new Set();
  function zet() {
    var aan = window.scrollY > 300 && !inBeeld.size;
    balk.classList.toggle("aan", aan);
    balk.inert = !aan;
  }
  var io = new IntersectionObserver(function (lijst) {
    lijst.forEach(function (e) { if (e.isIntersecting) inBeeld.add(e.target); else inBeeld.delete(e.target); });
    zet();
  });
  knoppen.forEach(function (k) { io.observe(k); });
  window.addEventListener("scroll", zet, { passive: true });
  zet();
})();
