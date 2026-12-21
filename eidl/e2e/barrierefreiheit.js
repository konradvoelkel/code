// Barrierefreiheit und Ruhe beim Laden, im echten Browser gemessen.
//   node eidl/e2e/barrierefreiheit.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Warum es diese Probe gibt (18.11.2026): der SEO-Durchgang am Morgen hat Lighthouse gegen die
// ausgelieferte Seite laufen lassen. Die Startseite stand bei 100 in allen drei Kategorien, die
// **Kursseite bei 76 in der Barrierefreiheit** und bei einem **CLS von 0,287** -- und das sind
// keine Suchmaschinenzahlen, das sieht jede Studierende. Lighthouse nennt die Klassen, nicht die
// Elemente, also ist hier selbst gemessen worden. Gefunden wurden bei 412 px Breite:
//
//   * zwei Bedienelemente **ohne zugaenglichen Namen**: der Symbolknopf des Menues (`faBars`) und
//     der Symbollink „Editor gross" (`faExpand`). Eine Vorlesestimme sagt dazu „Schaltflaeche".
//   * ein **Eingabefeld ohne Beschriftung**: die Zeile der Python-Konsole, ein randloses `input`
//     hinter einem `>>>`.
//   * **vier Kontrastbefunde, die zwei Farben sind**: weiss auf Bootstraps `#007bff` (3,98 : 1,
//     drei Knoepfe) und `#007bff` auf `#f8f9fa` (3,78 : 1, der Link in der Leiste). AA will 4,5.
//   * **ein** Sprung von 0,3876 bei etwa 620 ms -- nicht drei. Siehe `laedtNoch` in App.js.
//
// Die Messung hatte beim ersten Lauf selbst zwei Fehler, und beide stehen hier als Warnung:
//   1. Die Kontrastrechnung warf den Alphawert weg. `code` traegt im GitHub-Stylesheet
//      `rgba(27,31,35,0.05)`, also hat sie Schwarz auf Fast-Schwarz gemessen und 1,27 : 1
//      gemeldet -- drei falsche Befunde. Ein Hintergrund mit Alpha wird **ueber** den
//      darunterliegenden gelegt, und das tut `hinterFarbe()` unten Schicht fuer Schicht.
//   2. „Link nur ueber Farbe erkennbar" zaehlte den Symbollink mit, weil sein Elternelement der
//      ganze Seiteninhalt ist. Gezaehlt wird jetzt nur direkt umgebender Textknoten.
//
// Die Gegenproben sind eingebaut, damit sie nicht im Kommentar verrotten. Jede muss rot sein:
//
//   EIDL_GEGENPROBE=knopf     node eidl/e2e/barrierefreiheit.js <URL>   # Punkt 2 wird rot
//   EIDL_GEGENPROBE=feld      ...                                       # Punkt 3 wird rot
//   EIDL_GEGENPROBE=kontrast  ...                                       # Punkt 4 wird rot
//   EIDL_GEGENPROBE=farblink  ...                                       # Punkt 5 wird rot
//   EIDL_GEGENPROBE=sprung    ...                                       # Punkt 1 wird rot
//   EIDL_GEGENPROBE=falle     ...                                       # Punkt 8 wird rot
//   EIDL_GEGENPROBE=fokus     ...                                       # Punkt 9 wird rot
//   EIDL_GEGENPROBE=stumm     ...                                       # Punkt 10 wird rot
//   EIDL_GEGENPROBE=fremdfarbe ...                                      # Punkt 13 wird rot
//   EIDL_GEGENPROBE=dunkelkontrast ...                                  # Punkt 13 wird rot
//   EIDL_GEGENPROBE=zugeklappt ...                                      # Punkt 14 wird rot
//   EIDL_GEGENPROBE=weisspopup ...                                      # Punkt 15 wird rot
//   EIDL_GEGENPROBE=nurschatten ...                                     # Punkt 16 wird rot
//   EIDL_GEGENPROBE=ohnemain  ...                                       # Punkt 17 wird rot
//   EIDL_GEGENPROBE=fokusweg  ...                                       # Punkt 18 wird rot
//   EIDL_GEGENPROBE=festepx   ...                                       # Punkt 19 wird rot
//   EIDL_GEGENPROBE=keindialog ...                                      # Punkt 20 und 21 werden rot
//   EIDL_GEGENPROBE=menuefalle ...                                      # Punkt 20 wird rot
//   EIDL_GEGENPROBE=zweispaltig ...                                     # Punkt 22 wird rot
//   EIDL_GEGENPROBE=oklch     ...                                       # Punkt 4 wird rot --
//                                 und zwar NUR, wenn oklch richtig umgerechnet wird (s. unten)
//
// Der Fehler wird erst nach dem Laden eingesetzt, also messen die Punkte dieselbe Seite wie im
// echten Lauf -- nur mit einem Element mehr. „sprung" ruehrt dagegen am Layout, nachdem der
// Beobachter schon laeuft: das beweist, dass er ueberhaupt etwas sehen kann, und nicht nur, dass
// beim Laden nichts passierte.
//
// Punkt 7 ist die Probe auf die Probe in der anderen Richtung: er zaehlt, wie viele Elemente
// ueberhaupt gemessen wurden. Ohne ihn waere eine leere Seite in jeder Hinsicht barrierefrei.
//
// ---- Zweite Runde, 18.11.2026: die Punkte 8 bis 12 ----
//
// Die erste Runde hat gemessen, was *steht*. Diese misst, was *geht*. Gefunden wurde dabei das
// Schwerste bisher:
//
//   * **Eine Tastaturfalle im Editor** (WCAG 2.1.2, Stufe A). Tab, Shift+Tab und Esc+Tab fuehrten
//     alle wieder in den Ace-Editor; in 25 Tabulatorspruengen war die Python-Konsole nicht zu
//     erreichen. Wer mit der Tastatur bedient, kam nach dem Editor weder weiter noch zurueck --
//     und damit nie an das Terminal, dessen Eingabezeile einen Tag zuvor gerade erst beschriftet
//     worden war. Behoben mit Aces `enableKeyboardAccessibility`.
//   * **Keine einzige Live-Region.** Wer den Code ausfuehrt, bekam eine hellgelbe Blende und
//     einen roten Punkt an einer zugeklappten Box -- fuer eine Vorlesestimme beides still. Das
//     Herzstueck des Kurses, die Antwort auf „habe ich es richtig gemacht?", war nicht hoerbar.
//     Behoben mit `role="status"` fuer die Grader-Antwort und `role="log"` fuer die Ausgabe.
//   * **Kein Fokusring auf der Konsoleneingabe**, weil in `shell/defs/styles/Terminal.js`
//     `outline: 'none'` stand -- mit dem Kommentar „Fix for outline showing up on some browsers".
//   * Aces Tastaturhinweise waren **englisch** auf einer deutschen Seite.
//
// Punkt 12 fuehrt dafuer echten Code aus und wartet auf die Antwort des Graders. Das kostet etwa
// eine halbe Minute und ist der Punkt, auf den es ankommt: eine Live-Region, die es gibt und die
// leer bleibt, ist nichts wert.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
// 412 x 915 ist, was Lighthouse mobil nimmt. Die schmale Spalte ist der Grund, warum der
// Platzhaltertitel dort zweizeilig war -- auf dem Schreibtisch faellt das nicht auf.
const BREITE = 412, HOEHE = 915;
// „Gut" beginnt laut Google unter 0,1; wir hatten 0,3876. Die Grenze hier ist 0,05, weil nach der
// Behebung **null** gemessen wurde: eine Grenze, die weit ueber dem Gemessenen liegt, merkt einen
// Rueckfall nicht.
const CLS_GRENZE = 0.05;

