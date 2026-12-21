// Moderation Stufe 1 (`?mod=1`) im echten Browser, gegen den gebauten Baum und mit den Kopfzeilen
// der Produktion (CSP!). Gemessen wird der ganze Weg bis zur Exportdatei -- die schreibt die Probe
// nach <SHOTS>/mod_export.json, damit `eidl/patch_korpus.py --probe` sie danach annehmen muss.
//   node eidl/e2e/moderation.js [BASE_URL] [SCHREIBORDNER]
// playwright wie in e2e_browser.js über NODE_PATH.
//
// Punkt 1 ist die Gegenprobe: ohne `?mod=1` darf nichts davon da sein und die Felderdatei nicht
// einmal geladen werden. Fällt er aus, misst der Rest nichts -- dann wäre die Moderation immer an.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const RAUS = process.argv[3] || "/tmp";
const SEITE = "EiDL_0_Vektoren";
let ok = true;
const sagt = (gut, text) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${text}`); };

(async () => {
  const browser = await chromium.launch();
  const kontext = await browser.newContext({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true });
  const konsole = [];
  const felderAbrufe = [];
  const fremde = new Set();

  const beobachte = (page) => {
    page.on("console", (m) => m.type() === "error" && konsole.push(m.text()));
    page.on("request", (r) => {
      const url = r.url();
      if (url.includes("eidl_felder.json")) felderAbrufe.push(url);
      if (!url.startsWith(BASE) && !url.startsWith("data:") && !url.startsWith("blob:")) fremde.add(new URL(url).host);
    });
  };

  // ---------- 1: Gegenprobe, ohne ?mod=1 ----------
  const normal = await kontext.newPage();
  beobachte(normal);
  await normal.goto(`${BASE}/eidl/?page=${SEITE}`);
  await normal.waitForSelector("#editor", { timeout: 60000 });
  await normal.waitForTimeout(800);
  sagt(await normal.locator(".mod-kasten").count() === 0, "ohne ?mod=1 steht kein Moderationskasten auf der Seite");
  sagt(await normal.locator(".mod-leiste").count() === 0, "ohne ?mod=1 gibt es auch die Leiste nicht");
  sagt(felderAbrufe.length === 0, "ohne ?mod=1 wird eidl_felder.json nicht einmal geladen");
  await normal.close();

  // ---------- 2 bis 10: mit ?mod=1 ----------
  const page = await kontext.newPage();
  beobachte(page);
  await page.goto(`${BASE}/eidl/?page=${SEITE}&mod=1`);
  await page.waitForSelector(".mod-kasten", { timeout: 60000 });
  sagt(felderAbrufe.length === 1, `mit ?mod=1 wird eidl_felder.json genau einmal geladen (${felderAbrufe.length})`);

  const kaesten = await page.locator(".mod-kasten").count();
  sagt(kaesten > 5, `jede Aufgabe der Seite hat einen Kasten (${kaesten})`);
  // Ohne ?mod=1 wären die späteren Schritte display:none -- bearbeiten könnte man dann nur die
  // bestandenen. Darum muss der letzte Kasten wirklich sichtbar sein, nicht nur im DOM stehen.
  sagt(await page.locator(".mod-kasten").last().isVisible(), "auch die noch nicht bearbeiteten Aufgaben sind sichtbar");

  const erster = page.locator('.mod-kasten[data-mod-aufgabe="0.1"]');
  sagt(await erster.count() === 1, "der Kasten trägt die Aufgaben-id aus dem Korpus (0.1)");
  const felder = await erster.locator("textarea").count();
  sagt(felder === 7, `sieben Prosafelder je Aufgabe (${felder})`);

  const aufgabenfeld = erster.locator('textarea[data-mod-feld="0.1/aufgabe"]');
  const vorher = await aufgabenfeld.inputValue();
  sagt(vorher.length > 10 && /hadamard/i.test(vorher),
       `das Feld steht gefüllt da: „${vorher.slice(0, 60)}…“`);

  const textVorher = await page.locator("#step-text-0").innerText();
  const NEU = vorher + " Dieser Satz kommt aus der Moderation.";
  await aufgabenfeld.fill(NEU);
  await page.waitForTimeout(150);
  sagt(await page.locator('.mod-feld.mod-geaendert textarea[data-mod-feld="0.1/aufgabe"]').count() === 1,
       "das geänderte Feld ist als geändert markiert");
  sagt(await page.locator("[data-mod-zahl]").getAttribute("data-mod-zahl") === "1",
       "die Leiste zählt eine Änderung");

  // Hinweise: ein Abschnitt mehr ist ein Hinweis mehr. Seit dem 19.11.2026 trennt eine Zeile
  // `---` die Hinweise und nicht mehr der Zeilenumbruch -- die Ketten enden mit mehrzeiligem Code.
  const hinweisfeld = erster.locator('textarea[data-mod-feld="0.1/hinweise"]');
  const hinweiseVorher = (await hinweisfeld.inputValue()).split(/\n-{3,}[ \t]*(?:\n|$)/).filter((z) => z.trim()).length;
  await hinweisfeld.fill((await hinweisfeld.inputValue()) + "\n---\nProbe: ein Hinweis mehr.");
  await page.waitForTimeout(150);
  sagt(await page.locator("[data-mod-zahl]").getAttribute("data-mod-zahl") === "2",
       "die Leiste zählt die zweite Änderung");

  // 7: der Text über den Feldern bleibt der gebaute -- die Seite setzt nichts neu zusammen
  sagt((await page.locator("#step-text-0").innerText()).startsWith(textVorher.slice(0, 200)),
       "der Aufgabentext über den Feldern ist unverändert der gebaute");

  // 8: Neuladen behält die Änderung (localStorage)
  await page.reload();
  await page.waitForSelector(".mod-kasten", { timeout: 60000 });
  sagt(await page.locator('textarea[data-mod-feld="0.1/aufgabe"]').inputValue() === NEU,
       "nach dem Neuladen steht die Änderung noch da");

  // 9: Export -- Download und Text, und beides muss dasselbe sein
  const wartenAufDatei = page.waitForEvent("download", { timeout: 8000 }).catch(() => null);
  await page.getByRole("button", { name: "Exportieren" }).click();
  const datei = await wartenAufDatei;
  sagt(!!datei && /^eidl_texte_\d{4}-\d{2}-\d{2}\.json$/.test(datei.suggestedFilename()),
       `der Download kommt durch die CSP: ${datei ? datei.suggestedFilename() : "kein Download"}`);
  const text = await page.locator("[data-mod-export]").inputValue();
  let daten = null;
  try {
    daten = JSON.parse(text);
  } catch (e) {
    sagt(false, `die Exportdatei ist kein JSON: ${e.message}`);
  }
  if (daten) {
    sagt(daten.format === "eidl-texte/1", `Format ${daten.format}`);
    sagt(daten.aenderungen.length === 2, `genau die zwei Änderungen stehen drin (${daten.aenderungen.length})`);
    const a = daten.aenderungen.find((x) => x.feld === "aufgabe");
    sagt(a && a.id === "0.1" && a.alt === vorher && a.neu === NEU,
         "die Änderung trägt Aufgabe, Feld, Grundlage und neuen Text");
    const h = daten.aenderungen.find((x) => x.feld === "hinweise");
    sagt(h && Array.isArray(h.neu) && h.neu.length === hinweiseVorher + 1,
         `das Listenfeld kommt als Liste mit einem Eintrag mehr (${h ? h.neu.length : "?"} statt ${hinweiseVorher})`);
    fs.writeFileSync(path.join(RAUS, "mod_export.json"), text);
    console.log(`  (nach ${path.join(RAUS, "mod_export.json")} geschrieben)`);
  }

  // 10: Verwerfen räumt auf
  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Verwerfen" }).click();
  await page.waitForTimeout(200);
  sagt(await page.locator("[data-mod-zahl]").getAttribute("data-mod-zahl") === "0",
       "Verwerfen setzt den Zähler auf null");
  sagt(await page.locator('textarea[data-mod-feld="0.1/aufgabe"]').inputValue() === vorher,
       "das Feld zeigt wieder den Text aus dem Korpus");
  await page.reload();
  await page.waitForSelector(".mod-kasten", { timeout: 60000 });
  sagt(await page.locator(".mod-feld.mod-geaendert").count() === 0,
       "nach dem Neuladen ist auch im localStorage nichts mehr übrig");

  sagt((await kontext.cookies()).length === 0, "Cookies: keine");
  sagt(fremde.size === 0, `fremde Hosts: ${fremde.size === 0 ? "keine" : [...fremde].join(", ")}`);
  sagt(konsole.length === 0, `Konsolenfehler: ${konsole.length === 0 ? "keine" : konsole.join(" | ")}`);

  await page.screenshot({ path: path.join(RAUS, "moderation.png"), fullPage: false });
  await browser.close();
  console.log(ok ? "\nBestanden." : "\nNICHT bestanden.");
  process.exit(ok ? 0 : 1);
})();
