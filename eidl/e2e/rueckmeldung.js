// Was eine Studierende beim Scheitern liest, im Browser, in echtem Pyodide (Grader-Durchgang 002).
//   node eidl/e2e/rueckmeldung.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// WARUM ES DIESE PROBE GIBT. Am 18.11.2026 tippte der Eigentuemer in Aufgabe 0.7 den Wert ab, den
// die Rueckmeldung ihm zeigte, und bekam `proj: [-0.1631 0.0338 -0.0257] ≠ erwartet [-0.1631
// 0.0338 -0.0257]` -- dazu "Unbenutzte Variable `proj`", obwohl genau diese Variable verlangt war
// (Grader-Durchgang 002). Dieses Repository misst Farben, Schriften, Kontraste, Adressen und
// Kopfzeilen mit Gegenproben; fuer den TEXT beim Scheitern gab es keine einzige Probe. Das ist die
// Luecke, aus der beide Befunde kamen (Regel 5).
//
// `tests/test_rueckmeldung.py` misst dasselbe ueber alle Aufgaben, aber in CPython. Diese Probe
// misst es dort, wo es gelesen wird: auf der ausgelieferten Seite, mit dem Tar, das Pyodide
// wirklich laedt, und mit den deutschen Lint-Texten aus `translations/ui_de.json`.
//
// Aufgabe 0.1 (Hadamard-Produkt) statt 0.7: beide gehoeren zu den 24 Aufgaben, deren auf vier
// Stellen gerundeter Wert durchfaellt, und 0.1 ist der erste Schritt seiner Seite -- 0.7 setzte
// sechs geloeste Schritte davor voraus.
//
// Gegenproben (muessen rot sein). Sie faelschen den GELESENEN Text, denn die Python-Seite laesst
// sich von hier aus nicht zuruecksetzen:
//   EIDL_GEGENPROBE=abgetippt       das Wort "abgetippt" aus der Rueckmeldung gestrichen -> Punkt 1 rot
//   EIDL_GEGENPROBE=erwartungswert  "≠ erwartet [<die Werte>]" angehaengt               -> Punkt 2 rot
//   EIDL_GEGENPROBE=lintluege       "Unbenutzte Variable result" unter die Lint-Meldungen -> Punkt 3 rot
//   EIDL_GEGENPROBE=ohneloesung     der Knopf „Lösung zeigen" verschwindet vor dem Klick   -> Punkt 6 rot
//
// Punkt 6 (19.11.2026, seit dem 27.11.2026 im Format „Frage, Geruest, Aufloesung“): zwei Hinweise,
// der letzte nennt die fehlende Zeile (`return v * w`), und die ganze Loesung steht in KEINEM Hinweis -- sie zeigt „Lösung zeigen", das jeder Schritt hat. Der erste
// Entwurf haengte sie zusaetzlich als Hinweis an (sinnlos). Dass die Kette sich
// darauf verlassen darf, misst dieser Punkt: nach dem letzten Hinweis steht der Knopf da, und nach
// „Ja" die Beispielloesung zum Aufdecken.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";
const SEITE = "EiDL_0_Vektoren";
const NAECHSTER = "Über welche Achse wird summiert?";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

