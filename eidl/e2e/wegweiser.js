// Von jeder Seite kommt man ueberall hin, und kein Weg fuehrt ins Leere.
//   node eidl/e2e/wegweiser.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Warum es diese Probe gibt (18.11.2026). Gemessen an der ausgelieferten Seite fuehrte:
//   * die Startseite zu Impressum, Datenschutz, Lizenzen und den Uebungen,
//   * das Impressum zu Datenschutz und zu den Uebungen,
//   * der Datenschutz zum Impressum und zu den Uebungen,
//   * die **Kursseite** ausschliesslich zum Inhaltsverzeichnis,
//   * und das Inhaltsverzeichnis als einzige Seite zu Impressum **und** Datenschutz zusammen.
// Keine Seite ausser der Startseite fuehrte zur Startseite zurueck, keiner der beiden
// Rechtstexte zum Inhaltsverzeichnis, und Impressum und Datenschutz waren von der Kursseite aus
// nur ueber einen Umweg erreichbar. Vier Seiten, vier handgepflegte Fusszeilen -- und jede neue
// Seite haette eine fuenfte bekommen.
//
// Seitdem gibt es eine Liste (`frontend/src/navigation.json`), die `deploy/site_texte.py` und
// `frontend/src/Fusszeile.js` beide lesen. Diese Probe prueft **nicht**, ob die Liste richtig
// ist -- sie liest ja dieselbe Datei und koennte es gar nicht. Sie prueft drei andere Dinge,
// und das sind die, die auseinanderlaufen koennen:
//
//   1. Traegt **jede** ausgelieferte Seite diese Zeile, mit genau diesen Eintraegen? Die beiden
//      Erzeuger sind verschiedene Programme in verschiedenen Sprachen; dass sie dasselbe
//      ausgeben, ist eine Behauptung und keine Tatsache.
//   2. Fuehrt **jeder** Eintrag irgendwohin? Ein Link in einer gemeinsamen Liste ist auf allen
//      Seiten gleichzeitig tot.
//   3. Ist der Eintrag der eigenen Seite nicht verlinkt, sondern als `aria-current="page"`
//      ausgezeichnet? Ein Link auf die Seite, auf der man steht, kostet eine Vorlesestimme
//      einen Tabulatorsprung und bringt niemandem etwas.
//
// Dazu, weil es am selben Tag dazugehoert: leiten die **alten** Adressen unter `/course/`
// dauerhaft auf `/eidl/` um, mit Query und allem? Das steht in Caddy und nicht im Baum, also
// kann nur eine Messung gegen den laufenden Server es beantworten.
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=totlink    ein erfundener Eintrag in der Erwartung  -> Punkt 2 wird rot
//   EIDL_GEGENPROBE=andersgesetzt eine Seite ohne Unterstreichung       -> Punkt 1 wird rot
//   EIDL_GEGENPROBE=fehltfuss  eine Seite ohne Fusszeile               -> Punkt 1 wird rot
//   EIDL_GEGENPROBE=selbstlink die eigene Seite doch verlinkt          -> Punkt 3 wird rot
//   EIDL_GEGENPROBE=altbleibt  /course/ darf 200 geben                 -> Punkt 4 wird rot
//   EIDL_GEGENPROBE=rueckfall  ein Unsinnspfad darf 200 geben          -> Punkt 5 wird rot
//
// Punkte 5 bis 7 seit dem 23.11.2026 (erstes SEO-Audit, Befunde 3 und 10), ebenfalls Caddy und
// nicht Baum: ein Pfad, den es nicht gibt, ist ein 404 mit einer Seite und nicht die Huelle mit
// 200; ein Kapitel ohne Schraegstrich leitet mit 308 um; das Python-Tar kommt vorkomprimiert.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

const NAV = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "..", "frontend", "src", "navigation.json"), "utf-8"));
const ERWARTET = NAV.seiten.filter((s) => s.fuss).map((s) => s.fuss)
  .concat(NAV.skript ? ["Skript"] : []);

