// Was eine Seite holt, holt sie erst, wenn sie es braucht.
//   node eidl/e2e/nachladen.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT (18.11.2026, Verschlankung Stufe 2). Die Stufe hat zwei Dinge
// getrennt, die vorher in einem Stueck kamen:
//
//   1. **Das Buch.** Vorher eine Datei mit 414 937 Byte, die auf jeder Seite mitkam -- auch im
//      Inhaltsverzeichnis, das eine Liste von zwoelf Links ist. Jetzt ein Index mit 3 831 Byte
//      und eine Datei je Seite, geholt beim Aufschlagen.
//   2. **Der Editorkomplex.** Ace, react-ace, diff-match-patch, fast-equals, 1 087 kB
//      Quelltext, lagen im Einstiegsbrocken. Jetzt in `Buch.js` hinter einem `import()`.
//
// `scripts/pruefe_budget.py` haelt die **Struktur** fest: wie gross die Brocken sind und dass
// `ace-builds` nicht im Einstieg liegt. Das ist eine Aussage ueber den Bauplan. Diese Probe
// misst, was daraus im Browser wird, und das ist eine andere Frage: dass niemand die Dateien
// doch holt (ein vorsorglicher `fetch`, ein `modulepreload`, ein Dienstarbeiter, der das Buch
// gleich mitnimmt), und dass das Nachladen beim Blaettern wirklich funktioniert.
//
// Die Punkte 2, 3 und 5 sind absichtlich so gebaut, dass sie **ohne** das Nachladen rot waeren:
// die drei Gegenproben unten blockieren genau die Anfrage, von der ein Punkt lebt. Eine Probe,
// die auch dann gruen bleibt, wenn man ihr die Grundlage wegnimmt, prueft nichts.
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=vorabseite    das Verzeichnis holt eine Aufgabenseite -> Punkt 1 wird rot
//   EIDL_GEGENPROBE=ohneseite     die Seitendatei wird blockiert          -> Punkt 2, 3 werden rot
//   EIDL_GEGENPROBE=ohnebrocken   `Buch.js` wird blockiert                -> Punkt 5 wird rot
//
// DIE ZWEI BLOCKIERENDEN GEGENPROBEN SCHALTEN DEN DIENSTARBEITER AB, und das ist keine
// Bequemlichkeit, sondern ein Messergebnis: mit ihm blieben sie **gruen**. Nachgemessen am
// 18.11.2026 -- die Anfrage wird blockiert, `pRetry` versucht es erneut, und beim zweiten Mal
// ist der Dienstarbeiter aktiv und liefert die Datei aus dem Precache. Der Aufgabentext stand da,
// obwohl kein Byte aus dem Netz kam. Das Buch ist also wirklich offline vollstaendig, auch
// aufgeteilt in dreizehn Dateien -- genau die Nebenwirkung, die im Plan der Verschlankung als
// „muss bewusst neu entschieden werden" stand. Um das *Nachladen* zu pruefen, muss der
// Precache darum aus dem Weg.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

const name = (url) => url.split("/").pop().split("?")[0];

