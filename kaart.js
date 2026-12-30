// Stadionkaart op de competitiepagina's: zoomen, slepen, clubs die te dicht op elkaar staan samenvoegen, en de club tonen onder de kaart.
// Zonder dit script staan alle clubs er ook al op en springt een tik naar de club in de lijst.
document.querySelectorAll(".kaartblok").forEach(function (kaart) {
  var venster = kaart.querySelector(".sk-venster"), blad = kaart.querySelector(".sk-blad"), info = kaart.querySelector(".sk-info");
  var knoppen = kaart.querySelector(".sk-knoppen"), MAX = 60, z = 1, x = 0, y = 0, groepen = [];
  var spelden = [].map.call(blad.querySelectorAll("a.speld"), function (el) {
    return { el: el, px: parseFloat(el.style.left) / 100, py: parseFloat(el.style.top) / 100 };
  });
  var plaatsen = [].map.call(blad.querySelectorAll(".plaats"), function (el) {
    return { el: el, px: parseFloat(el.style.left) / 100, py: parseFloat(el.style.top) / 100, b: el.textContent.length * 6.4 + 10 };
  });
  knoppen.hidden = false;

  function zet(nz, nx, ny, glijden) {
    var b = venster.clientWidth, h = venster.clientHeight, anders = nz !== z;
    z = Math.min(MAX, Math.max(1, nz));
    x = Math.min(0, Math.max(b - b * z, nx));
    y = Math.min(0, Math.max(h - h * z, ny));
    blad.classList.toggle("glijdt", !!glijden);
    blad.style.width = blad.style.height = z * 100 + "%";
    blad.style.transform = "translate(" + x + "px," + y + "px)";
    venster.classList.toggle("in", z > 1);
    knoppen.querySelector('[data-zoom="in"]').disabled = z >= MAX;
    // Op de hele kaart zijn deze twee niet nodig en zouden ze over clubs heen liggen
    knoppen.querySelector('[data-zoom="uit"]').hidden = knoppen.querySelector('[data-zoom="heel"]').hidden = z <= 1;
    if (anders) groepeer();
  }

  // Zoomen rond een punt in het venster: dat punt blijft op zijn plek
  function zoom(factor, cx, cy, glijden) {
    var nz = Math.min(MAX, Math.max(1, z * factor)), f = nz / z;
    zet(nz, cx - (cx - x) * f, cy - (cy - y) * f, glijden);
  }

  function groepeer() {
    var b = venster.clientWidth * z, h = venster.clientHeight * z, ruimte = spelden[0].el.offsetWidth || 34, klaar = [];
    groepen.forEach(function (g) { g.remove(); });
    groepen = [];
    spelden.forEach(function (s) {
      s.el.hidden = false;
      var g = klaar.find(function (g) { return Math.hypot((g.x - s.px) * b, (g.y - s.py) * h) < ruimte * .95; });
      if (!g) { klaar.push({ x: s.px, y: s.py, leden: [s] }); return; }
      g.leden.push(s);
      g.x += (s.px - g.x) / g.leden.length;
      g.y += (s.py - g.y) / g.leden.length;
    });
    klaar.forEach(function (g) {
      if (g.leden.length < 2) return;
      g.leden.forEach(function (s) { s.el.hidden = true; });
      var k = document.createElement("button");
      k.type = "button";
      k.className = "speld groep";
      k.textContent = g.leden.length;
      k.setAttribute("aria-label", g.leden.length + " " + kaart.dataset.groep);
      k.style.left = g.x * 100 + "%";
      k.style.top = g.y * 100 + "%";
      k.addEventListener("click", function () { open(g); });
      blad.appendChild(k);
      groepen.push(k);
    });
    // Plaatsnamen van groot naar klein, zolang ze niet over een club of een andere naam vallen
    var vol = klaar.map(function (g) { var r = g.leden.length > 1 ? 21 : ruimte / 2 + 2; return [g.x * b - r, g.y * h - r, g.x * b + r, g.y * h + r]; });
    plaatsen.forEach(function (p, i) {
      var x = p.px * b, y = p.py * h, zij = p.b / 2 + 22, past = null;
      // Staat er een club op de stad zelf, dan de naam eronder, erboven of ernaast
      var bij = klaar.some(function (g) { return Math.hypot(g.x * b - x, g.y * h - y) < 17; });
      var plekken = bij ? [[0, 27], [0, -27], [zij, 0], [-zij, 0]] : [[0, 0]], vak;
      if (i < 14 + z * 14) past = plekken.find(function (q) {
        vak = [x + q[0] - p.b / 2, y + q[1] - 9, x + q[0] + p.b / 2, y + q[1] + 9];
        return vak[0] >= 0 && vak[2] <= b && vak[1] >= 0 && vak[3] <= h && !vol.some(function (v) { return raakt(v, vak); });
      });
      p.el.hidden = !past;
      if (past) p.el.style.margin = past[1] + "px 0 0 " + past[0] + "px";
      if (!p.el.hidden) vol.push(vak);
    });
  }

  function raakt(a, b) { return a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1]; }

  function open(g) {
    var xs = g.leden.map(function (s) { return s.px; }), ys = g.leden.map(function (s) { return s.py; });
    var b = venster.clientWidth, h = venster.clientHeight;
    var x0 = Math.min.apply(0, xs), x1 = Math.max.apply(0, xs), y0 = Math.min.apply(0, ys), y1 = Math.max.apply(0, ys);
    var nz = Math.min(MAX, .7 / Math.max(x1 - x0, y1 - y0, 1e-6));
    // Zelfde stadion, of zo dichtbij dat inzoomen niet helpt: allemaal tonen
    if (Math.max((x1 - x0) * b, (y1 - y0) * h) * MAX < 34 || z >= MAX) return toon(g.leden);
    nz = Math.max(nz, Math.min(MAX, z * 1.6));
    zet(nz, b / 2 - (x0 + x1) / 2 * b * nz, h / 2 - (y0 + y1) / 2 * h * nz, true);
  }

  function toon(leden) {
    var lijst = document.createElement("ul");
    lijst.className = "lijst";
    leden.forEach(function (s) {
      var rij = document.getElementById(s.el.hash.slice(1));
      if (!rij) return;
      rij = rij.cloneNode(true);
      rij.removeAttribute("id");
      lijst.appendChild(rij);
    });
    spelden.forEach(function (s) { if (leden.indexOf(s) < 0) s.el.removeAttribute("aria-current"); else s.el.setAttribute("aria-current", "true"); });
    info.replaceChildren(lijst);
  }

  spelden.forEach(function (s) {
    s.el.draggable = false;
    s.el.addEventListener("click", function (e) { e.preventDefault(); toon([s]); });
  });
  knoppen.addEventListener("click", function (e) {
    var k = e.target.closest("[data-zoom]"), b = venster.clientWidth / 2, h = venster.clientHeight / 2;
    if (!k) return;
    if (k.dataset.zoom === "heel") zet(1, 0, 0, true); else zoom(k.dataset.zoom === "in" ? 2 : .5, b, h, true);
  });

  // Slepen met één vinger (als je bent ingezoomd) en knijpen met twee
  var vingers = {}, gesleept = false;
  function stand() {
    var p = Object.keys(vingers).map(function (i) { return vingers[i]; }), v = venster.getBoundingClientRect();
    if (p.length < 2) return p[0] && { x: p[0].x - v.left, y: p[0].y - v.top, d: 0 };
    return { x: (p[0].x + p[1].x) / 2 - v.left, y: (p[0].y + p[1].y) / 2 - v.top, d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) };
  }
  venster.addEventListener("pointerdown", function (e) {
    if (!Object.keys(vingers).length) gesleept = false;
    if (e.target.closest(".sk-knoppen") || e.button) return;
    vingers[e.pointerId] = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY };
  });
  window.addEventListener("pointermove", function (e) {
    var v = vingers[e.pointerId];
    if (!v) return;
    var oud = stand();
    v.x = e.clientX; v.y = e.clientY;
    if (!gesleept && Math.hypot(v.x - v.x0, v.y - v.y0) < 6) return;
    gesleept = true;
    var nu = stand();
    if (oud.d && nu.d) zoom(nu.d / oud.d, oud.x, oud.y);
    if (z > 1) zet(z, x + nu.x - oud.x, y + nu.y - oud.y);
  });
  ["pointerup", "pointercancel"].forEach(function (soort) { window.addEventListener(soort, function (e) { delete vingers[e.pointerId]; }); });
  venster.addEventListener("click", function (e) { if (gesleept) { e.preventDefault(); e.stopPropagation(); gesleept = false; } }, true);
  venster.addEventListener("dblclick", function (e) {
    if (e.target.closest(".speld, .sk-knoppen")) return;
    var v = venster.getBoundingClientRect();
    zoom(2, e.clientX - v.left, e.clientY - v.top, true);
  });
  // Muiswiel alleen met Ctrl of Cmd (en knijpen op een trackpad), zodat de pagina gewoon blijft scrollen
  venster.addEventListener("wheel", function (e) {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    var v = venster.getBoundingClientRect();
    zoom(Math.exp(-e.deltaY / 200), e.clientX - v.left, e.clientY - v.top);
  }, { passive: false });
  var breedte = venster.clientWidth;
  window.addEventListener("resize", function () {
    if (venster.clientWidth === breedte) return;
    var f = venster.clientWidth / breedte;
    breedte = venster.clientWidth;
    zet(z, x * f, y * f);
    groepeer();
  });
  zet(1, 0, 0);
  groepeer();
});