const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

// Im Browser ausgefuehrt: setzt genau einen Fehler ein, den diese Probe finden muss.
function fehlerEinsetzen(art) {
  const d = document;
  if (art === "knopf") {
    const b = d.createElement("button");
    b.textContent = "";                       // kein Text, kein aria-label, nichts
    b.style.cssText = "width:40px;height:40px";
    d.body.append(b);
    return "ein Knopf ohne jeden Namen";
  }
  if (art === "feld") {
    const i = d.createElement("input");
    i.type = "text";
    i.style.cssText = "width:120px;height:24px";
    d.body.append(i);
    return "ein Eingabefeld ohne Beschriftung";
  }
  if (art === "kontrast") {
    const p = d.createElement("p");
    p.textContent = "Kaum zu lesen.";
    p.style.cssText = "color:#99aadd;background:#ffffff;font-size:16px";
    d.body.append(p);
    return "hellblauer Text auf Weiss (2,0 : 1)";
  }
  if (art === "farblink") {
    const p = d.createElement("p");
    p.append(d.createTextNode("Sehr viel umgebender Text vor dem Link, "));
    const a = d.createElement("a");
    a.href = "#";
    a.textContent = "dieser hier";
    a.style.cssText = "text-decoration:none;color:#0062cc";
    p.append(a);
    p.append(d.createTextNode(", und danach noch mehr."));
    d.body.append(p);
    return "ein unterstreichungsloser Link mitten im Text";
  }
  if (art === "falle") {
    // Die Konsole aus der Tabulatorreihenfolge nehmen -- dann fuehrt kein Weg mehr dorthin.
    const i = d.querySelector('input[name="react-console-emulator__input"]');
    if (!i) return "kein Konsolenfeld gefunden -- die Gegenprobe greift nicht";
    i.setAttribute("tabindex", "-1");
    return "die Konsoleneingabe aus der Tabulatorreihenfolge genommen";
  }
  if (art === "fokus") {
    const b = d.createElement("button");
    b.textContent = "Ohne Ring";
    b.style.cssText = "outline:none;box-shadow:none;width:90px;height:30px";
    b.addEventListener("focus", () => { b.style.outline = "none"; b.style.boxShadow = "none"; });
    d.body.append(b);
    return "ein Knopf, der den Fokus nicht zeigt";
  }
  if (art === "oklch") {
    // Die schaerfste der Gegenproben: sie unterscheidet „richtig gelesen" von „falsch gelesen",
    // was die gruenen Haken allein nicht koennen. `oklch(0.70 0.10 295.1)` ist auf Weiss
    //   * **2,75 : 1**, wenn die Farbe richtig nach sRGB umgerechnet wird -> Punkt 4 wird rot;
    //   * **8,59 : 1**, wenn jemand die drei Zahlen fuer Rot/Gruen/Blau haelt (0,7/0,1/295 ist
    //     dann fast Schwarz) -> Punkt 4 bliebe gruen, und die Probe waere wertlos.
    // Bleibt diese Gegenprobe also gruen, ist die Umrechnung kaputt -- nicht die Seite.
    const p = d.createElement("p");
    p.textContent = "Blasses Flieder auf Weiss.";
    p.style.cssText = "color: oklch(0.70 0.10 295.1); background: #ffffff; font-size: 16px";
    d.body.append(p);
    return "flieder oklch(0.70 0.10 295.1) auf Weiss -- richtig gelesen 2,75 : 1, als RGB missverstanden 8,59 : 1";
  }
  if (art === "fremdfarbe") {
    // Eine Schreibweise, die die Probe nicht kennt. Sie muss das sagen, nicht raten.
    const p = d.createElement("p");
    p.textContent = "In einem fremden Farbraum.";
    p.style.cssText = "color: color(display-p3 0.2 0.3 0.4); font-size:16px";
    d.body.append(p);
    return `ein Absatz in color(display-p3 …), berechnet als ${getComputedStyle(p).color}`;
  }
  if (art === "stumm") {
    for (const e of d.querySelectorAll("[aria-live],[role=status],[role=log],[role=alert]")) {
      e.removeAttribute("aria-live");
      e.removeAttribute("role");
    }
    return "allen Live-Regionen die Rolle genommen";
  }
  if (art === "sprung") {
    const h = d.querySelector("h1");
    if (!h) return "kein h1 gefunden -- die Gegenprobe greift nicht";
    h.style.height = "400px";                 // schiebt alles darunter nach unten
    return "die Ueberschrift auf 400 px aufgeblasen";
  }
  if (art === "zugeklappt") {
    // Den Stand vor dem 22.11.2026 herstellen: zugeklappte Boxen nur 0 hoch, aber nicht inert.
    const zu = [...d.querySelectorAll(".card__contentOuter[inert]")];
    for (const e of zu) e.removeAttribute("inert");
    return `${zu.length} zugeklappten Aufklappboxen das inert genommen`;
  }
  // `weisspopup` und `nurschatten` greifen erst in Punkt 15 und 16, auf deren eigenen Seiten.
  if (["weisspopup", "nurschatten", "ohnemain", "fokusweg", "festepx", "keindialog", "menuefalle", "zweispaltig"].includes(art)) {
    return "wird in Punkt 15 bis 19 auf deren eigenen Seiten eingesetzt";
  }
  return `unbekannte Gegenprobe "${art}"`;
}