(async () => {
  const browser = await chromium.launch();
  const blockt = GEGENPROBE === "ohneseite" || GEGENPROBE === "ohnebrocken";
  const kontext = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    // Siehe den Kopf: nur die blockierenden Gegenproben schalten ihn ab. Im Normallauf ist er
    // an, damit gemessen wird, was Studierende bekommen.
    serviceWorkers: blockt ? "block" : "allow",
  });
  const page = await kontext.newPage();

  // Mitgeschrieben wird, was an Buchdateien und Brocken ueber die Leitung geht.
  const seiten = [];      // Dateien einzelner Buchseiten
  const indexe = [];      // der Buchindex
  const brocken = [];     // der nachgeladene Buchteil
  page.on("response", (r) => {
    const u = r.url();
    if (/buch_index\.json\./.test(u)) indexe.push(name(u));
    else if (/\.json\.[A-Za-z0-9_-]+\.load_by_url$/.test(u)) seiten.push(name(u));
    if (/\/Buch\.[A-Za-z0-9_-]+\.js$/.test(u)) brocken.push(name(u));
  });

  if (GEGENPROBE === "ohneseite") {
    await page.route(/\.json\.[A-Za-z0-9_-]+\.load_by_url$/,
      (route) => (/buch_index/.test(route.request().url()) ? route.continue() : route.abort()));
  }
  if (GEGENPROBE === "ohnebrocken") {
    await page.route(/\/Buch\.[A-Za-z0-9_-]+\.js$/, (route) => route.abort());
  }

  // ---------- 1: das Inhaltsverzeichnis holt den Index und keine Aufgabe ----------
  await page.goto(`${BASE}/eidl/#toc`, { waitUntil: "load" });
  await page.waitForSelector(".toc-ol", { timeout: 60000 });
  if (GEGENPROBE === "vorabseite") {
    // Genau das, was nicht passieren soll: eine Aufgabenseite vorsorglich holen. Die Adresse
    // steht im Buendel; hier wird sie aus dem Namensmuster gebaut, das der Index kennt.
    await page.evaluate(async () => {
      const adresse = [...document.querySelectorAll("script, link")].map((e) => e.src || e.href)
        .find((a) => a && a.includes("/static/js/main."));
      const quelle = await (await fetch(adresse)).text();
      const treffer = quelle.match(/static\/media\/EiDL_[A-Za-z0-9_]+\.json\.[A-Za-z0-9_-]+\.load_by_url/);
      if (treffer) await fetch("/eidl/" + treffer[0]);
    });
  }
  // Der Dienstarbeiter faengt an, den Precache zu fuellen -- darin liegt das ganze Buch, und das
  // ist gewollt (offline soll alles da sein). Er tut es nach `load`; gewartet wird darum lang
  // genug, dass ein *vorsorgliches* Holen durch die Seite selbst auffaellt, aber die Anfragen
  // des Dienstarbeiters laufen ueber seinen eigenen Kontext und erscheinen hier nicht.
  await page.waitForTimeout(3000);
  sagt(indexe.length === 1 && seiten.length === 0,
    `das Inhaltsverzeichnis holt den Buchindex und keine einzige Aufgabenseite`
    + ` (Index: ${indexe.join(",") || "keiner"}; Seiten: ${seiten.join(",") || "keine"})`);
  sagt(brocken.length === 0,
    `und auch den Buchteil mit dem Editor nicht (${brocken.join(",") || "keinen"})`);

  // ---------- 2 und 3: eine Seite aufschlagen holt genau ihre Datei ----------
  const vorher = seiten.length;
  await page.locator('.toc-seiten a[href="#EiDL_1_Tensoren"]').first()
    .click({ timeout: 20000 }).catch(() => {});
  const kam = await page.waitForSelector("#step-text-0", { timeout: 20000 }).then(() => true)
    .catch(() => false);
  await page.waitForTimeout(2500);
  const titel = kam
    ? (await page.locator(".book-text h1").first().textContent().catch(() => "")) : "(nichts)";
  sagt(kam && /Tensoren/i.test(titel || ""),
    `nach dem Klick steht der Aufgabentext der geklickten Seite da ("${titel}")`);
  const neue = seiten.slice(vorher);
  sagt(neue.length === 1 && neue[0].startsWith("EiDL_1_Tensoren"),
    `dafuer wurde genau eine Datei geholt, und zwar ihre (${neue.join(",") || "keine"})`);

  // ---------- 4: blaettern holt die naechste, und nur die ----------
  const vorHier = seiten.length;
  // `catch`, damit eine Gegenprobe bis zum Schluss laeuft und ihr Urteil druckt: wenn der
  // Aufgabentext gar nicht da ist, gibt es auch keinen „zurueck"-Knopf.
  await page.locator(".previous-button").first().click({ timeout: 20000 }).catch(() => {});
  await page.waitForFunction(
    () => /Vektor/i.test(document.querySelector(".book-text h1")?.textContent || ""),
    null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const geblaettert = seiten.slice(vorHier);
  const titel2 = await page.locator(".book-text h1").first().textContent().catch(() => "");
  sagt(/Vektor/i.test(titel2 || "")
    && geblaettert.length === 1 && geblaettert[0].startsWith("EiDL_0_Vektoren"),
    `„zurueck" fuehrt auf die vorige Seite und holt genau deren Datei`
    + ` (${geblaettert.join(",") || "keine"})`);

  // ---------- 5: der Editor kommt aus dem nachgeladenen Brocken ----------
  sagt(brocken.length === 1 && await page.locator("#editor").count() === 1,
    `der Editor steht da, und sein Brocken wurde genau einmal geholt`
    + ` (${brocken.join(",") || "keiner"})`);

  // ---------- 6: der Stand im Verzeichnis kommt aus dem Index ----------
  // Das ist der Grund, warum der Schnitt dort liegt, wo er liegt: das Verzeichnis zeigt zu jeder
  // Seite „x von y Schritten", und y ist die Laenge von `step_names`. Lage die Zahl in den
  // Schritten selbst, muesste das Verzeichnis alle zwoelf Seiten holen -- also genau das, was
  // vorher geschah. Gemessen wird in einem **frischen** Fenster, damit keine Datei aus dem Lauf
  // oben mitzaehlt.
  const toc = await kontext.newPage();
  const tocSeiten = [];
  toc.on("response", (r) => {
    const u = r.url();
    if (/\.json\.[A-Za-z0-9_-]+\.load_by_url$/.test(u) && !/buch_index/.test(u)) {
      tocSeiten.push(name(u));
    }
  });
  await toc.goto(`${BASE}/eidl/#toc`, { waitUntil: "load" });
  await toc.waitForSelector(".toc-ol", { timeout: 60000 });
  await toc.waitForTimeout(2500);
  const stand = await toc.locator(".toc-stand").count();
  sagt(stand >= 12 && tocSeiten.length === 0,
    `das Verzeichnis zeigt den Stand aller ${stand} Seiten, ohne eine davon zu holen`
    + ` (${tocSeiten.join(",") || "keine"}) -- die Schrittnamen stehen im Index`);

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
