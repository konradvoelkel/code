// Der Editor und der Zustand der App: Tippen kommt an, ein Wert von aussen kommt an.
//   node eidl/e2e/editor.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT (Verschlankung Stufe 3, Punkt 2, 19.11.2026). `react-ace` ist durch
// `frontend/src/AceFeld.jsx` ersetzt, und genau die zwei Wege, die die Huelle vorher erledigte,
// baut der Ersatz selbst nach: (1) eine Aenderung im Editor wird zu `editorContent` im Zustand,
// (2) ein neuer `editorContent` von aussen -- `bookSetState("editorContent", …)`, wie es der
// Kopierknopf und der Schrittwechsel tun -- wird zum Inhalt des Editors, OHNE dass der Editor das
// als eigene Aenderung zurueckmeldet. Die uebrigen Proben setzen den Inhalt ueber
// `env.editor.setValue` und sehen Weg (2) nie. Den Kopierknopf selbst gibt es in diesem Kurs
// nicht: `core/markdown_extensions.py` setzt ihn nur an bestimmte Bloecke, und kein Aufgabentext
// hat einen (nachgesehen im gerenderten Willkommenstext: ein `<pre>`, kein Knopf). Darum kommt
// der Wert hier ueber den Zustand selbst, so wie der Knopf ihn schicken wuerde.
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=taub      der Editor wird vor dem Tippen schreibgeschuetzt  -> Punkt 1 rot
//   EIDL_GEGENPROBE=einbahn   der Wert geht an einen falschen Pfad im Zustand       -> Punkt 2 rot
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();
  const kontext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await kontext.route(/pyodide|python_core\.tar|\.whl$/, (r) => r.abort());
  const page = await kontext.newPage();
  await page.goto(`${BASE}/eidl/`, { waitUntil: "load" });
  await page.waitForSelector("#editor .ace_content", { timeout: 60000 });
  await page.waitForTimeout(500);

  const zustand = () => page.evaluate(() => window.reduxStore.getState().book.editorContent);
  const imEditor = () => page.evaluate(() => document.querySelector("#editor").env.editor.getValue());

  // ---------- 1: echtes Tippen kommt im Zustand an ----------
  await page.evaluate(() => document.querySelector("#editor").env.editor.setValue("", 1));
  if (GEGENPROBE === "taub") {
    await page.evaluate(() => document.querySelector("#editor").env.editor.setReadOnly(true));
  }
  await page.click("#editor .ace_content");
  await page.keyboard.type("x = 41\nprint(x + 1)");
  await page.waitForTimeout(400);
  const getippt = await zustand();
  sagt(getippt === "x = 41\nprint(x + 1)" && (await imEditor()) === getippt,
    `getippter Code steht im Editor und im Zustand (${JSON.stringify(getippt)})`);

  // ---------- 2: ein Wert von aussen setzt den Editor ----------
  const vonAussen = "import torch\n# von aussen gesetzt\ny = torch.tensor([1.0, 2.0])";
  await page.evaluate(([pfad, wert]) => window.reduxStore.dispatch({type: "book_SET_STATE", path: pfad, value: wert}),
    [GEGENPROBE === "einbahn" ? "editorKontent" : "editorContent", vonAussen]);
  await page.waitForTimeout(500);
  const nachKopie = await imEditor();
  const zustandNachKopie = await zustand();
  sagt(nachKopie === vonAussen && zustandNachKopie === vonAussen,
    `ein Wert von aussen (wie vom Kopierknopf) steht danach im Editor, und Editor und Zustand stimmen ueberein`);

  // ---------- 3: Rueckgaengig nach Tippen ----------
  await page.click("#editor .ace_content");
  await page.keyboard.press("Control+End");
  await page.keyboard.type("\n# Zusatz");
  await page.waitForTimeout(200);
  const mitZusatz = await imEditor();
  for (let i = 0; i < 12 && (await imEditor()).includes("# Zusatz"); i++) {
    await page.keyboard.press("Control+z");
  }
  await page.waitForTimeout(300);
  const nachUndo = await imEditor();
  sagt(mitZusatz.includes("# Zusatz") && !nachUndo.includes("# Zusatz") && (await zustand()) === nachUndo,
    `Rueckgaengig nimmt das Getippte zurueck, und der Zustand folgt`);

  // ---------- 4: keine Fehler in der Konsole ----------
  const fehler = [];
  // „Failed to fetch" stammt von dieser Probe selbst: sie weist Pyodide ab, damit sie schnell ist.
  page.on("pageerror", (e) => { if (!/Failed to fetch/.test(String(e))) fehler.push(String(e)); });
  await page.reload({ waitUntil: "load" });
  await page.waitForSelector("#editor .ace_content", { timeout: 60000 });
  await page.waitForTimeout(800);
  sagt(fehler.length === 0, `kein Seitenfehler beim Laden${fehler.length ? ` -- ${fehler[0]}` : ""}`);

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