// Im Browser ausgefuehrt. Alles in einer Funktion, damit es als ein `evaluate` geht.
function messen() {
  const sichtbar = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"
      && s.opacity !== "0";
  };
  const pfad = (el) => {
    const t = [];
    for (let e = el; e && e.nodeType === 1 && t.length < 4; e = e.parentElement) {
      t.unshift(e.nodeName.toLowerCase() + (e.id ? "#" + e.id : "")
        + (e.className && typeof e.className === "string" && e.className.trim()
          ? "." + e.className.trim().split(/\s+/).slice(0, 2).join(".") : ""));
    }
    return t.join(">");
  };

  // Der zugaengliche Name, so weit er ohne Plattform-API zu haben ist: aria-label, aria-labelledby,
  // title, der eigene Text, und alt eines enthaltenen Bildes.
  const name = (el) =>
    (el.getAttribute("aria-label") || "").trim()
    || (el.getAttribute("aria-labelledby")
      ? (document.getElementById(el.getAttribute("aria-labelledby"))?.textContent || "").trim() : "")
    || (el.getAttribute("title") || "").trim()
    || (el.textContent || "").trim()
    || (el.querySelector("img[alt], svg title")?.textContent
      || el.querySelector("img[alt]")?.getAttribute("alt") || "").trim();

  const ohneNamen = [];
  let bedienelemente = 0;
  for (const el of document.querySelectorAll('button, a[href], [role="button"], [role="link"], summary')) {
    if (!sichtbar(el)) continue;
    bedienelemente++;
    if (!name(el)) ohneNamen.push({ pfad: pfad(el), html: el.outerHTML.slice(0, 120) });
  }

  const ohneBeschriftung = [];
  let eingaben = 0;
  for (const el of document.querySelectorAll("input, select, textarea")) {
    if (!sichtbar(el) || el.type === "hidden") continue;
    eingaben++;
    const hat = (el.labels && el.labels.length) || el.getAttribute("aria-label")
      || el.getAttribute("aria-labelledby") || el.getAttribute("title") || el.closest("label");
    if (!hat) ohneBeschriftung.push({ pfad: pfad(el), typ: el.type || el.nodeName });
  }

  // --- Kontrast nach WCAG 2.1, mit Alpha ---
  //
  // **Warum das hier mehr ist als ein Zahlen-Regex** (18.11.2026): `getComputedStyle` gibt die
  // Farbe in dem Farbraum zurueck, in dem sie *geschrieben* steht. Chromium 159 liefert fuer
  // `color: oklch(0.521 0.119 295.1)` genau diese Zeichenkette -- und ein Regex ueber die Zahlen
  // haelt dann `0.521, 0.119, 295.1` fuer Rot, Gruen und Blau. Das Ergebnis waere nicht „keine
  // Messung", sondern eine **falsche**, und sie faellt nicht auf, weil 0,5/0,1/295 ein
  // plausibles Verhaeltnis ergibt. Gemessen, bevor die Marke auf `oklch()` umgestellt wurde.
  //
  // Darum: jede Schreibweise, die hier nicht ausdruecklich verstanden wird, landet in
  // `unlesbar` und bricht Punkt 13. Lieber laut nicht messen als leise falsch.
  const unlesbar = [];
  const farbe = (s) => {
    if (!s) return null;
    const txt = s.trim();
    if (/^(transparent|rgba?\(\s*0[,\s]+0[,\s]+0[,\s]*[,/]\s*0\s*\))$/.test(txt)) return [0, 0, 0, 0];
    const z = (txt.match(/-?[\d.]+%?/g) || []);
    const wert = (t, voll) => t && t.endsWith("%") ? parseFloat(t) / 100 * voll : parseFloat(t);
    if (/^rgba?\(/.test(txt)) {
      if (z.length < 3) { unlesbar.push(txt); return null; }
      return [wert(z[0], 255), wert(z[1], 255), wert(z[2], 255), z.length > 3 ? wert(z[3], 1) : 1];
    }
    // `color(srgb r g b)` kommt heraus, wo Chromium einen eigenen Farbraum nennt.
    if (/^color\(\s*srgb\b/.test(txt)) {
      if (z.length < 3) { unlesbar.push(txt); return null; }
      return [z[0] * 255, z[1] * 255, z[2] * 255, z.length > 3 ? wert(z[3], 1) : 1];
    }
    // `oklch(...)` und `oklab(...)` teilen sich den Rueckweg; `color-mix(in oklab, …)` loest
    // Chromium 159 zu `oklab(L a b)` auf, und unsere eigene CSS benutzt color-mix fuer Hover und
    // Fokusring -- diese Schreibweise entsteht also durch uns und nicht durch Zufall.
    if (/^okl(ch|ab)\(/.test(txt)) {
      if (z.length < 3) { unlesbar.push(txt); return null; }
      const L = wert(z[0], 1);
      let a, b;
      if (txt.startsWith("oklch")) {
        const C = wert(z[1], 0.4), H = parseFloat(z[2]);
        a = C * Math.cos(H * Math.PI / 180);
        b = C * Math.sin(H * Math.PI / 180);
      } else {
        a = wert(z[1], 0.4);
        b = wert(z[2], 0.4);
      }
      // Oklab -> lineares sRGB (Ottosson), dann Gamma.
      const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
      const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
      const s_ = L - 0.0894841775 * a - 1.2914855480 * b;
      const l3 = l_ ** 3, m3 = m_ ** 3, s3 = s_ ** 3;
      const lin = [
        +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3,
        -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3,
        -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3,
      ];
      const gamma = (v) => {
        v = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(Math.max(v, 0), 1 / 2.4) - 0.055;
        return Math.min(255, Math.max(0, v * 255));
      };
      return [gamma(lin[0]), gamma(lin[1]), gamma(lin[2]), z.length > 3 ? wert(z[3], 1) : 1];
    }
    unlesbar.push(txt);
    return null;
  };
  const zahlen = farbe;
  const ueber = (vorn, hinten) => [0, 1, 2].map((i) => vorn[3] * vorn[i] + (1 - vorn[3]) * hinten[i]);
  // Schichtet jeden Hintergrund mit Alpha auf den darunterliegenden, bis einer deckend ist.
  const hinterFarbe = (el) => {
    const schichten = [];
    for (let e = el; e; e = e.parentElement) {
      const c = zahlen(getComputedStyle(e).backgroundColor);
      if (!c || c[3] === 0) continue;
      schichten.push(c);
      if (c[3] === 1) break;
    }
    let farbe = [255, 255, 255];
    for (const c of schichten.reverse()) farbe = ueber(c, farbe);
    return farbe;
  };
  const helligkeit = (c) => {
    const [r, g, b] = c.map((v) => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const verhaeltnis = (a, b) => {
    const [l1, l2] = [helligkeit(a), helligkeit(b)].sort((x, y) => y - x);
    return (l1 + 0.05) / (l2 + 0.05);
  };

  const schwach = [];
  let textstellen = 0;
  const gesehen = new Set();
  for (const el of document.querySelectorAll("body *")) {
    let eigenerText = "";
    for (const k of el.childNodes) if (k.nodeType === 3) eigenerText += k.textContent;
    eigenerText = eigenerText.trim();
    if (!eigenerText || !sichtbar(el)) continue;
    const s = getComputedStyle(el);
    const vg0 = zahlen(s.color);
    if (!vg0) continue;
    textstellen++;
    const hg = hinterFarbe(el);
    const vg = vg0[3] === 1 ? vg0.slice(0, 3) : ueber(vg0, hg);
    const v = verhaeltnis(vg, hg);
    const px = parseFloat(s.fontSize);
    // AA: 3 : 1 gilt ab 24 px, oder ab 18,66 px bei fettem Text.
    const gross = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight, 10) >= 700);
    const grenze = gross ? 3 : 4.5;
    if (v < grenze) {
      const k = `${pfad(el)}|${s.color}|${Math.round(v * 10)}`;
      if (gesehen.has(k)) continue;
      gesehen.add(k);
      schwach.push({
        pfad: pfad(el), text: eigenerText.slice(0, 40), farbe: s.color,
        hinter: `rgb(${hg.map(Math.round).join(", ")})`, px: Math.round(px * 10) / 10,
        gemessen: Math.round(v * 100) / 100, verlangt: grenze,
      });
    }
  }

  // --- Links, die sich im Fliesstext nur durch die Farbe vom Text unterscheiden ---
  const nurFarbe = [];
  for (const a of document.querySelectorAll("a[href]")) {
    if (!sichtbar(a)) continue;
    if (getComputedStyle(a).textDecorationLine !== "none") continue;
    if (!(a.textContent || "").trim()) continue;      // Symbolknopf, zaehlt oben unter „ohne Namen"
    if (a.classList.contains("btn")) continue;        // sieht aus wie ein Knopf, nicht wie ein Link
    const eltern = a.parentElement;
    if (!eltern || !/^(P|LI|TD|SPAN|DIV)$/.test(eltern.nodeName)) continue;
    // Nur direkt umgebender Textknoten zaehlt -- `textContent` des Elternelements waere die
    // ganze Seite, und daran ist die erste Fassung dieser Messung gescheitert.
    let direkt = "";
    for (const k of eltern.childNodes) if (k.nodeType === 3) direkt += k.textContent;
    if (direkt.trim().length < 10) continue;
    nurFarbe.push({ pfad: pfad(a), text: (a.textContent || "").trim().slice(0, 30) });
  }

  return {
    ohneNamen, ohneBeschriftung, schwach, nurFarbe,
    unlesbar: [...new Set(unlesbar)],
    bedienelemente, eingaben, textstellen,
    sprache: document.documentElement.lang,
    spruenge: window.__eidlSpruenge || [],
  };
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: BREITE, height: HOEHE } });

  // Der Beobachter muss vor dem ersten Bild stehen, sonst sieht er den Sprung nicht, auf den es
  // ankommt. `buffered: true` holt zusaetzlich nach, was vor dem Registrieren passiert ist.
  await page.addInitScript(() => {
    window.__eidlSpruenge = [];
    new PerformanceObserver((liste) => {
      for (const e of liste.getEntries()) {
        if (e.hadRecentInput) continue;
        window.__eidlSpruenge.push({
          wert: e.value,
          zeit: Math.round(e.startTime),
          quellen: (e.sources || []).map((s) => (s.node ? s.node.nodeName : "(weg)")
            + (s.node && s.node.id ? "#" + s.node.id : "")),
        });
      }
    }).observe({ type: "layout-shift", buffered: true });
  });

  await page.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
  // Auf den Aufgabentext warten, nicht auf eine Uhr: davor ist die Seite die Ladeansicht.
  await page.waitForFunction(
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
    { timeout: 30000 },
  );
  // Pyodide laeuft danach noch an und schreibt ins Terminal -- genau in dieser Phase sprang es
  // vorher ein zweites Mal. Also messen, nachdem die Konsole bereit ist.
  await page.waitForFunction(
    () => /\$|>>>/.test(document.querySelector(".terminal")?.textContent || "")
      && !!document.querySelector('input[name="react-console-emulator__input"]'),
    { timeout: 60000 },
  ).catch(() => {});
  await page.waitForTimeout(3000);

  if (GEGENPROBE) {
    const was = await page.evaluate(fehlerEinsetzen, GEGENPROBE);
    // Zwei Bilder abwarten, damit ein Layoutsprung beim Beobachter ankommt.
    await page.waitForTimeout(1000);
    console.log(`GEGENPROBE "${GEGENPROBE}": ${was}. Diese Probe MUSS jetzt rot sein.\n`);
  }

  const m = await page.evaluate(messen);
  const cls = m.spruenge.reduce((s, e) => s + e.wert, 0);

  // ---------- 1: Ruhe beim Laden ----------
  const grosse = m.spruenge.filter((e) => e.wert >= 0.001)
    .map((e) => `${e.wert.toFixed(4)}@${e.zeit}ms[${e.quellen.join(",")}]`);
  sagt(cls <= CLS_GRENZE,
    `CLS ${cls.toFixed(4)} <= ${CLS_GRENZE} bei ${BREITE}x${HOEHE}`
    + ` (${m.spruenge.length} Eintraege${grosse.length ? ": " + grosse.join(" ") : ""})`);

  // ---------- 2 bis 4: die drei Klassen aus dem Lighthouse-Befund ----------
  sagt(m.ohneNamen.length === 0,
    `alle ${m.bedienelemente} sichtbaren Bedienelemente haben einen zugaenglichen Namen`
    + (m.ohneNamen.length ? ` -- ohne: ${JSON.stringify(m.ohneNamen)}` : ""));

  sagt(m.ohneBeschriftung.length === 0,
    `alle ${m.eingaben} sichtbaren Eingabefelder sind beschriftet`
    + (m.ohneBeschriftung.length ? ` -- ohne: ${JSON.stringify(m.ohneBeschriftung)}` : ""));

  sagt(m.schwach.length === 0,
    `alle ${m.textstellen} Textstellen erreichen den AA-Kontrast`
    + (m.schwach.length ? ` -- zu schwach: ${JSON.stringify(m.schwach)}` : ""));

  // ---------- 5: Links, die nur farbig sind ----------
  sagt(m.nurFarbe.length === 0,
    `kein Link im Fliesstext ist allein durch die Farbe zu erkennen`
    + (m.nurFarbe.length ? ` -- ${JSON.stringify(m.nurFarbe)}` : ""));

  // ---------- 6: die Sprache, von der Vorlesestimmen leben ----------
  sagt(m.sprache === "de", `<html lang> ist "${m.sprache}"`);

  // ---------- 7: die Probe auf die Probe ----------
  // Ohne diesen Punkt waere eine leere Seite in jeder Hinsicht barrierefrei. Die Zahlen sind die
  // am 18.11.2026 gemessenen, mit Luft nach unten: weniger heisst, die Seite ist nicht fertig
  // geladen und die Punkte 2 bis 5 haben nichts gesehen.
  sagt(m.bedienelemente >= 5 && m.eingaben >= 1 && m.textstellen >= 30,
    `gemessen wurde eine geladene Seite: ${m.bedienelemente} Bedienelemente,`
    + ` ${m.eingaben} Eingabefelder, ${m.textstellen} Textstellen`);

  // ---------- 8 bis 11: was *geht*, nicht was steht ----------
  // Die Tabulatorreihenfolge vom Anfang der Seite durchlaufen. Der Einstieg ist mit Absicht die
  // Tastatur und nicht ein Klick: wer in den Editor *klickt*, landet direkt im Bearbeitungsmodus,
  // und dann faengt Ace den Tabulator ab -- zu Recht, man will ja einruecken. Die Falle war, dass
  // es von dort keinen Weg hinaus gab.
  await page.evaluate(() => { document.body.setAttribute("tabindex", "-1"); document.body.focus(); });
  const stopps = [];
  let konsoleErreicht = false;
  for (let i = 0; i < 30; i++) {
    await page.keyboard.press("Tab");
    const f = await page.evaluate(() => {
      const e = document.activeElement;
      if (!e || e === document.body || e === document.documentElement) return null;
      const st = getComputedStyle(e);
      return {
        tag: e.nodeName.toLowerCase() + (e.className && typeof e.className === "string"
          ? "." + e.className.trim().split(/\s+/).slice(0, 2).join(".") : ""),
        name: (e.getAttribute("aria-label") || e.getAttribute("title") || (e.textContent || "").trim()).slice(0, 40),
        konsole: e.matches('input[name="react-console-emulator__input"]'),
        // In einer zugeklappten Aufklappbox (Hoehe 0) oder sonst unsichtbar: dort darf kein
        // Tabulatorstopp liegen (Punkt 14).
        versteckt: (() => {
          const r = e.getBoundingClientRect();
          const box = e.closest(".card__contentOuter");
          return r.width === 0 || r.height === 0
            || (!!box && box.getBoundingClientRect().height < 1);
        })(),
        // Ein durchsichtiger Umriss zaehlt nicht: er ist der Rueckfall fuer „Erzwungene Farben"
        // (Punkt 16) und sonst unsichtbar. Die erste Fassung zaehlte ihn mit und liess am
        // 22.11.2026 einen Knopf ohne sichtbaren Fokus durch.
        zeigtFokus: (st.outlineStyle !== "none" && parseFloat(st.outlineWidth) > 0
          && !/rgba\([^)]*,\s*0\)|transparent/.test(st.outlineColor)) || st.boxShadow !== "none",
      };
    });
    if (!f) break;                               // Fokus hat das Dokument verlassen: Runde zu Ende
    if (f.konsole) konsoleErreicht = true;
    if (stopps.length && f.tag === stopps[0].tag && f.name === stopps[0].name) break;  // Runde geschlossen
    stopps.push(f);
  }

  sagt(konsoleErreicht,
    `keine Tastaturfalle: die Python-Konsole ist in ${stopps.length} Tabulatorstopps erreichbar`
    + (konsoleErreicht ? "" : ` -- durchlaufen: ${stopps.map((f) => f.tag).join(" > ")}`));

  const ohneRing = stopps.filter((f) => !f.zeigtFokus);
  sagt(ohneRing.length === 0,
    `alle ${stopps.length} Tabulatorstopps zeigen den Fokus`
    + (ohneRing.length ? ` -- ohne: ${JSON.stringify(ohneRing.map((f) => `${f.tag} „${f.name}"`))}` : ""));

  // ---------- 14: kein Stopp in einer zugeklappten Box ----------
  // Bis zum 22.11.2026 hatte der zugeklappte Inhalt nur `height: 0` und `overflow: hidden`: man
  // tabbte auf „Hinweis anzeigen" in einer Box, die zu war (Prüfung gegen Modern Web Guidance, Punkt 1).
  // Die Probe auf die Probe steht daneben: ohne Stopps an den Kopfzeilen der Boxen hat die Runde
  // die Boxen gar nicht erreicht, und dann sagt „keiner versteckt" nichts.
  const versteckt = stopps.filter((f) => f.versteckt);
  const boxKoepfe = stopps.filter((f) => /card__trigger/.test(f.tag)).length;
  sagt(versteckt.length === 0 && boxKoepfe >= 3,
    `kein Tabulatorstopp liegt in einer zugeklappten Box (${boxKoepfe} Kopfzeilen erreicht)`
    + (versteckt.length ? ` -- versteckt: ${JSON.stringify(versteckt.map((f) => `${f.tag} „${f.name}"`))}` : ""));

  const regionen = await page.evaluate(() => ({
    status: [...document.querySelectorAll('[role="status"], [aria-live="polite"]')].length,
    log: [...document.querySelectorAll('[role="log"]')].length,
    logBeschriftet: [...document.querySelectorAll('[role="log"]')].every((e) => !!e.getAttribute("aria-label")),
  }));
  sagt(regionen.status >= 1 && regionen.log >= 1 && regionen.logBeschriftet,
    `es gibt eine Statusregion (${regionen.status}) und eine beschriftete Log-Region fuer die`
    + ` Ausgabe (${regionen.log})`);

  // Aces Tastaturhinweise stehen in der Seitensprache, nicht in der des Pakets.
  const aceLabels = await page.evaluate(() => [...document.querySelectorAll(".ace_scroller, .ace_gutter")]
    .map((e) => e.getAttribute("aria-label") || ""));
  const englisch = aceLabels.filter((t) => /press Enter|press Escape|Editor content|Editor gutter/.test(t));
  sagt(aceLabels.length >= 2 && englisch.length === 0,
    `die ${aceLabels.length} Tastaturhinweise des Editors stehen in der Seitensprache`
    + (englisch.length ? ` -- noch englisch: ${JSON.stringify(englisch)}` : ` (${JSON.stringify(aceLabels[0].slice(0, 40))})`));

  // ---------- 13: hat die Probe ueberhaupt alles lesen koennen? ----------
  // Steht hier etwas, ist Punkt 4 nicht „bestanden", sondern „nicht gemessen".
  sagt(m.unlesbar.length === 0,
    `jede Farbe der Seite war in einer Schreibweise, die diese Probe versteht`
    + (m.unlesbar.length ? ` -- unlesbar: ${JSON.stringify(m.unlesbar.slice(0, 6))}` : ""));

  // ---------- 12: und sagt sie auch wirklich etwas? ----------
  // Eine Live-Region, die es gibt und die leer bleibt, ist nichts wert. Also echten Code
  // ausfuehren und auf die Antwort des Graders warten. `result = 0` ist absichtlich falsch: die
  // Aufgabe verlangt einen Tensor der Form (5,).
  const statusText = () => page.evaluate(() =>
    (document.querySelector('[role="status"]')?.textContent || "").trim());
  const vorher = await statusText();
  await page.click(".ace_content");
  await page.keyboard.press("Control+A");
  await page.keyboard.press("Backspace");
  await page.keyboard.type("result = 0", {delay: 8});
  await page.click("button.btn-primary:has-text('Ausführen')").catch(() => {});
  let nachher = "";
  for (let i = 0; i < 40; i++) {
    await page.waitForTimeout(1000);
    nachher = await statusText();
    if (nachher && nachher !== vorher) break;
  }
  sagt(!!nachher && nachher !== vorher,
    `die Antwort des Graders kommt in der Statusregion an`
    + ` (${JSON.stringify(nachher.slice(0, 60))}${nachher.length > 60 ? " …" : ""})`);

  // ---------- 13: dasselbe noch einmal im DUNKLEN Schema ----------
  // Bis zum 18.11.2026 stand in `_marke.scss` und im Überarbeitungsplan, dass diese Probe
  // „nur das helle Schema misst" -- und solange die Kursseite per `eidl-nur-hell` gar nicht am
  // Dunkelmodus teilnahm, war das ehrlich. Seit sie teilnimmt, waere es eine Luecke: ein zweites
  // Schema ist ein zweiter Satz Farben, und ungemessene Farben sind genau die, die durchfallen.
  //
  // Gemessen wird mit **derselben** Funktion `messen()`, nicht mit einer zweiten Fassung. Ein
  // eigener Messapparat fuer das dunkle Schema waere eine zweite Fehlerquelle -- dieselbe
  // Begruendung wie beim Herausschneiden der Farbumrechnung in `aus_einem_guss.js`.
  const dunkelSeite = await browser.newPage({
    viewport: { width: BREITE, height: HOEHE },
    colorScheme: "dark",
  });
  await dunkelSeite.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
  await dunkelSeite.waitForFunction(
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
    { timeout: 30000 },
  ).catch(() => {});
  await dunkelSeite.waitForTimeout(3000);
  if (GEGENPROBE === "dunkelkontrast") {
    await dunkelSeite.evaluate(() => {
      const p = document.createElement("p");
      p.textContent = "Kaum zu lesen im Dunkeln.";
      // Auf dem dunklen Grund (L 0,195) ist das rund 1,6 : 1.
      p.style.cssText = "color: #3a3a3a; background: transparent; font-size: 16px";
      document.querySelector(".book-text")?.append(p);
    });
    await dunkelSeite.waitForTimeout(200);
  }
  const d = await dunkelSeite.evaluate(messen);
  const dunkelGrund = await dunkelSeite.evaluate(
    () => getComputedStyle(document.body).backgroundColor);
  sagt(d.schwach.length === 0 && d.textstellen >= 30 && d.unlesbar.length === 0,
    `im dunklen Schema (body ${dunkelGrund}) erreichen alle ${d.textstellen} Textstellen `
    + `AA, keine Farbe unlesbar`
    + (d.schwach.length ? ` -- ZU SCHWACH: ${JSON.stringify(d.schwach.slice(0, 6))}` : "")
    + (d.unlesbar.length ? ` -- unlesbar: ${JSON.stringify(d.unlesbar.slice(0, 4))}` : ""));

  // ---------- 15: die Einstellungen im DUNKLEN Schema ----------
  // Punkt 13 misst die Seite in ihrem Anfangszustand, und ein Popup gehoert nicht dazu. Bis zum
  // 22.11.2026 stand dort `background: white` unter fast weisser Schrift, rund 1,2 : 1
  // (Prüfung gegen Modern Web Guidance, Punkt 2). Also das Fenster oeffnen und mit derselben `messen()`
  // nachmessen; gezaehlt wird nur, was im Fenster steht.
  if (GEGENPROBE === "weisspopup") {
    // Nicht `.my-popup-content`: die Fenster erben dessen Regel per Sass-`@extend`, tragen die
    // Klasse aber nicht -- die erste Fassung dieser Gegenprobe traf darum nichts und war gruen.
    await dunkelSeite.addStyleTag({ content: ".menu-popup,.settings-modal{background:white !important}" });
  }
  await dunkelSeite.click('button[aria-label="Menü"]');
  await dunkelSeite.click('.menu-popup button:has-text("Einstellungen")');
  await dunkelSeite.waitForSelector(".settings-modal", { timeout: 5000 }).catch(() => {});
  await dunkelSeite.waitForTimeout(300);
  const fenster = await dunkelSeite.evaluate(messen);
  const imFenster = await dunkelSeite.evaluate(() =>
    [...document.querySelectorAll(".settings-modal *")].filter((e) =>
      [...e.childNodes].some((k) => k.nodeType === 3 && k.textContent.trim())).length);
  const schwachImFenster = fenster.schwach.filter((x) => /settings-modal|popup/.test(x.pfad));
  sagt(imFenster >= 2 && schwachImFenster.length === 0,
    `im dunklen Schema sind die ${imFenster} Textstellen der Einstellungen lesbar`
    + (schwachImFenster.length ? ` -- ZU SCHWACH: ${JSON.stringify(schwachImFenster.slice(0, 4))}` : ""));
  await dunkelSeite.close();

  // ---------- 16: der Fokus uebersteht „Erzwungene Farben" ----------
  // Im Hochkontrastmodus von Windows entfernt der Browser jeden `box-shadow` -- ein Fokusring,
  // der nur daraus besteht, ist dort unsichtbar (Prüfung gegen Modern Web Guidance, Punkt 7). Gemessen wird
  // in Chromiums Nachbildung des Modus: jeder Tabulatorstopp braucht einen Umriss.
  const kontrastSeite = await browser.newPage({
    viewport: { width: BREITE, height: HOEHE },
    forcedColors: "active",
  });
  await kontrastSeite.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
  await kontrastSeite.waitForFunction(
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
    { timeout: 30000 },
  ).catch(() => {});
  await kontrastSeite.waitForTimeout(2000);
  if (GEGENPROBE === "nurschatten") {
    await kontrastSeite.addStyleTag({ content: ".btn:focus-visible{outline:0 !important}" });
  }
  const erzwungen = await kontrastSeite.evaluate(() => matchMedia("(forced-colors: active)").matches);
  await kontrastSeite.evaluate(() => { document.body.setAttribute("tabindex", "-1"); document.body.focus(); });
  const ohneUmriss = [];
  let kontrastStopps = 0;
  for (let i = 0; i < 12; i++) {
    await kontrastSeite.keyboard.press("Tab");
    const f = await kontrastSeite.evaluate(() => {
      const e = document.activeElement;
      if (!e || e === document.body) return null;
      const st = getComputedStyle(e);
      return {
        tag: e.nodeName.toLowerCase() + (typeof e.className === "string" && e.className.trim()
          ? "." + e.className.trim().split(/\s+/).slice(0, 2).join(".") : ""),
        umriss: st.outlineStyle !== "none" && parseFloat(st.outlineWidth) > 0,
      };
    });
    if (!f) break;
    kontrastStopps++;
    if (!f.umriss) ohneUmriss.push(f.tag);
  }
  sagt(erzwungen && kontrastStopps >= 5 && ohneUmriss.length === 0,
    `mit „Erzwungenen Farben" zeigen die ersten ${kontrastStopps} Tabulatorstopps einen Umriss`
    + (erzwungen ? "" : " -- der Modus war gar nicht an")
    + (ohneUmriss.length ? ` -- ohne: ${JSON.stringify(ohneUmriss)}` : ""));
  await kontrastSeite.close();

  // ---------- 17 bis 19: Landmark, Fokus nach dem Seitenwechsel, Schriftgroesse ----------
  // Alle drei am 22.11.2026 behoben (Prüfung gegen Modern Web Guidance, „Offen, ohne Entscheidung").
  const s17 = await browser.newPage({ viewport: { width: BREITE, height: HOEHE } });
  await s17.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
  await s17.waitForFunction(
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
    { timeout: 30000 },
  ).catch(() => {});
  await s17.waitForTimeout(1500);
  if (GEGENPROBE === "ohnemain") {
    await s17.evaluate(() => {
      const m = document.querySelector("main.book-text");
      if (!m) return;
      const d = document.createElement("div");
      d.className = m.className;
      while (m.firstChild) d.append(m.firstChild);
      m.replaceWith(d);
    });
  }
  const landmark = await s17.evaluate(() => ({
    sichtbareMain: [...document.querySelectorAll("main")].filter((e) => e.getBoundingClientRect().height > 0).length,
    textDarin: !!document.querySelector("main #step-text-0"),
    farbschema: document.querySelector('meta[name="color-scheme"]')?.content || "",
  }));
  sagt(landmark.sichtbareMain === 1 && landmark.textDarin && landmark.farbschema === "light dark",
    `die Kursseite hat genau ein sichtbares <main> mit dem Aufgabentext darin (${landmark.sichtbareMain})`
    + ` und <meta name="color-scheme"> = "${landmark.farbschema}"`);

  // 18: „Vorige Seite" mit der Tastatur; danach muss der Fokus auf der Ueberschrift des neuen
  // Kapitels stehen und nicht auf `body`.
  const vorige = s17.locator("button.previous-button");
  let fokusDanach = "(kein Knopf „Vorige Seite“)";
  if (await vorige.count()) {
    const titelVorher = await s17.evaluate(() => document.querySelector(".book-text h1")?.textContent || "");
    if (GEGENPROBE === "fokusweg") {
      // Den Stand vor dem 22.11.2026 nachstellen: nach dem Wechsel liegt der Fokus auf `body`.
      await s17.evaluate(() => {
        new MutationObserver(() => { if (document.activeElement?.nodeName === "H1") document.activeElement.blur(); })
          .observe(document.body, { subtree: true, childList: true, attributes: true });
        document.addEventListener("focusin", (e) => { if (e.target.nodeName === "H1") e.target.blur(); }, true);
      });
    }
    await vorige.focus();
    await s17.keyboard.press("Enter");
    await s17.waitForFunction((t) => {
      const h = document.querySelector(".book-text h1")?.textContent || "";
      return h && h !== t;
    }, titelVorher, { timeout: 15000 }).catch(() => {});
    await s17.waitForTimeout(500);
    fokusDanach = await s17.evaluate(() => {
      const e = document.activeElement;
      return e ? `${e.nodeName.toLowerCase()} „${(e.textContent || "").trim().slice(0, 30)}“` : "nichts";
    });
  }
  sagt(/^h1 /.test(fokusDanach),
    `nach „Vorige Seite“ steht der Fokus auf der Ueberschrift des neuen Kapitels (${fokusDanach})`);
  await s17.close();

  // 19: doppelte Grundgroesse. Nachgestellt ueber die Wurzel (eine Browsereinstellung laesst sich
  // in Playwright nicht setzen); was in rem steht, waechst mit, was in px steht, nicht.
  const s19 = await browser.newPage({ viewport: { width: BREITE, height: HOEHE } });
  await s19.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
  await s19.waitForFunction(
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100
      && !!document.querySelector(".terminal"),
    { timeout: 30000 },
  ).catch(() => {});
  await s19.waitForTimeout(1500);
  if (GEGENPROBE === "festepx") {
    await s19.addStyleTag({ content: ".markdown-body{font-size:16px !important}" });
  }
  const groesse = () => s19.evaluate(() => {
    const px = (sel) => {
      const e = document.querySelector(sel);
      return e ? parseFloat(getComputedStyle(e).fontSize) : 0;
    };
    // Im Terminal das Element, das die Groesse SETZT (Inline-Stil aus `shell/defs/styles`), nicht
    // irgendeines darin: ein Element, das nur erbt, waechst ueber `body` immer mit und haette
    // eine feste Angabe darunter nie verraten.
    return { text: px("#step-text-0 p"), terminal: px('.terminal [style*="font-size"]') };
  });
  const vorher19 = await groesse();
  await s19.evaluate(() => { document.documentElement.style.fontSize = "32px"; });
  await s19.waitForTimeout(300);
  const nachher19 = await groesse();
  const verhaeltnis19 = (k) => (vorher19[k] ? nachher19[k] / vorher19[k] : 0);
  sagt(Math.abs(verhaeltnis19("text") - 2) < 0.05 && Math.abs(verhaeltnis19("terminal") - 2) < 0.05,
    `bei doppelter Grundgroesse wachsen Aufgabentext (${vorher19.text} → ${nachher19.text} px) und`
    + ` Terminal (${vorher19.terminal} → ${nachher19.terminal} px) mit`);
  await s19.close();

  // ---------- 20 bis 22: Fenster, Menue, schmales Layout ----------
  // Seit dem 22.11.2026: `<dialog>` statt `reactjs-popup`, das Menue als Aufklappliste, und eine
  // Spalte unter 48em (Prüfung gegen Modern Web Guidance, AGENTS.md).
  const neueSeite = async (breite, hoehe) => {
    const s = await browser.newPage({ viewport: { width: breite, height: hoehe } });
    if (GEGENPROBE === "keindialog") {
      // Der Stand vor dem 22.11.2026, im Kern: ein Fenster, das offen ist, aber nicht modal.
      await s.addInitScript(() => {
        HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
      });
    }
    await s.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`, { waitUntil: "load" });
    await s.waitForFunction(
      () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
      { timeout: 30000 },
    ).catch(() => {});
    await s.waitForTimeout(1500);
    return s;
  };
  const aktiv = (s) => s.evaluate(() => {
    const e = document.activeElement;
    return e ? (e.getAttribute("aria-label") || (e.textContent || "").trim()).slice(0, 30) || e.nodeName : "";
  });

  // 20: Menue und Einstellungen mit der Tastatur
  const s20 = await neueSeite(BREITE, HOEHE);
  if (GEGENPROBE === "menuefalle") {
    // Wie mit `reactjs-popup`: Esc schliesst, gibt den Fokus aber nicht zurueck.
    await s20.evaluate(() => document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") setTimeout(() => document.activeElement?.blur(), 50);
    }, true));
  }
  const menueKnopf = s20.locator('button[aria-label="Menü"]');
  await menueKnopf.focus();
  await s20.keyboard.press("Enter");
  await s20.waitForTimeout(200);
  const menueOffen = await s20.evaluate(() => ({
    expanded: document.querySelector('button[aria-label="Menü"]')?.getAttribute("aria-expanded"),
    sichtbar: !document.querySelector("#eidl-menue-liste")?.hidden,
  }));
  await s20.keyboard.press("Escape");
  await s20.waitForTimeout(200);
  const nachEsc = { zu: await s20.evaluate(() => !!document.querySelector("#eidl-menue-liste")?.hidden), fokus: await aktiv(s20) };
  await menueKnopf.click();
  await s20.locator('#eidl-menue-liste button:has-text("Einstellungen")').click();
  await s20.waitForTimeout(300);
  const fenster20 = await s20.evaluate(() => {
    const d = document.querySelector("dialog.settings-modal");
    const id = d?.getAttribute("aria-labelledby");
    return {
      modal: !!d && d.matches(":modal"),
      name: id ? (document.getElementById(id)?.textContent || "").trim() : (d?.getAttribute("aria-label") || ""),
      fokusDrin: !!d && d.contains(document.activeElement),
      schliessKnopf: !!d && [...d.querySelectorAll("button")].some((b) => /Schließen/.test(b.textContent)),
    };
  });
  await s20.keyboard.press("Escape");
  await s20.waitForTimeout(300);
  const nachFensterEsc = { zu: await s20.evaluate(() => !document.querySelector("dialog.settings-modal[open]")), fokus: await aktiv(s20) };
  sagt(menueOffen.expanded === "true" && menueOffen.sichtbar && nachEsc.zu && nachEsc.fokus === "Menü"
       && fenster20.modal && fenster20.name === "Einstellungen" && fenster20.fokusDrin && fenster20.schliessKnopf
       && nachFensterEsc.zu && /Einstellungen/.test(nachFensterEsc.fokus),
    `Menue und Einstellungen: Menue aufgeklappt (aria-expanded=${menueOffen.expanded}), Esc schliesst und`
    + ` der Fokus geht zurueck („${nachEsc.fokus}“); die Einstellungen sind ein modales Fenster`
    + ` (modal=${fenster20.modal}, Name „${fenster20.name}“, Fokus darin=${fenster20.fokusDrin},`
    + ` Knopf „Schließen“=${fenster20.schliessKnopf}), Esc schliesst und der Fokus steht auf „${nachFensterEsc.fokus}“`);
  await s20.close();

  // 21: die Kopier-Warnung -- modal, mit Namen, Fokus darin, und ein Klick auf den Hintergrund schliesst
  const s21 = await neueSeite(BREITE, HOEHE);
  await s21.evaluate(() => {
    const code = document.querySelector(".book-text code:not(.copyable)");
    if (!code) return;
    // Den Text IM Code auswaehlen, wie es eine Maus tut: `checkCopy` fragt, ob Anfang oder Ende der
    // Auswahl in einem `<code>` liegen. Weder `selectNodeContents` noch `selectNode` am Element
    // loesten den Check aus (die Auswahl begann dann am Element bzw. davor).
    const r = document.createRange();
    const t = code.firstChild;
    r.setStart(t, 0);
    r.setEnd(t, t.textContent.length);
    getSelection().removeAllRanges();
    getSelection().addRange(r);
    code.dispatchEvent(new ClipboardEvent("copy", { bubbles: true }));
  });
  await s21.waitForTimeout(400);
  const warnung = await s21.evaluate(() => {
    const d = document.querySelector("dialog.special-message-modal");
    return {
      da: !!d, modal: !!d && d.matches(":modal"),
      name: d?.getAttribute("aria-label") || "",
      fokusDrin: !!d && d.contains(document.activeElement),
    };
  });
  await s21.mouse.click(5, HOEHE - 5);
  await s21.waitForTimeout(300);
  const warnungZu = await s21.evaluate(() => !document.querySelector("dialog.special-message-modal[open]"));
  sagt(warnung.da && warnung.modal && warnung.name.length > 3 && warnung.fokusDrin && warnungZu,
    `die Kopier-Warnung ist ein modales Fenster (modal=${warnung.modal}, Name „${warnung.name}“,`
    + ` Fokus darin=${warnung.fokusDrin}), ein Klick auf den Hintergrund schliesst es (${warnungZu})`);
  await s21.close();

  // 22: eine Spalte auf dem Telefon (375 px) und am Desktop bei 200 % Zoom (640 CSS-Pixel)
  const spalte = [];
  for (const [breite, hoehe, wie] of [[375, 812, "Telefon 375 px"], [640, 800, "200 % Zoom bei 1280 px"]]) {
    const s = await neueSeite(breite, hoehe);
    if (GEGENPROBE === "zweispaltig") {
      await s.addStyleTag({ content: ".book-container{display:block!important;width:46vw!important}"
        + ".book-container>.ide{position:fixed!important}.book-container .navbar{width:46vw!important;right:auto!important}" });
    }
    await s.waitForFunction(() => !!document.querySelector("#editor") && !!document.querySelector(".terminal"),
      { timeout: 60000 }).catch(() => {});
    await s.waitForTimeout(800);
    // Bei Scrollposition 0 messen: die App scrollt beim Laden zum Schritt, und dann liegt die feste
    // Leiste zu Recht ueber dem Text.
    await s.evaluate(() => window.scrollTo(0, 0));
    await s.waitForTimeout(200);
    const m22 = await s.evaluate(() => {
      const r = (sel) => document.querySelector(sel)?.getBoundingClientRect();
      const text = r("main.book-text"), nav = r(".book-container .navbar"), h1 = r(".book-text h1");
      const toc = r('.navbar a[href="#toc"]'), editor = r("#editor"), term = document.querySelector(".terminal > div");
      const ueberlappt = (a, b) => a && b && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
      return {
        seitlich: document.documentElement.scrollWidth - innerWidth,
        textAnteil: text ? text.width / innerWidth : 0,
        navHoehe: nav ? Math.round(nav.height) : 0,
        tocUeberH1: ueberlappt(toc, h1),
        editorAnteil: editor ? editor.width / innerWidth : 0,
        terminalUeber: term ? term.scrollWidth - term.clientWidth : -1,
      };
    });
    spalte.push({ wie, ...m22 });
    await s.close();
  }
  const spalteGut = spalte.every((x) => x.seitlich <= 0 && x.textAnteil >= 0.85 && x.navHoehe <= 60
    && !x.tocUeberH1 && x.editorAnteil >= 0.85 && x.terminalUeber <= 2);
  sagt(spalteGut,
    `schmal in einer Spalte: ` + spalte.map((x) => `${x.wie}: Text ${Math.round(x.textAnteil * 100)} %,`
      + ` Editor ${Math.round(x.editorAnteil * 100)} %, seitlich ${x.seitlich} px, Leiste ${x.navHoehe} px,`
      + ` Inhaltsverzeichnis ueber der Ueberschrift: ${x.tocUeberH1}, Terminal zu breit um ${x.terminalUeber} px`).join("; "));

  await browser.close();
  if (GEGENPROBE) {
    // Die Gegenprobe besteht, wenn die Probe fehlschlaegt -- und schlaegt fehl, wenn sie besteht.
    console.log("\n" + (ok
      ? `GEGENPROBE "${GEGENPROBE}" ist GRUEN und damit wertlos: der eingesetzte Fehler wurde nicht gefunden.`
      : `GEGENPROBE "${GEGENPROBE}" ist wie verlangt rot.`));
    process.exit(ok ? 1 : 0);
  }
  console.log("\n" + (ok ? "Bestanden." : "NICHT bestanden."));
  process.exit(ok ? 0 : 1);
})();
