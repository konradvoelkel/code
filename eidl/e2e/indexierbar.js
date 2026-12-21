// Jedes Kapitel ist eine Adresse, und jede Adresse sagt, welches Kapitel sie ist.
//   node eidl/e2e/indexierbar.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT (SEO-Durchgang 19.11.2026, Befund 1). Gemessen am ausgelieferten
// Stand des dreiundzwanzigsten Deploys:
//
//   * `/eidl/?page=EiDL_6_Training_Optimierer` liefert nach dem Rendern **13 482 Zeichen** und
//     ein richtiges `<h1>Training und Optimierer</h1>`. Die Adresse war also da -- eine Abfrage
//     ist Teil der Adresse, ein `#fragment` nicht.
//   * Und trotzdem war `<title>` auf allen zwoelf **derselbe** ("EiDL interaktiv"), die
//     Beschreibung dieselbe, und das Canonical zeigte auf die Huelle `/eidl/`. Das ist die
//     Ansage "nimm diese Adresse nicht": zwoelf Kapitel werden zu einer Seite mit 937 Zeichen.
//
// Was hier geprueft wird, ist genau diese Kette, und zwar an **jedem** Kapitel einzeln, weil ein
// Durchschnitt hier nichts sagt: eine Seite, die ihren Kopf nicht stellt, ist eine Seite, die
// verschwindet. Dazu die Sitemap, denn sie ist der einzige Weg, auf dem ein Crawler diese
// Adressen findet -- verlinkt sind sie nirgends (das Inhaltsverzeichnis arbeitet mit
// Fragmenten, damit ein Klick darin nicht die Seite neu laedt und Pyodide neu startet).
//
// ALLE ZWOELF KAPITEL WERDEN IN EINEM KONTEXT BESUCHT, und das ist Absicht: so prueft die Probe
// nebenbei den Fall, der die Studierenden betrifft. Beim ersten Entwurf war sie rot, und zwar an
// elf von elf Kapiteln -- `loadUserAndPages` liess die **gemerkte** Seite gegen die in der
// Adresse genannte gewinnen, also funktionierte ein geteilter Link auf ein Kapitel nur in einem
// Browser, der die Seite noch nie gesehen hatte. Behoben am 19.11.2026; Punkt 6 prueft die
// Gegenrichtung, damit das „weiter, wo ich war" dabei nicht verloren geht.
//
// WAS SIE NICHT PRUEFT, und das gehoert dazugesagt: ob ein Crawler **ohne** JavaScript etwas
// davon sieht. Er sieht es nicht -- der gebaute Kopf der Huelle traegt weiter den einen Titel.
// Das ist der sichere Fehlerfall (eine Seite statt zwoelf) und die Grenze dieser Loesung; die
// vollstaendige Antwort ist das Vorrendern (Stufe 3, Punkt 4 der Verschlankung).
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=einertitel      ein Skript haelt den Titel auf dem der Huelle -> Punkt 2 rot
//   EIDL_GEGENPROBE=huellecanonical dito fuer das Canonical                      -> Punkt 4 rot
//   EIDL_GEGENPROBE=fehltinsitemap  ein erfundenes Kapitel in der Erwartung      -> Punkt 1 rot
//   EIDL_GEGENPROBE=schemaweg       das JSON-LD aus der geholten Huelle geschnitten -> Punkt 7 rot
//   EIDL_GEGENPROBE=llmsleer        llms.txt auf eine Zeile gekuerzt             -> Punkt 8 rot
//   EIDL_GEGENPROBE=titelkurz       der gebaute Titel auf "EiDL interaktiv" gesetzt -> Punkt 9 rot
//
// PUNKT 7 BIS 9 LESEN DEN ROHEN TEXT, nicht das gerenderte Dokument: `request.get` statt
// `page.goto`. Das ist der Unterschied, auf den es dort ankommt -- genau diese drei Dinge sind
// das, was ein Crawler OHNE JavaScript von diesem Angebot sieht, und die Punkte 2 bis 6 sagen
// ueber ihn nichts. Darum faelschen ihre Gegenproben auch den geholten Text und nicht die Seite.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