// Jede Seite, die eine Fusszeile tragen muss, und der Pfad, unter dem sie sich selbst kennt.
const SEITEN = [
  ["Startseite", "/", "/", null],
  ["Ueber", "/ueber/", "/ueber/", null],
  ["Impressum", "/impressum/", "/impressum/", null],
  ["Datenschutz", "/datenschutz/", "/datenschutz/", null],
  ["Kursseite", "/eidl/?page=EiDL_0_Vektoren", "/eidl/",
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100],
  ["Inhaltsverzeichnis", "/eidl/#toc", "/eidl/#toc",
    () => (document.querySelector(".toc-ol")?.textContent || "").length > 20],
];

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

  const fehlend = [];      // Seiten ohne Fusszeile oder mit anderer Auswahl
  const falschAktuell = []; // Seiten, die sich selbst verlinken
  const alleZiele = new Set();
  const gestalten = new Set();  // Unterstreichung und Schriftgrad der Links, je Seite
  const trenner = new Set();    // der Mittelpunkt zwischen den Eintraegen

  for (const [name, pfad, selbst, bereit] of SEITEN) {
    await page.goto(`${BASE}${pfad}`, { waitUntil: "load" });
    if (bereit) await page.waitForFunction(bereit, { timeout: 40000 });
    await page.waitForTimeout(bereit ? 3500 : 800);

    const gefunden = await page.evaluate((gp) => {
      if (gp === "fehltfuss") document.querySelectorAll(".fuss, .eidl-fuss").forEach((n) => n.remove());
      if (gp === "andersgesetzt" && location.pathname === "/ueber/") {
        document.querySelectorAll(".fuss a").forEach((a) => { a.style.textDecoration = "none"; });
      }
      if (gp === "selbstlink") {
        for (const s of document.querySelectorAll(".fuss [aria-current], .eidl-fuss [aria-current]")) {
          const a = document.createElement("a");
          a.href = location.pathname; a.textContent = s.textContent;
          s.replaceWith(a);
        }
      }
      const f = document.querySelector("nav.fuss, nav.eidl-fuss");
      if (!f) return null;
      const st = (e) => {
        const c = getComputedStyle(e);
        return `${c.textDecorationLine}|${c.fontSize}`;
      };
      return {
        // Wie die Zeile **aussieht**, nicht nur was darin steht: am 18.11.2026 waren die Links
        // auf den statischen Seiten unterstrichen und auf der Kursseite nicht, weil die eine
        // Browservorgabe nimmt und die andere `text-decoration: none` setzt. Gleiche Liste,
        // gleiche Farbe, gleiche Schrift -- und trotzdem zwei Fusszeilen. Nur am Bildschirm
        // gesehen, von keiner Probe.
        gestalt: [...new Set([...f.querySelectorAll("a")].map(st))],
        trenner: [...f.querySelectorAll("li")].map((li) =>
          getComputedStyle(li, "::after").content).filter((c) => c && c !== "none"),
        namen: [...f.querySelectorAll("a, [aria-current]")].map((e) => e.textContent.trim()),
        ziele: [...f.querySelectorAll("a")].map((a) => a.getAttribute("href")),
        aktuell: [...f.querySelectorAll("[aria-current]")].map((e) => e.textContent.trim()),
        selbstverlinkt: [...f.querySelectorAll("a")]
          .map((a) => a.getAttribute("href"))
          .filter((h) => h === location.pathname || h === location.pathname + location.hash),
      };
    }, GEGENPROBE);

    if (!gefunden) { fehlend.push(`${name}: gar keine Fusszeile`); continue; }
    const fehlt = ERWARTET.filter((e) => !gefunden.namen.includes(e));
    const zuviel = gefunden.namen.filter((e) => !ERWARTET.includes(e));
    if (fehlt.length || zuviel.length) {
      fehlend.push(`${name}: fehlt ${JSON.stringify(fehlt)}, zuviel ${JSON.stringify(zuviel)}`);
    }
    if (gefunden.gestalt.length !== 1) {
      fehlend.push(`${name}: ${gefunden.gestalt.length} verschiedene Linkgestalten `
        + `${JSON.stringify(gefunden.gestalt)} statt einer`);
    }
    gestalten.add(gefunden.gestalt[0]);
    for (const c of gefunden.trenner) trenner.add(c);
    // Wie viele Eintraege duerfen `aria-current` tragen? Genau einer -- **wenn** diese Seite
    // ueberhaupt in der Fusszeile steht. Die Uebungsseite steht nicht darin (von dort kommt man,
    // der Weg dorthin ist das Verzeichnis), also sind dort null richtig und einer falsch. Das
    // ist am 18.11.2026 nachgezogen worden, nachdem die Probe die Kursseite angemeckert hatte
    // und bei genauerem Hinsehen die Probe unrecht hatte und nicht die Seite.
    const stehtDrin = NAV.seiten.some((s) => s.fuss && s.pfad === selbst);
    const sollAktuell = stehtDrin ? 1 : 0;
    if (gefunden.selbstverlinkt.length) {
      falschAktuell.push(`${name}: verlinkt sich selbst (${gefunden.selbstverlinkt.join(", ")})`);
    } else if (gefunden.aktuell.length !== sollAktuell) {
      falschAktuell.push(`${name}: ${gefunden.aktuell.length} Eintraege mit aria-current `
        + `statt ${sollAktuell} (${stehtDrin ? "steht in der Fusszeile" : "steht nicht darin"})`);
    }
    for (const z of gefunden.ziele) alleZiele.add(z);
  }

  // ---------- 1: jede Seite traegt dieselbe Zeile ----------
  // Der Trenner wird mitgemessen, weil er einmal kaputt war und keine Probe es merkte: in
  // `site_texte.py` stand `content: "\00b7"` in einer gewoehnlichen Python-Zeichenkette, und
  // `\00` ist dort ein Oktal-Escape -- auf jeder statischen Seite stand ein NUL-Byte und "b7".
  const trennerFalsch = [...trenner].filter((c) => !/·/.test(c));
  sagt(fehlend.length === 0 && gestalten.size === 1 && trennerFalsch.length === 0,
    `alle ${SEITEN.length} Seiten tragen dieselbe Fusszeile mit ${ERWARTET.length} Eintraegen `
    + `(${ERWARTET.join(" · ")}), gleich gesetzt (${[...gestalten][0]}) und mit demselben Trenner `
    + `-- erzeugt von zwei Programmen, Python und React`
    + (fehlend.length ? ` -- ABWEICHUNG: ${JSON.stringify(fehlend)}` : "")
    + (gestalten.size !== 1 ? ` -- ${gestalten.size} Gestalten: ${JSON.stringify([...gestalten])}` : "")
    + (trennerFalsch.length ? ` -- TRENNER: ${JSON.stringify(trennerFalsch)}` : ""));

  // ---------- 2: kein Eintrag fuehrt ins Leere ----------
  // Geprueft wird mit dem Browser und nicht mit curl, damit die Antwort dieselbe ist, die ein
  // Besucher bekommt -- samt Umleitungen. `#toc` wird dabei auf die Seite davor gekuerzt: ein
  // Fragment ist keine eigene Antwort des Servers.
  const ziele = [...alleZiele].concat(GEGENPROBE === "totlink" ? ["/gibtesnicht/"] : []);
  const tot = [];
  for (const z of ziele) {
    const url = new URL(z.split("#")[0] || "/", BASE).toString();
    const a = await page.request.get(url).catch((e) => ({ status: () => 0, _fehler: String(e) }));
    const s = a.status();
    // Seit dem 23.11.2026 hat der echte 404 eine Seite (Punkt 5); den SPA-Rueckfall, der jeden
    // Pfad mit 200 beantwortete, gibt es nicht mehr. Hier zaehlt nur: 2xx oder nicht.
    if (s < 200 || s >= 300) tot.push({ ziel: z, status: s });
  }
  sagt(tot.length === 0,
    `alle ${ziele.length} Ziele der Fusszeile antworten mit 2xx`
    + (tot.length ? ` -- TOT: ${JSON.stringify(tot)}` : ` (${ziele.join(", ")})`));

  // ---------- 3: die eigene Seite ist markiert, nicht verlinkt ----------
  sagt(falschAktuell.length === 0,
    `jede Seite, die in der Fusszeile steht, zeichnet dort genau ihren eigenen Eintrag mit `
    + `aria-current="page" aus; keine verlinkt die eigene Adresse`
    + (falschAktuell.length ? ` -- ABWEICHUNG: ${JSON.stringify(falschAktuell)}` : ""));

  // ---------- 4: die alte Adresse leitet dauerhaft um ----------
  // Seit dem 18.11.2026 liegt die App unter /eidl/ statt /course/. Die Umleitung steht in Caddy,
  // nicht im Baum -- also kann sie nur hier geprueft werden. Gemessen wird der Status (301, nicht
  // 302: die Adresse hat sich geaendert, und das ist eine dauerhafte Aussage) und das Ziel samt
  // Query, denn ein Praefixumzug, der die Query verliert, verliert die halbe App.
  const umzug = [
    ["/course", "/eidl/"],
    ["/course/", "/eidl/"],
    ["/course/?page=EiDL_0_Vektoren", "/eidl/?page=EiDL_0_Vektoren"],
    ["/course/static/js/irgendwas.js", "/eidl/static/js/irgendwas.js"],
  ];
  const falsch = [];
  for (const [alt, neu] of umzug) {
    const a = await page.request.fetch(new URL(alt, BASE).toString(),
      { maxRedirects: 0, failOnStatusCode: false }).catch(() => null);
    const status = a ? a.status() : 0;
    const ziel = a ? (a.headers()["location"] || "") : "";
    const erwarteterStatus = GEGENPROBE === "altbleibt" ? 200 : 301;
    if (status !== erwarteterStatus || !ziel.endsWith(neu)) {
      falsch.push({ alt, status, ziel, erwartet: `${erwarteterStatus} -> …${neu}` });
    }
  }
  sagt(falsch.length === 0,
    `die ${umzug.length} alten Adressen unter /course/ antworten mit 301 auf /eidl/, Query erhalten`
    + (falsch.length ? ` -- ABWEICHUNG: ${JSON.stringify(falsch)}` : ""));

  // ---------- 5: was es nicht gibt, ist ein 404 mit Seite ----------
  // Bis zum 23.11.2026 beantwortete Caddy unter /eidl/ jeden Pfad mit 200 und der Huelle, auch
  // /EIDL/ (Caddy vergleicht Pfade ohne Gross-/Kleinschreibung), und der echte 404 war leer.
  const unsinn = ["/eidl/gibtsnicht", "/eidl/kapitel/Quatsch/", "/EIDL/", "/gibtsnicht/", "/eidl/sw.js"];
  const kein404 = [];
  for (const pfad of unsinn) {
    const a = await page.request.get(new URL(pfad, BASE).toString(),
      { maxRedirects: 0, failOnStatusCode: false }).catch(() => null);
    const status = a ? a.status() : 0;
    const text = a ? await a.text().catch(() => "") : "";
    const erwartet = GEGENPROBE === "rueckfall" ? 200 : 404;
    if (status !== erwartet || !text.includes("Diese Seite gibt es nicht") || !/noindex/.test(text)) {
      kein404.push({ pfad, status, seite: text.includes("Diese Seite gibt es nicht") });
    }
  }
  sagt(kein404.length === 0,
    `${unsinn.length} Pfade, die es nicht gibt, antworten mit 404 und der Fehlerseite (noindex)`
    + (kein404.length ? ` -- ABWEICHUNG: ${JSON.stringify(kein404)}` : ""));

  // ---------- 6: ein Kapitel ohne Schraegstrich leitet um ----------
  // Vorher lieferte `try_files {path}/index.html` die Kapitelseite unter beiden Formen.
  {
    const ohne = "/eidl/kapitel/EiDL_1_Tensoren";
    const a = await page.request.fetch(new URL(ohne, BASE).toString(),
      { maxRedirects: 0, failOnStatusCode: false }).catch(() => null);
    const status = a ? a.status() : 0;
    const ziel = a ? (a.headers()["location"] || "") : "";
    sagt(status === 308 && ziel.endsWith(ohne + "/"),
      `${ohne} leitet mit 308 auf die Form mit Schraegstrich um (${status} -> ${ziel || "nirgends"})`);
  }

  // ---------- 7: das Python-Tar kommt vorkomprimiert ----------
  // Die Adresse steht mit Hash in der Precache-Liste des Service Workers.
  {
    const sw = await (await page.request.get(new URL("/eidl/service-worker.js", BASE).toString())).text();
    const tar = (sw.match(/static\/media\/python_core\.tar\.[^"'\s]+?\.load_by_url/) || [])[0];
    let kodierung = "";
    if (tar) {
      const a = await page.request.get(new URL("/eidl/" + tar, BASE).toString(),
        { headers: { "Accept-Encoding": "zstd, gzip" } }).catch(() => null);
      kodierung = a ? (a.headers()["content-encoding"] || "") : "";
    }
    sagt(Boolean(tar) && /zstd|gzip/.test(kodierung),
      `das Python-Tar kommt komprimiert (${tar || "Adresse nicht gefunden"}: ${kodierung || "ohne Content-Encoding"})`);
  }

  await browser.close();
  if (GEGENPROBE) {
    console.log("\n" + (ok
      ? `GEGENPROBE "${GEGENPROBE}" ist GRUEN und damit wertlos.`
      : `GEGENPROBE "${GEGENPROBE}" ist wie verlangt rot.`));
    process.exit(ok ? 1 : 0);
  }
  console.log("\n" + (ok ? "Bestanden." : "NICHT bestanden."));
  process.exit(ok ? 0 : 1);
})();
