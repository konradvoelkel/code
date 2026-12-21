// Der vorgerenderte Text: da ohne JavaScript, unsichtbar uebergeben mit JavaScript.
//   node eidl/e2e/vorgerendert.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT (Verschlankung Stufe 3, Punkt 4, 19.11.2026). Bis dahin sah, wer kein
// JavaScript ausfuehrt, von zwoelf Kapiteln die Huelle mit 937 Zeichen. Jetzt hat jedes Kapitel
// einen Pfad `/eidl/kapitel/<slug>/` mit einer statischen Seite, die den ganzen Text traegt
// (`frontend/vorrendern.mjs`). Das ist drei Behauptungen auf einmal, und jede kann still kippen:
//
//   A. OHNE JavaScript steht alles da: jeder Schritt, eigener Kopf, Wege zu den Nachbarn.
//      Gelesen wird der ROHE Text (`request.get`) und ein Browser mit abgeschaltetem JavaScript.
//   B. MIT JavaScript sieht man vom ersten Malen an nur, was die App auch zeigt -- auf einer
//      Kapitelseite Schritt 1, auf der Huelle nichts. Geprueft mit JavaScript AN und
//      abgewiesenem Buendel: das ist der Augenblick vor dem Start, festgehalten.
//   C. Die UEBERGABE an React ist unsichtbar: kein „Wird geladen ...", keine Ueberschrift, die
//      verschwindet, kein Sprung (CLS). Und die Adresse bleibt die des Kapitels -- auch gegen
//      ein gemerktes anderes, auch nach „zurueck", und die alten Formen `?page=` und `#slug`
//      werden auf den Pfad umgeschrieben, ohne `?mod=1` zu verlieren.
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=ohnetext     der Vorab-Bereich aus dem geholten Text geschnitten   -> Punkt 1 rot
//   EIDL_GEGENPROBE=aufblitzen   ein Stil, der die spaeteren Schritte zeigt             -> Punkt 4 rot
//   EIDL_GEGENPROBE=ladeluecke   der Vorab-Text vor dem Start der App entfernt          -> Punkt 6 rot
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";
const BUCH = path.join(__dirname, "..", "..", "frontend", "src", "book");
const INDEX = JSON.parse(fs.readFileSync(path.join(BUCH, "buch_index.json.load_by_url"), "utf-8"));
const SLUGS = INDEX.pageSlugsList;
const ERSTE = SLUGS[0];
const SEITE = (slug) => JSON.parse(fs.readFileSync(path.join(BUCH, "seiten", `${slug}.json.load_by_url`), "utf-8"));
// Dieselbe Form wie `frontend/src/kapiteladresse.js` und `deploy/site_texte.py`. Dass alle drei
// uebereinstimmen, zeigt Punkt 2: die Sitemap (Python) und die Seiten (Vite) muessen genau diese
// Pfade tragen, und die App (Browser) muss sie in Punkt 8 in die Adresszeile schreiben.
const PFAD = (slug) => (slug === ERSTE ? "/eidl/" : `/eidl/kapitel/${encodeURIComponent(slug)}/`);
const ohneMarkup = (html) => html.replace(/<[^>]+>/g, " ").replace(/&[a-z#0-9]+;/g, " ").replace(/\s+/g, " ").trim();

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();

  // ---------- A: ohne JavaScript ----------
  const roh = await browser.newContext();
  const holen = async (pfad) => {
    const a = await roh.request.get(`${BASE}${pfad}`, { failOnStatusCode: false });
    let text = a.status() === 200 ? await a.text() : "";
    if (GEGENPROBE === "ohnetext") text = text.replace(/<!--eidl-vorab-->[\s\S]*?<!--\/eidl-vorab-->/, "");
    return { status: a.status(), text };
  };

  // 1: jede Kapitelseite traegt ihren ganzen Text, ihren Kopf und Wege weiter.
  const maengel = [];
  let zeichen = 0;
  for (const [i, slug] of SLUGS.entries()) {
    if (slug === ERSTE) continue;
    const seite = SEITE(slug);
    const { status, text } = await holen(PFAD(slug));
    const titel = ohneMarkup(INDEX.pages[slug].kopftitel || seite.title);   // Kopftitel seit 23.11.2026
    if (status !== 200) { maengel.push(`${slug}: Status ${status}`); continue; }
    const bereich = (text.match(/<!--eidl-vorab-->([\s\S]*?)<!--\/eidl-vorab-->/) || [])[1] || "";
    const schritte = (bereich.match(/id="step-text-\d+"/g) || []).length;
    const spaeter = (bereich.match(/class="pt-3 eidl-vorab-spaeter"/g) || []).length;
    const soll = ohneMarkup(seite.steps.map((s) => s.text).join(" ")).length;
    const ist = ohneMarkup(bereich).length;
    zeichen += ist;
    if (schritte !== seite.steps.length) maengel.push(`${slug}: ${schritte} von ${seite.steps.length} Schritten`);
    if (spaeter !== seite.steps.length - 1) maengel.push(`${slug}: ${spaeter} spaetere Schritte markiert`);
    if (ist < 0.95 * soll) maengel.push(`${slug}: ${ist} Zeichen Text, im Kapitel stehen ${soll}`);
    if (!new RegExp(`<title>${titel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} – EiDL interaktiv</title>`).test(text)) {
      maengel.push(`${slug}: Titel`);
    }
    const kanon = (text.match(/<link rel="canonical" href="([^"]*)"/) || [])[1] || "";
    if (!kanon.endsWith(PFAD(slug))) maengel.push(`${slug}: Canonical ${kanon}`);
    const ldRoh = JSON.parse((text.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/) || [, "{}"])[1]);
    // Seit dem 23.11.2026 ein `@graph` mit dem Kapitel und dem Brotkrumenpfad (erstes SEO-Audit, Befund 14).
    const ld = (ldRoh["@graph"] || [ldRoh]).find((k) => k["@type"] === "LearningResource") || ldRoh;
    if (ld["@type"] !== "LearningResource" || !(ld.isPartOf?.["@id"] || "").endsWith("/eidl/#kurs")) {
      maengel.push(`${slug}: Schema ${ld["@type"]}`);
    }
    for (const nachbar of [SLUGS[i - 1], SLUGS[i + 1]].filter(Boolean)) {
      if (!bereich.includes(`href="${PFAD(nachbar)}"`)) maengel.push(`${slug}: kein Link auf ${nachbar}`);
    }
  }
  sagt(maengel.length === 0,
    `jede der ${SLUGS.length - 1} Kapitelseiten traegt ohne JavaScript ihren ganzen Text, Kopf,`
    + ` Schema und Nachbarn (${zeichen} Zeichen zusammen)`
    + (maengel.length ? ` -- MAENGEL: ${maengel.slice(0, 6).join("; ")}` : ""));

  // 2: die Huelle verlinkt alle Kapitel; die Sitemap nennt genau diese Pfade.
  const huelle = await holen("/eidl/");
  const sitemap = (await holen("/sitemap.xml")).text;
  const ohneLink = SLUGS.slice(1).filter((s) => !huelle.text.includes(`href="${PFAD(s)}"`));
  const ohneSitemap = SLUGS.slice(1).filter((s) => !sitemap.includes(`${PFAD(s)}</loc>`));
  const altInSitemap = /\?page=/.test(sitemap);
  sagt(huelle.text.includes("eidl-vorab-nur-ohne-js") && !ohneLink.length && !ohneSitemap.length && !altInSitemap,
    `die Huelle verlinkt ohne JavaScript alle Kapitel, die Sitemap nennt dieselben Pfade`
    + (ohneLink.length ? ` -- OHNE LINK: ${ohneLink.join(", ")}` : "")
    + (ohneSitemap.length ? ` -- NICHT IN DER SITEMAP: ${ohneSitemap.join(", ")}` : "")
    + (altInSitemap ? " -- die Sitemap nennt noch ?page=" : ""));

  // 3: ein Browser ohne JavaScript zeigt jeden Schritt, und keine toten Kopierknoepfe.
  const ohneJs = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 1280, height: 900 } });
  const p3 = await ohneJs.newPage();
  const probe = SLUGS[2];
  await p3.goto(`${BASE}${PFAD(probe)}`);
  const sicht = await p3.evaluate(() => ({
    schritte: [...document.querySelectorAll('[id^="step-text-"]')].map((e) => getComputedStyle(e).display !== "none"),
    knoepfe: [...document.querySelectorAll(".eidl-vorab .copy-button")].filter((e) => getComputedStyle(e).display !== "none").length,
    weiter: getComputedStyle(document.querySelector(".eidl-vorab-weiter") || document.body).display !== "none",
  }));
  await p3.goto(`${BASE}/eidl/`);
  const huelleOhneJs = await p3.evaluate(() =>
    getComputedStyle(document.querySelector(".eidl-vorab-nur-ohne-js") || document.body).display !== "none"
    && document.querySelectorAll(".eidl-vorab ol a").length);
  sagt(sicht.schritte.length > 1 && sicht.schritte.every(Boolean) && sicht.knoepfe === 0 && sicht.weiter && huelleOhneJs >= SLUGS.length - 1,
    `ohne JavaScript: alle ${sicht.schritte.length} Schritte von ${probe} sichtbar, keine Kopierknoepfe,`
    + ` Wege weiter da; die Huelle zeigt ${huelleOhneJs} Kapitel-Links`);
  await ohneJs.close();

  // ---------- B: mit JavaScript, vor dem Start ----------
  // Das Buendel wird abgewiesen, das Stylesheet nicht: so bleibt der Augenblick vor dem Start
  // stehen, und man kann nachsehen, was er zeigt.
  const vorStart = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await vorStart.route(/\/static\/js\//, (r) => r.abort());
  if (GEGENPROBE === "aufblitzen") {
    await vorStart.addInitScript(() => {
      document.addEventListener("DOMContentLoaded", () => {
        const s = document.createElement("style");
        s.textContent = ".eidl-vorab-spaeter{display:block!important}";
        document.head.append(s);
      });
    });
  }
  const p4 = await vorStart.newPage();
  await p4.goto(`${BASE}${PFAD(probe)}`);
  const vor = await p4.evaluate(() => ({
    sichtbar: [...document.querySelectorAll('[id^="step-text-"]')].map((e) => getComputedStyle(e).display !== "none"),
    h1: document.querySelector(".book-text h1")?.textContent || "",
  }));
  await p4.goto(`${BASE}/eidl/`);
  const huelleVor = await p4.evaluate(() => {
    const v = document.querySelector(".eidl-vorab");
    return v ? getComputedStyle(v).display : "fehlt";
  });
  sagt(vor.sichtbar[0] === true && vor.sichtbar.slice(1).every((s) => !s) && vor.h1.length > 0 && huelleVor === "none",
    `mit JavaScript, vor dem Start: Ueberschrift und Schritt 1 sichtbar, die ${vor.sichtbar.length - 1}`
    + ` spaeteren nicht; der Text der Huelle verborgen (${huelleVor})`
    + (vor.sichtbar.slice(1).some(Boolean) ? ` -- SPAETERE SICHTBAR: ${vor.sichtbar.filter(Boolean).length}` : ""));
  await vorStart.close();

  // ---------- C: die Uebergabe ----------
  // 5 und 6: kein Sprung, und keine Luecke. Beobachtet vom ersten Byte an: Layout-Verschiebungen,
  // und jeder Moment, in dem keine Kapitelueberschrift im Dokument steht oder „Wird geladen ..."
  // erscheint.
  const beobachte = async (kontext) => {
    await kontext.addInitScript((gegen) => {
      window.__sprung = 0;
      window.__luecke = [];
      new PerformanceObserver((l) => {
        for (const e of l.getEntries()) if (!e.hadRecentInput) window.__sprung += e.value;
      }).observe({ type: "layout-shift", buffered: true });
      const pruefe = (wann) => {
        if (document.readyState === "loading") return;
        if (!document.querySelector(".book-text h1")) window.__luecke.push(`${wann}: keine Ueberschrift`);
        if (document.querySelector(".eidl-laden")) window.__luecke.push(`${wann}: Wird geladen`);
      };
      new MutationObserver(() => pruefe("Aenderung")).observe(document, { subtree: true, childList: true });
      document.addEventListener("readystatechange", () => {
        if (gegen === "ladeluecke" && document.readyState === "interactive") {
          document.querySelector("#root > .eidl-vorab")?.remove();
        }
        pruefe(document.readyState);
      });
    }, GEGENPROBE);
  };
  // Zwei Breiten: der Sprung vom 18.11.2026 (CLS 0,3876) sass bei 412 px, wo der Titel
  // zweizeilig umbricht und die Spalten anders stehen -- eine Messung nur am Schreibtisch saehe
  // ihn nicht.
  const fluesse = [];
  for (const [name, opt] of [["1280 px", { viewport: { width: 1280, height: 900 } }],
                             ["412 px", { viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true }]]) {
    const k = await browser.newContext(opt);
    await k.route(/pyodide|python_core\.tar|\.whl$/, (r) => r.abort());
    await beobachte(k);
    const s = await k.newPage();
    await s.goto(`${BASE}${PFAD(probe)}`, { waitUntil: "load" });
    await s.waitForSelector("#editor", { timeout: 60000 }).catch(() => {});
    await s.waitForTimeout(1500);
    fluesse.push({ name, ...(await s.evaluate(() => ({ sprung: window.__sprung, luecke: window.__luecke.slice(0, 3),
      app: !!document.querySelector("#editor") }))) });
    await k.close();
  }
  sagt(fluesse.every((f) => f.app && f.sprung <= 0.01),
    `die App uebernimmt ${probe} ohne Sprung (CLS ${fluesse.map((f) => `${f.sprung.toFixed(4)} bei ${f.name}`).join(", ")})`
    + (fluesse.some((f) => !f.app) ? " -- die App ist nicht gestartet" : ""));
  sagt(fluesse.every((f) => f.app && f.luecke.length === 0),
    `zwischen erstem Byte und fertiger App steht durchgehend die Kapitelueberschrift, nie „Wird geladen", in beiden Breiten`
    + fluesse.filter((f) => f.luecke.length).map((f) => ` -- LUECKE bei ${f.name}: ${f.luecke.join("; ")}`).join(""));

  // Fuer die Punkte 7 bis 9: ein Kontext, der schon ein Kapitel gesehen hat.
  const frisch = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await frisch.route(/pyodide|python_core\.tar|\.whl$/, (r) => r.abort());
  const p5 = await frisch.newPage();
  await p5.goto(`${BASE}${PFAD(probe)}`, { waitUntil: "load" });
  await p5.waitForSelector("#editor", { timeout: 60000 }).catch(() => {});
  await p5.waitForTimeout(800);

  // 7: die Adresse gewinnt gegen das Gemerkte. Derselbe Kontext hat gerade `probe` gesehen.
  const p7 = await frisch.newPage();
  const anderes = SLUGS[5];
  await p7.goto(`${BASE}${PFAD(anderes)}`, { waitUntil: "load" });
  await p7.waitForFunction((t) => (document.querySelector(".book-text h1")?.textContent || "").includes(t),
    ohneMarkup(SEITE(anderes).title), { timeout: 60000 }).catch(() => {});
  await p7.waitForSelector("#editor", { timeout: 60000 }).catch(() => {});
  await p7.waitForTimeout(800);
  const gewinnt = await p7.evaluate(() => ({ h1: document.querySelector(".book-text h1")?.textContent || "", pfad: location.pathname }));
  sagt(gewinnt.h1.includes(ohneMarkup(SEITE(anderes).title)) && gewinnt.pfad === PFAD(anderes),
    `die Adresse gewinnt gegen das Gemerkte: ${anderes} bleibt ${anderes} (${gewinnt.pfad})`);

  // 8: alte Formen werden zum Pfad, ohne `?mod=1` zu verlieren; die Huelle wird zum gemerkten Kapitel.
  const alt = SLUGS[3];
  const p8 = await frisch.newPage();
  await p8.goto(`${BASE}/eidl/?page=${alt}`, { waitUntil: "load" });
  await p8.waitForFunction((z) => location.pathname === z, PFAD(alt), { timeout: 60000 }).catch(() => {});
  const ausAbfrage = await p8.evaluate(() => location.pathname + location.search + location.hash);
  await p8.goto(`${BASE}/eidl/?page=${alt}&mod=1`, { waitUntil: "load" });
  await p8.waitForFunction((z) => location.pathname === z, PFAD(alt), { timeout: 60000 }).catch(() => {});
  const mitMod = await p8.evaluate(() => location.pathname + location.search);
  await p8.goto(`${BASE}/eidl/#${SLUGS[4]}`, { waitUntil: "load" });
  await p8.waitForFunction((z) => location.pathname === z, PFAD(SLUGS[4]), { timeout: 60000 }).catch(() => {});
  const ausAnker = await p8.evaluate(() => location.pathname + location.hash);
  await p8.goto(`${BASE}/eidl/`, { waitUntil: "load" });
  await p8.waitForFunction(() => location.pathname !== "/eidl/", null, { timeout: 60000 }).catch(() => {});
  const ausHuelle = await p8.evaluate(() => location.pathname);
  sagt(ausAbfrage === PFAD(alt) && mitMod === `${PFAD(alt)}?mod=1` && ausAnker === PFAD(SLUGS[4]) && ausHuelle === PFAD(SLUGS[4]),
    `?page= wird zum Pfad (${ausAbfrage}), ?mod=1 bleibt (${mitMod}), #slug wird zum Pfad (${ausAnker}),`
    + ` die Huelle fuehrt zum gemerkten Kapitel (${ausHuelle})`);

  // 9: das Inhaltsverzeichnis und „zurueck".
  const von = SLUGS[6], nach = SLUGS[8];
  const p9 = await frisch.newPage();
  await p9.goto(`${BASE}${PFAD(von)}`, { waitUntil: "load" });
  await p9.waitForSelector("#editor", { timeout: 60000 }).catch(() => {});
  await p9.evaluate(() => { location.hash = "toc"; });
  await p9.waitForSelector(`a[href="#${nach}"]`, { timeout: 30000 }).catch(() => {});
  await p9.click(`a[href="#${nach}"]`).catch(() => {});
  await p9.waitForFunction((z) => location.pathname === z, PFAD(nach), { timeout: 60000 }).catch(() => {});
  const nachKlick = await p9.evaluate(() => location.pathname + location.hash);
  await p9.goBack(); await p9.waitForTimeout(500);
  await p9.goBack();
  await p9.waitForFunction((t) => (document.querySelector(".book-text h1")?.textContent || "").includes(t),
    ohneMarkup(SEITE(von).title), { timeout: 30000 }).catch(() => {});
  const zurueck = await p9.evaluate(() => ({ pfad: location.pathname + location.hash, h1: document.querySelector(".book-text h1")?.textContent || "" }));
  sagt(nachKlick === PFAD(nach) && zurueck.pfad === PFAD(von) && zurueck.h1.includes(ohneMarkup(SEITE(von).title)),
    `Inhaltsverzeichnis -> ${nach} schreibt ${nachKlick}; zweimal zurueck steht wieder ${von} da (${zurueck.pfad})`);

  // 10: ohne Netz kommt eine schon besuchte Kapitelseite aus dem Cache des Dienstarbeiters.
  const offline = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const p10 = await offline.newPage();
  await p10.goto(`${BASE}${PFAD(probe)}`, { waitUntil: "load" });
  await p10.waitForFunction(() => navigator.serviceWorker?.controller, null, { timeout: 30000 }).catch(() => {});
  await p10.reload({ waitUntil: "load" });
  await p10.waitForTimeout(1500);
  const imCache = await p10.evaluate(async () => {
    const c = await caches.open("kapitel");
    return (await c.keys()).map((r) => new URL(r.url).pathname);
  });
  await offline.setOffline(true);
  const ohneNetz = await p10.reload({ waitUntil: "load" }).then(() => true).catch(() => false);
  const ohneNetzText = ohneNetz ? await p10.evaluate(() => document.querySelector(".book-text h1")?.textContent || "") : "";
  sagt(imCache.includes(PFAD(probe)) && ohneNetzText.includes(ohneMarkup(SEITE(probe).title)),
    `der Dienstarbeiter legt Kapitelseiten in seinen Cache "kapitel" (${imCache.length}) und zeigt sie ohne Netz`);
  await offline.close();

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
