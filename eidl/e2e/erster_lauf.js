// Der erste Lauf auf einer Kapitelseite, wie er seit dem 27.11.2026 sein soll
// (drittes SEO-Audit):
//   node eidl/e2e/erster_lauf.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Gemessen auf Telefon (390 px, Touch) und Desktop (1366 px), jeweils mit leerem Cache:
//   1. Beim blossen Oeffnen geht keine Anfrage an `/eidl/pyodide/` (vorher 38 MB nach 0,2 s).
//   2. Der Klick in den Editor startet das Laden, und im Terminal steht in Worten, was laedt.
//   3. Ein falscher Lauf: der Grund steht unter der Ausgabe und ist im Bild (vorher nur in der
//      zugeklappten Karte „Rückmeldung“, auf dem Telefon ueber dem Editor).
//   4. Ein richtiger Lauf: „Geschafft“ steht im Bild (vorher sprang die Seite zur naechsten
//      Aufgabe), darunter der Knopf „Weiter zu 1.2 →“.
//   5. Der Knopf fuehrt zu 1.2 und setzt den Fokus auf ihre Ueberschrift.
// Jede dieser Bedingungen faellt um, wenn die Aenderung dahinter zurueckgenommen wird; 1 und 3
// sind am 27.11.2026 vor der Aenderung rot gemessen worden (SXO-Bericht, `seo_003/findings/sxo.md`).
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

const RICHTIG = "x = torch.zeros(5, 10, 4)\nform = (5, 10, 4)\nachsen = 3\nzahlen = 200\n"
  + "print(tuple(x.shape), x.ndim, x.numel())";
const FALSCH = RICHTIG.replace("zahlen = 200", "zahlen = 199");
const setze = (s, code) => s.evaluate((c) => document.querySelector(".ace_editor").env.editor.setValue(c, 1), code);

(async () => {
  const browser = await chromium.launch();
  for (const [name, viewport] of [["Telefon", { width: 390, height: 844 }], ["Desktop", { width: 1366, height: 768 }]]) {
    const kontext = await browser.newContext({ viewport, hasTouch: name === "Telefon" });
    const s = await kontext.newPage();
    let pyodide = 0;
    s.on("request", (r) => { if (new URL(r.url()).pathname.startsWith("/eidl/pyodide/")) pyodide++; });

    await s.goto(`${BASE}/eidl/kapitel/EiDL_1_Tensoren/`);
    await s.waitForSelector(".ace_text-input", { timeout: 60000 });
    await s.waitForTimeout(4000);
    sagt(pyodide === 0, `${name}: beim Oeffnen keine Anfrage an /eidl/pyodide/ (${pyodide})`);

    await s.click(".ace_content");
    await s.waitForTimeout(1000);
    const ladetext = await s.evaluate(() => document.querySelector(".eidl-ladetext")?.textContent || "");
    sagt(pyodide > 0 && /geladen/.test(ladetext),
      `${name}: der Klick in den Editor laedt Pyodide (${pyodide} Anfragen), im Terminal: „${ladetext}“`);

    await setze(s, FALSCH);
    await s.click('[data-role="run"]');
    const rueck = await s.waitForSelector(".eidl-terminal-rueckmeldung", { timeout: 180000 }).catch(() => null);
    const r1 = rueck && await rueck.evaluate((e) => {
      const r = e.getBoundingClientRect();
      return { text: e.textContent, imBild: r.top >= 0 && r.bottom <= innerHeight };
    });
    sagt(Boolean(r1 && r1.imBild && /zahlen/.test(r1.text)),
      `${name}: nach einem falschen Lauf steht der Grund unter der Ausgabe und im Bild`
      + (r1 ? ` („${r1.text.slice(0, 70)}“)` : " -- nicht gefunden"));

    await setze(s, RICHTIG);
    await s.click('[data-role="run"]');
    await s.waitForSelector("#bestanden-0", { timeout: 60000 }).catch(() => {});
    await s.waitForTimeout(2500);
    const r2 = await s.evaluate(() => {
      const g = document.querySelector("#bestanden-0");
      const r = g?.getBoundingClientRect();
      return { imBild: Boolean(r && r.top >= 0 && r.top < innerHeight),
               knopf: document.querySelector(".eidl-weiter button")?.textContent || "" };
    });
    sagt(r2.imBild && r2.knopf === "Weiter zu 1.2 →",
      `${name}: nach dem Bestehen ist „Geschafft“ im Bild, darunter „${r2.knopf}“`);

    if (r2.knopf) {
      await s.click(".eidl-weiter button");
      await s.waitForTimeout(1500);
      const fokus = await s.evaluate(() => document.activeElement?.id || "");
      sagt(fokus === "aufgabe-1-2", `${name}: der Knopf fuehrt zu 1.2, Fokus auf ${fokus || "nichts"}`);
    }
    await kontext.close();
  }

  // 6. Ein Link auf eine spaetere Aufgabe (27.11.2026): `#aufgabe-1-5` zeigt 1.5 lesbar, mit dem
  // Hinweis, dass sie noch gesperrt ist; 1.2 bis 1.4 bleiben verborgen. Der Knopf fuehrt zu 1.1
  // zurueck und nimmt die Vorschau weg. Vorher stand 1.5 mit `display: none` da.
  {
    const kontext = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true });
    const s = await kontext.newPage();
    await s.goto(`${BASE}/eidl/kapitel/EiDL_1_Tensoren/#aufgabe-1-5`);
    await s.waitForSelector(".eidl-vorschau", { timeout: 60000 }).catch(() => {});
    await s.waitForTimeout(1500);
    const v = await s.evaluate(() => {
      const sichtbar = (id) => Boolean(document.getElementById(id)?.offsetParent);
      const r = document.getElementById("aufgabe-1-5")?.getBoundingClientRect();
      return { s4: sichtbar("step-text-4"), s2: sichtbar("step-text-2"),
               hinweis: document.querySelector(".eidl-vorschau p")?.textContent || "",
               imBild: Boolean(r && r.top >= 0 && r.top < innerHeight) };
    });
    sagt(v.s4 && !v.s2 && /gesperrt/.test(v.hinweis) && v.imBild,
      `Link auf 1.5: lesbar und im Bild, 1.3 verborgen, Hinweis „${v.hinweis.slice(0, 60)}…“`);
    await s.click(".eidl-vorschau button").catch(() => {});
    await s.waitForTimeout(1000);
    const weg = await s.evaluate(() => !document.querySelector(".eidl-vorschau") && !location.hash);
    sagt(weg, "„Zur Aufgabe 1.1“ nimmt die Vorschau und den Anker weg");
    await kontext.close();
  }
  await browser.close();
  console.log(ok ? "Bestanden." : "NICHT bestanden.");
  process.exit(ok ? 0 : 1);
})();
