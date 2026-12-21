// Frage, Gerüst, Auflösung: das neue Aufgabenformat im Browser (27.11.2026).
//   node eidl/e2e/vorlage.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT. Seit dem Pilot vom 26.11.2026 (Maßstab für Aufgabentexte) steht
// bei Aufgaben im neuen Format das Geruest im Editor, und die Auflösung erscheint erst nach dem
// Bestehen. Beides passiert nur im Browser (`book/store.js`: `vorlageEinsetzen`, `moveStep`;
// `Buch.js`: `PassedStep`), und keine andere Probe sieht es. Gemessen an Kapitel 1 (Tensoren):
//
//   1. Wer das Kapitel frisch betritt, findet das Geruest von 1.1 im Editor.
//   2. Mit der Musterloesung besteht 1.1, und darunter steht die Auflösung.
//   3. Danach steht das Geruest von 1.2 im Editor, nicht die alte Loesung.
//   4. Was jemand selbst getippt hat, ueberschreibt kein Geruest -- auch nicht nach einem
//      Kapitelwechsel hin und zurueck.
//
// Gegenprobe (muss rot sein):
//   EIDL_GEGENPROBE=ohne_vorlage  die Kapiteldatei kommt ohne `vorlage`   -> Punkt 1 wird rot
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";
const KAPITEL = "/eidl/kapitel/EiDL_1_Tensoren/";
const LOESUNG_11 = "x = torch.zeros(5, 10, 4)\nform = (5, 10, 4)\nachsen = 3\nzahlen = 200\n";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();
  const kontext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  if (GEGENPROBE === "ohne_vorlage") {
    await kontext.route(/EiDL_1_Tensoren\.json\..*\.load_by_url$/, async (r) => {
      const antwort = await r.fetch();
      const seite = await antwort.json();
      seite.steps.forEach((s) => { delete s.vorlage; });
      await r.fulfill({ response: antwort, body: JSON.stringify(seite) });
    });
  }
  const page = await kontext.newPage();
  const imEditor = () => page.evaluate(() => document.querySelector("#editor")?.env?.editor?.getValue() ?? "");
  const setzeEditor = (code) => page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);

  // ---------- 1: das Geruest steht beim Betreten im Editor ----------
  await page.goto(`${BASE}${KAPITEL}`, { waitUntil: "load" });
  await page.waitForSelector("#editor .ace_content", { timeout: 60000 });
  await page.waitForFunction(() => (document.querySelector("#editor")?.env?.editor?.getValue() || "").includes("form = (..., ..., ...)"),
    null, { timeout: 15000 }).catch(() => {});
  const anfang = await imEditor();
  sagt(anfang.includes("form = (..., ..., ...)") && anfang.includes("torch.zeros(5, 10, 4)"),
    `beim Betreten steht das Geruest von 1.1 im Editor (${JSON.stringify(anfang.split("\n")[0])})`);

  // ---------- 2: bestehen, und die Auflösung erscheint ----------
  // Der Skriptverweis steht seit dem 27.11.2026 schon vor dem Bestehen unter der Frage, nicht in
  // der Auflösung (`core/eidl_steps.py`, `_aufloesung`).
  const frageText = await page.evaluate(() => document.querySelector("#step-text-0")?.textContent || "");
  sagt(frageText.includes("Im Skript") && !(await page.$(".step-passed")),
    "vor dem Bestehen steht der Skriptverweis schon unter der Frage");
  await setzeEditor(LOESUNG_11);
  await page.waitForTimeout(300);
  await page.getByRole("button", { name: /Ausführen/ }).first().click();
  const aufl = await page.waitForSelector(".step-passed .aufloesung", { timeout: 180000 }).catch(() => null);
  const auflText = aufl ? (await aufl.textContent()) : "";
  sagt(auflText.includes("(5, 10, 4)") && !auflText.includes("Im Skript"),
    `nach dem Bestehen steht die Auflösung da, ohne den Skriptverweis ein zweites Mal (${auflText.length} Zeichen)`);

  // ---------- 3: danach das Geruest der naechsten Aufgabe ----------
  await page.waitForFunction(() => (document.querySelector("#editor")?.env?.editor?.getValue() || "").includes("sa = ..."),
    null, { timeout: 10000 }).catch(() => {});
  const danach = await imEditor();
  sagt(danach.includes("sa = ...") && !danach.includes("zahlen = 200"),
    "danach steht das Geruest von 1.2 im Editor, nicht die Loesung von 1.1");

  // ---------- 4: eigener Code bleibt ----------
  await setzeEditor("# mein eigener Versuch\n");
  await page.waitForTimeout(800);
  await page.goto(`${BASE}/eidl/kapitel/EiDL_2_Perzeptron/`, { waitUntil: "load" });
  await page.waitForSelector("#editor .ace_content", { timeout: 60000 });
  await page.waitForTimeout(1500);
  await page.goto(`${BASE}${KAPITEL}`, { waitUntil: "load" });
  await page.waitForSelector("#editor .ace_content", { timeout: 60000 });
  await page.waitForTimeout(2500);
  const eigen = await imEditor();
  sagt(eigen.startsWith("# mein eigener Versuch"),
    `eigener Code ueberlebt einen Kapitelwechsel hin und zurueck (${JSON.stringify(eigen.split("\n")[0])})`);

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