const INDEX = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "..", "frontend", "src", "book", "buch_index.json.load_by_url"),
  "utf-8"));
const SLUGS = INDEX.pageSlugsList;
const ERSTE = SLUGS[0];
// Die Adresse eines Kapitels: seit dem Vorrendern (19.11.2026) ein eigener Pfad, vorher
// `?page=<slug>`. Dieselbe Form wie in `frontend/src/kapiteladresse.js`, hier abgeschrieben,
// weil diese Probe CommonJS ist; dass beide uebereinstimmen, prueft `vorgerendert.js` an jeder
// ausgelieferten Seite.
const PFAD = (slug) => (slug === ERSTE ? "/eidl/" : `/eidl/kapitel/${encodeURIComponent(slug)}/`);
// Erwartet werden die Kapitel ohne das erste: das ist unter `/eidl/` zu haben.
const ERWARTET = GEGENPROBE === "fehltinsitemap"
  ? [...SLUGS.slice(1), "EiDL_99_Gibt_Es_Nicht"]
  : SLUGS.slice(1);

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();
  const kontext = await browser.newContext({ viewport: { width: 1280, height: 900 } });

  // Pyodide und das Tar werden abgewiesen: der Kopf der Seite wird von `afterSetPage` gestellt,
  // sobald Index und Kapiteldatei da sind, und das ist lange vor der Python-Laufzeit. Ohne diese
  // Zeile holte die Probe 4,7 MB Tar **zwoelfmal**. Gemessen, dass es nichts aendert: mit und
  // ohne Abweisung stehen dieselben Titel, Beschreibungen und Canonicals im Dokument.
  await kontext.route(/pyodide|python_core\.tar|\.whl$|sqlite3\.zip/, (route) => route.abort());

  if (GEGENPROBE === "einertitel") {
    await kontext.addInitScript(() => {
      setInterval(() => { document.title = "EiDL interaktiv"; }, 40);
    });
  }
  if (GEGENPROBE === "huellecanonical") {
    await kontext.addInitScript(() => {
      setInterval(() => {
        const l = document.head.querySelector('link[rel="canonical"]');
        // Seit den Kapitelpfaden (19.11.2026) heisst „zeigt auf die Huelle": alles hinter
        // `/eidl/` weg. Vorher schnitt diese Zeile `?…` ab -- und war danach gruen, weil es
        // kein `?` mehr gab. Eine Gegenprobe, die die alte Form faelscht, prueft nichts.
        if (l) l.setAttribute("href", l.getAttribute("href").replace(/\/eidl\/.+$/, "/eidl/"));
      }, 40);
    });
  }

  // ---------- 1: die Sitemap nennt jedes Kapitel genau einmal ----------
  const sitemap = await (await kontext.request.get(`${BASE}/sitemap.xml`)).text();
  const geloc = [...sitemap.matchAll(/<loc>(.*?)<\/loc>/g)].map((m) => m[1]);
  const fehlen = ERWARTET.filter((slug) => !geloc.some((u) => u.endsWith(PFAD(slug))));
  const doppelt = ERWARTET.filter(
    (slug) => geloc.filter((u) => u.endsWith(PFAD(slug))).length > 1);
  const huelleDrin = geloc.some((u) => u.endsWith("/eidl/"));
  // Die erste Seite IST die Huelle; doppelt waere sie als eigener Kapitelpfad.
  const erstesDoppelt = geloc.some((u) => u.endsWith(`/eidl/kapitel/${encodeURIComponent(ERSTE)}/`));
  sagt(fehlen.length === 0 && doppelt.length === 0 && huelleDrin && !erstesDoppelt,
    `die Sitemap nennt alle ${ERWARTET.length} Kapitel und die Huelle, jedes genau einmal`
    + ` (${geloc.length} Adressen)`
    + (fehlen.length ? ` -- FEHLEN: ${fehlen.join(", ")}` : "")
    + (doppelt.length ? ` -- DOPPELT: ${doppelt.join(", ")}` : "")
    + (!huelleDrin ? " -- die Huelle /eidl/ fehlt" : "")
    + (erstesDoppelt ? ` -- ${ERSTE} steht doppelt drin (als Huelle und als Kapitelpfad)` : ""));

  // Alle genannten Adressen sollen auch antworten. 404 in einer Sitemap ist der klassische Weg,
  // Vertrauen bei einer Suchmaschine zu verlieren.
  const schlecht = [];
  for (const u of geloc) {
    const a = await kontext.request.get(u.replace(/^https?:\/\/[^/]+/, BASE),
      { failOnStatusCode: false });
    if (a.status() !== 200) schlecht.push(`${u} -> ${a.status()}`);
  }
  sagt(schlecht.length === 0,
    `jede Adresse der Sitemap antwortet mit 200 (${geloc.length} geprueft)`
    + (schlecht.length ? ` -- NICHT 200: ${schlecht.join("; ")}` : ""));

  // ---------- 2 bis 5: je Kapitel ----------
  const koepfe = [];
  for (const slug of SLUGS) {
    const abfrage = slug === ERSTE ? "" : PFAD(slug).replace(/^\/eidl\//, "");
    const seite = await kontext.newPage();
    await seite.goto(`${BASE}/eidl/${abfrage}`, { waitUntil: "load" });
    await seite.waitForFunction(
      () => (document.querySelector(".book-text h1")?.textContent || "").length > 0,
      null, { timeout: 60000 }).catch(() => {});
    await seite.waitForTimeout(600);
    koepfe.push({
      slug,
      erwarteterTitel: INDEX.pages[slug].kopftitel || INDEX.pages[slug].title,   // kopftitel: nur die Huelle
      erwarteteH1: INDEX.pages[slug].title,
      erwarteteBeschreibung: INDEX.pages[slug].beschreibung,
      abfrage,
      ...(await seite.evaluate(() => ({
        titel: document.title,
        beschreibung: document.head.querySelector('meta[name="description"]')?.getAttribute("content") || null,
        kanonisch: document.head.querySelector('link[rel="canonical"]')?.getAttribute("href") || null,
        ogUrl: document.head.querySelector('meta[property="og:url"]')?.getAttribute("content") || null,
        h1: document.querySelector(".book-text h1")?.textContent || null,
        zeichen: (document.querySelector(".book-text")?.textContent || "").trim().length,
      }))),
    });
    await seite.close();
  }

  const titelFalsch = koepfe.filter((k) => !k.titel.includes(k.erwarteterTitel));
  const titelDoppelt = [...new Set(koepfe.map((k) => k.titel))].length !== koepfe.length;
  sagt(titelFalsch.length === 0 && !titelDoppelt,
    `alle ${koepfe.length} Kapitel tragen ihren eigenen Titel, keiner doppelt`
    + ` (z.B. "${koepfe[1]?.titel}")`
    + (titelFalsch.length ? ` -- FALSCH: ${JSON.stringify(titelFalsch.map((k) => [k.slug, k.titel]))}` : "")
    + (titelDoppelt ? ` -- NICHT EINMALIG: ${JSON.stringify(koepfe.map((k) => k.titel))}` : ""));

  const beschrFehlt = koepfe.filter((k) => !k.beschreibung || k.beschreibung !== k.erwarteteBeschreibung);
  const beschrKurz = koepfe.filter((k) => (k.beschreibung || "").length < 70 || (k.beschreibung || "").length > 170);
  const beschrDoppelt = [...new Set(koepfe.map((k) => k.beschreibung))].length !== koepfe.length;
  sagt(beschrFehlt.length === 0 && beschrKurz.length === 0 && !beschrDoppelt,
    `jedes Kapitel hat seine eigene Beschreibung aus dem Buchindex, 70 bis 170 Zeichen`
    + (beschrFehlt.length ? ` -- WEICHT AB: ${beschrFehlt.map((k) => k.slug).join(", ")}` : "")
    + (beschrKurz.length ? ` -- LAENGE: ${JSON.stringify(beschrKurz.map((k) => [k.slug, (k.beschreibung || "").length]))}` : "")
    + (beschrDoppelt ? " -- NICHT EINMALIG" : ""));

  // Die Grundadresse ist die **gebaute** (aus `deploy/site.env`), nicht die des Testservers:
  // genau dafuer ist ein Canonical da, und `src/seitenkopf.js` liest sie aus dem Dokument.
  const grund = koepfe[0]?.kanonisch?.replace(/\?.*$/, "") || "";
  const kanonFalsch = koepfe.filter((k) => k.kanonisch !== grund + k.abfrage);
  const ogFalsch = koepfe.filter((k) => k.ogUrl && k.ogUrl !== grund + k.abfrage);
  sagt(grund.endsWith("/eidl/") && kanonFalsch.length === 0 && ogFalsch.length === 0,
    `jedes Kapitel zeigt kanonisch auf sich selbst, die erste Seite auf die Huelle`
    + ` (Grundadresse ${grund || "(keine)"})`
    + (!grund.endsWith("/eidl/") ? " -- die Grundadresse endet nicht auf /eidl/" : "")
    + (kanonFalsch.length ? ` -- FALSCH: ${JSON.stringify(kanonFalsch.map((k) => [k.slug, k.kanonisch]))}` : "")
    + (ogFalsch.length ? ` -- og:url FALSCH: ${JSON.stringify(ogFalsch.map((k) => [k.slug, k.ogUrl]))}` : ""));

  const ohneH1 = koepfe.filter((k) => !k.h1 || !k.h1.includes(k.erwarteteH1));
  const duenn = koepfe.filter((k) => k.zeichen < 400);
  sagt(ohneH1.length === 0 && duenn.length === 0,
    `jede dieser Adressen zeigt die Ueberschrift ihres Kapitels und Text`
    + ` (${Math.min(...koepfe.map((k) => k.zeichen))} bis ${Math.max(...koepfe.map((k) => k.zeichen))} Zeichen)`
    + (ohneH1.length ? ` -- OHNE PASSENDE H1: ${JSON.stringify(ohneH1.map((k) => [k.slug, k.h1]))}` : "")
    + (duenn.length ? ` -- ZU DUENN: ${JSON.stringify(duenn.map((k) => [k.slug, k.zeichen]))}` : ""));

  // ---------- 6: und die gemerkte Seite gewinnt, wenn die Adresse nichts sagt ----------
  // Die Gegenrichtung zu Punkt 2 bis 5, und sie ist der Grund, warum die Reihenfolge in
  // `loadUserAndPages` ueberhaupt eine Entscheidung ist: eine **genannte** Seite schlaegt die
  // gemerkte, eine Adresse ohne Angabe laesst die gemerkte stehen. Letzteres ist das
  // „weiter, wo ich war" des Kurses; es waere still weg, wenn jemand die Reihenfolge dreht.
  // Der Kontext oben hat gerade das letzte Kapitel besucht, also ist etwas gemerkt.
  const weiter = await kontext.newPage();
  await weiter.goto(`${BASE}/eidl/`, { waitUntil: "load" });
  await weiter.waitForFunction(
    () => (document.querySelector(".book-text h1")?.textContent || "").length > 0,
    null, { timeout: 60000 }).catch(() => {});
  await weiter.waitForTimeout(600);
  const gemerkt = await weiter.locator(".book-text h1").first().textContent().catch(() => null);
  const zuletzt = INDEX.pages[SLUGS[SLUGS.length - 1]].title;
  sagt((gemerkt || "").includes(zuletzt),
    `ohne Angabe in der Adresse geht es da weiter, wo man war ("${gemerkt}")`
    + (!(gemerkt || "").includes(zuletzt) ? ` -- erwartet war "${zuletzt}"` : ""));
  await weiter.close();

  // ---------- 7: das Course-Schema steht in der gebauten Huelle, ohne JavaScript ----------
  // Es lag auf der Startseite, und `/eidl/` -- die Adresse, die der Kurs IST -- trug keines
  // (SEO-Durchgang 19.11.2026, Befund 2). Geprueft wird nicht nur, dass es da ist, sondern dass
  // es dasselbe Ding meint wie das der Startseite (gleiches `@id`) und dass seine Kapitelliste
  // mit dem Buchindex uebereinstimmt -- eine `hasPart`-Liste, die den Korpus nicht mehr trifft,
  // waere schlimmer als keine.
  const verfaelsche = (was, text) => {
    if (GEGENPROBE === "schemaweg" && was === "huelle") {
      return text.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/, "");
    }
    if (GEGENPROBE === "titelkurz" && was === "huelle") {
      return text.replace(/<title>[\s\S]*?<\/title>/, "<title>EiDL interaktiv</title>");
    }
    if (GEGENPROBE === "llmsleer" && was === "llms") return "# EiDL interaktiv\n";
    return text;
  };
  const huelle = verfaelsche("huelle",
    await (await kontext.request.get(`${BASE}/eidl/`)).text());
  const start = await (await kontext.request.get(`${BASE}/`)).text();
  const ldAus = (html) => {
    const m = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
    let ld;
    try { ld = m ? JSON.parse(m[1]) : null; } catch (e) { return {kaputt: String(e)}; }
    // Die Startseite traegt seit dem 23.11.2026 einen `@graph` aus Website und Kurs (erstes SEO-Audit,
    // Befund 14); gemeint ist hier der Kurs.
    return ld && ld["@graph"] ? (ld["@graph"].find((k) => k["@type"] === "Course") || ld) : ld;
  };
  const schema = ldAus(huelle);
  const schemaStart = ldAus(start);
  const maengel = [];
  if (!schema) maengel.push("die Huelle traegt kein JSON-LD");
  else {
    if (schema["@type"] !== "Course") maengel.push(`@type ist ${schema["@type"]}`);
    if (schema["@id"] !== `${grund}#kurs`) maengel.push(`@id ist ${schema["@id"]}`);
    if (schema.url !== grund) maengel.push(`url ist ${schema.url}`);
    for (const feld of ["name", "description", "license", "teaches"]) {
      if (!schema[feld]) maengel.push(`${feld} fehlt`);
    }
    if (schema.provider?.["@type"] !== "Person") {
      maengel.push("provider ist keine Person (das Impressum sagt: privat, nicht die HHU)");
    }
    const teile = schema.hasPart || [];
    const erwarteteTeile = SLUGS.slice(1);
    if (teile.length !== erwarteteTeile.length) {
      maengel.push(`hasPart nennt ${teile.length} Kapitel, der Buchindex ${erwarteteTeile.length}`);
    }
    for (const slug of erwarteteTeile) {
      const teil = teile.find((x) => (x.url || "").endsWith(PFAD(slug)));
      if (!teil) maengel.push(`hasPart kennt ${slug} nicht`);
      else if (teil.name !== INDEX.pages[slug].title) {
        maengel.push(`hasPart nennt ${slug} "${teil.name}" statt "${INDEX.pages[slug].title}"`);
      }
    }
  }
  if (!schemaStart) maengel.push("die Startseite traegt kein JSON-LD");
  else if (schemaStart["@id"] !== schema?.["@id"]) {
    maengel.push(`Startseite und Huelle meinen zwei Kurse: ${schemaStart["@id"]} vs ${schema?.["@id"]}`);
  }
  sagt(maengel.length === 0,
    `die gebaute Huelle traegt das Course-Schema mit allen ${SLUGS.length - 1} Kapiteln,`
    + ` dasselbe @id wie die Startseite`
    + (maengel.length ? ` -- MAENGEL: ${maengel.join("; ")}` : ""));

  // ---------- 8: llms.txt ----------
  // Die statische Karte des Angebots (Befund 4). Sie ist das Einzige, was ein Crawler ohne
  // JavaScript ueber die 113 Aufgaben erfaehrt. Geprueft wird die Form nach llmstxt.org (H1,
  // mindestens ein Link) und der Inhalt: jede Kapiteladresse, und Aufgabentitel statt der
  // INTERNEN Namen -- der erste Entwurf listete `aufgabe_0_1` bis `aufgabe_10_6`, weil
  // `step_names` im Buchindex genau das ist.
  const llmsAntwort = await kontext.request.get(`${BASE}/llms.txt`, { failOnStatusCode: false });
  const llms = verfaelsche("llms", llmsAntwort.status() === 200 ? await llmsAntwort.text() : "");
  // Seit dem dritten SEO-Audit (27.11.2026) ist jede Aufgabe ein Link mit Nummer auf ihren Anker:
  // `- [1.5 Titel](.../kapitel/EiDL_1_Tensoren/#aufgabe-1-5)`. Nummer und Anker muessen passen.
  const aufgabeZeile = /^- \[(\d+)\.(\d+) (.+)\]\((https?:[^)#]+)#aufgabe-(\d+)-(\d+)\)$/;
  const punkte = llms.split("\n").map((z) => z.match(aufgabeZeile)).filter(Boolean);
  const schiefeAnker = punkte.filter((m) => m[1] !== m[5] || m[2] !== m[6]).map((m) => m[0]);
  const intern = punkte.filter((m) => /^(aufgabe|final_text)/.test(m[3])).map((m) => m[0]);
  const fehlendeKapitel = SLUGS.slice(1).filter((slug) => !llms.includes(`${PFAD(slug)})`));
  // „Willkommen“ ist der Einstieg, kein Kapitel: unter „## Kapitel“ stehen genau die anderen.
  const kapitelAbschnitt = (llms.split("\n## Kapitel\n")[1] || "").split("\n## ")[0];
  const kapitelZeilen = kapitelAbschnitt.split("\n").filter((z) => z.startsWith("- ["));
  const ohneAutor = !/Konrad Völkel/.test(llms);
  const llmsMaengel = [];
  if (llmsAntwort.status() !== 200) llmsMaengel.push(`Status ${llmsAntwort.status()}`);
  if (!llms.startsWith("# ")) llmsMaengel.push("keine H1 in der ersten Zeile");
  if (!llms.includes("](http")) llmsMaengel.push("kein einziger Markdown-Link");
  if (fehlendeKapitel.length) llmsMaengel.push(`ohne Kapitel: ${fehlendeKapitel.join(", ")}`);
  if (punkte.length < 100) llmsMaengel.push(`nur ${punkte.length} Aufgabentitel`);
  if (intern.length) llmsMaengel.push(`interne Namen statt Titel: ${intern.slice(0, 3).join(", ")}`);
  if (schiefeAnker.length) llmsMaengel.push(`Nummer und Anker passen nicht: ${schiefeAnker.slice(0, 3).join(", ")}`);
  if (kapitelZeilen.length !== SLUGS.length - 1) {
    llmsMaengel.push(`${kapitelZeilen.length} Eintraege unter „Kapitel“ statt ${SLUGS.length - 1}`);
  }
  if (ohneAutor) llmsMaengel.push("kein Autor");
  sagt(llmsMaengel.length === 0,
    `llms.txt nennt alle ${SLUGS.length - 1} Kapiteladressen und ${punkte.length} Aufgaben`
    + ` mit Nummer, Titel und Anker (${llms.length} Zeichen)`
    + (llmsMaengel.length ? ` -- MAENGEL: ${llmsMaengel.join("; ")}` : ""));

  // ---------- 9: der gebaute Titel sagt etwas ----------
  // Bis zum 19.11.2026 stand in der Huelle "EiDL interaktiv" -- fuenfzehn Zeichen, die den Namen
  // nennen (Befund 3). Wer JavaScript ausfuehrt, sieht ihn nie; wer nicht, sieht nur ihn.
  const gebauterTitel = (huelle.match(/<title>([\s\S]*?)<\/title>/) || [])[1] || "";
  const ogTitel = (huelle.match(/<meta property="og:title" content="(.*?)"/) || [])[1] || "";
  const titelMaengel = [];
  if (gebauterTitel.trim() === "EiDL interaktiv") titelMaengel.push("nur der Name");
  if (gebauterTitel.length < 30 || gebauterTitel.length > 65) {
    titelMaengel.push(`${gebauterTitel.length} Zeichen (30 bis 65)`);
  }
  if (gebauterTitel !== ogTitel) titelMaengel.push(`og:title weicht ab: "${ogTitel}"`);
  sagt(titelMaengel.length === 0,
    `der gebaute Titel der Huelle sagt, worum es geht: "${gebauterTitel}"`
    + (titelMaengel.length ? ` -- MAENGEL: ${titelMaengel.join("; ")}` : ""));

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