// Der abgetippte Fall, ohne abzutippen: dieselben Zahlen, auf vier Stellen gerundet, wie sie
// jemand aus einer gedruckten Zeile uebernehmen wuerde. Gedruckt werden sie auch, damit die Probe
// weiss, welche Zahlen in der Rueckmeldung NICHT stehen duerfen.
const ABGETIPPT = [
  "werte = np.round((v * w).numpy(), 4)",
  "print('WERTE', werte.reshape(-1).tolist())",
  "result = torch.tensor(werte)",
].join("\n");
// Eine falsche Rechnung und daneben eine Hilfsvariable, die niemand liest: die eine soll der Lint
// melden, `result` nicht.
const FALSCH = "hilf = 1\nresult = v + w\n";

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const eigen = new Set(["127.0.0.1", "localhost", new URL(BASE).hostname]);
  const fremd = new Set();
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (u.protocol.startsWith("http") && !eigen.has(u.hostname)) fremd.add(u.hostname);
  });

  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 90000 });

  const alles = async () =>
    (await page.locator(".assistant-lint-message, .assistant-messages-message").allInnerTexts()).join("|");
  const laufen = async (code) => {
    const vorher = await alles();
    await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
    await page.locator('[data-role="run"]').click();
    await page.waitForFunction(
      (v) => [...document.querySelectorAll(".assistant-lint-message, .assistant-messages-message")]
        .map((e) => e.innerText).join("|") !== v,
      vorher, { timeout: 180000 }).catch(() => {});
    await page.waitForTimeout(300);
    return {
      meldung: (await page.locator(".assistant-messages-message").allInnerTexts()).join("\n"),
      lint: await page.locator(".assistant-lint-message").allInnerTexts(),
      terminal: (await page.locator(".terminal").first().textContent().catch(() => "")) || "",
      weiter: await page.getByText(NAECHSTER).first().isVisible().catch(() => false),
    };
  };

  // ---------- 1 und 2: der abgetippte Wert ----------
  const a = await laufen(ABGETIPPT);
  const werteZeile = (a.terminal.match(/WERTE \[([^\]]*)\]/) || [])[1] || "";
  const werte = werteZeile.split(",").map((s) => s.trim()).filter(Boolean);
  let meldungA = a.meldung;
  if (GEGENPROBE === "abgetippt") meldungA = meldungA.replace(/abgetippt\w*/g, "");
  // In der Form, in der die alte Meldung druckte: vier Nachkommastellen.
  if (GEGENPROBE === "erwartungswert") {
    meldungA += ` ≠ erwartet [${werte.map((x) => Number(x).toFixed(4)).join(" ")}]`;
  }

  sagt(!a.weiter && meldungA.includes("abgetippt"),
    `der auf vier Stellen gerundete Wert faellt durch, und die Rueckmeldung sagt, dass er abgetippt`
    + ` aussieht (${werte.length} Werte)`
    + (a.weiter ? " -- er hat BESTANDEN, die Probe misst also nichts" : "")
    + (!meldungA.includes("abgetippt") ? ` -- Meldung: "${meldungA.slice(0, 200)}"` : ""));

  // Kein Erwartungswert, in keiner Schreibweise. Die Werte selbst und dazu jede gewoehnliche
  // Dezimalzahl mit drei oder mehr Stellen -- die Abweichung bei einem knappen Fall steht als
  // `2,7·10⁻⁵` da und faellt nicht darunter.
  // Gesucht in der Form, die im Terminal stand (float32: `-0.1356000006198883`), UND in der, die
  // eine Meldung schreiben wuerde (`-0.1356`) -- die erste allein faende nie etwas.
  const formen = (x) => {
    const kurz = Number(x).toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
    return [x, kurz].flatMap((s) => [s, s.replace(".", ",")]);
  };
  const genannt = werte.filter((x) => Math.abs(Number(x)) >= 1e-3
    && formen(x).some((f) => new RegExp(f.replace(/[.\-]/g, "\\$&") + "(?!\\d)").test(meldungA)));
  const dezimal = meldungA.match(/-?\d+[.,]\d{3,}(?![\d,]*·10)/g) || [];
  sagt(werte.length > 0 && genannt.length === 0 && dezimal.length === 0,
    `die Rueckmeldung nennt keinen Erwartungswert`
    + (werte.length === 0 ? " -- die Werte waren im Terminal nicht zu lesen, Probe wertlos" : "")
    + (genannt.length ? ` -- GENANNT: ${genannt.slice(0, 3).join(", ")}` : "")
    + (dezimal.length ? ` -- ZAHLEN: ${dezimal.slice(0, 3).join(", ")}` : ""));

  // ---------- 3 und 4: die falsche Rechnung und der Lint ----------
  const b = await laufen(FALSCH);
  const lint = [...b.lint];
  if (GEGENPROBE === "lintluege") lint.push("Unbenutzte Variable result");
  const ueberHilf = lint.filter((m) => /Unbenutzte Variable\s+hilf\b/.test(m));
  const ueberResult = lint.filter((m) => /Unbenutzte Variable\s+result\b/.test(m));
  sagt(ueberHilf.length === 1 && ueberResult.length === 0,
    `der Lint meldet die Hilfsvariable und nicht die verlangte Antwort`
    + ` (${lint.length} Lint-Meldung(en))`
    + (ueberHilf.length !== 1 ? ` -- "hilf" ${ueberHilf.length}-mal gemeldet` : "")
    + (ueberResult.length ? " -- \"result\" als unbenutzt beschuldigt" : ""));

  sagt(/weicht|stimmt noch nicht/.test(b.meldung) && !b.meldung.includes("abgetippt"),
    `eine falsche Rechnung bekommt "weicht ab" und heisst nicht abgetippt`
    + ` ("${b.meldung.split("\n")[0].slice(0, 120)}")`);

  // ---------- 6: nach den Hinweisen „Lösung zeigen" ----------
  await page.goto(`${BASE}/eidl/kapitel/${SEITE}/`, { waitUntil: "load" });
  await page.waitForSelector("#editor", { timeout: 90000 });
  await page.waitForTimeout(500);
  // Geklickt wird im Dokument und nicht mit der Maus: im festen Fenster liegt die Leiste der
  // Kursseite ueber dem Knopf, und Playwright verweigert den Klick (das ist der Test, nicht die Seite).
  const klick = (muster) => page.evaluate((q) => {
    const b = [...document.querySelectorAll(".book-text button")].find((x) => new RegExp(q).test(x.textContent.trim()));
    if (b) b.click();
    return !!b;
  }, muster);
  let hinweise = 0;
  while (hinweise < 10 && await klick("^(Hinweis anzeigen|Noch einen Hinweis)$")) {
    hinweise += 1;
    await page.waitForTimeout(250);
  }
  const bereich = () => page.evaluate(() => document.querySelector(".assistant-hints")?.parentElement?.innerText || "");
  const nachHinweisen = await bereich();
  if (GEGENPROBE === "ohneloesung") {
    await page.evaluate(() => [...document.querySelectorAll(".book-text button")]
      .filter((b) => /Lösung zeigen/.test(b.textContent)).forEach((b) => b.remove()));
  }
  const loesungKnopf = await klick("^Lösung zeigen$");
  await page.waitForTimeout(300);
  await klick("^Ja$");
  await page.waitForTimeout(500);
  const nachLoesung = await bereich();
  const zeile = /return v \* w/.test(nachHinweisen);
  const loesungImHinweis = /def hadamard/.test(nachHinweisen);
  sagt(hinweise >= 2 && zeile && !loesungImHinweis && loesungKnopf && /Aufdecken/.test(nachLoesung),
    `${hinweise} Hinweise, der letzte nennt die fehlende Zeile, die ganze Loesung steht in keinem;`
    + ` danach „Lösung zeigen" und die Beispielloesung zum Aufdecken`
    + (!loesungKnopf ? " -- KEIN Knopf „Lösung zeigen“" : "")
    + (loesungImHinweis ? " -- die Loesung steht schon in einem Hinweis" : ""));

  sagt(fremd.size === 0, `kein fremder Host angesprochen (${[...fremd].join(", ") || "keiner"})`);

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
