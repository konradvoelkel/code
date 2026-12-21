// Die sieben Lint-Meldungen im Browser, in echtem Pyodide, auf Deutsch.
//   node eidl/e2e/lint_meldungen.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Warum es diese Probe gibt (Abhängigkeitsabbau §K, 16.11.2026): `pyflakes` ist von 2.3.1 auf
// 4.1.0 gehoben worden, und das Paket liegt im ausgelieferten `python_core.tar` -- es laeuft bei
// jeder Abgabe. Abgenommen wurde der Sprung mit 162 Meldungen des Korpus und 29 Faellen ueber alle
// sieben Meldungsarten, byteweise gleich in beiden Fassungen. **Das alles lief in CPython.** Keine
// dieser Messungen hat pyflakes 4.1.0 je in Pyodide eine Meldung erzeugen sehen, und die
// Uebersetzungen aus `translations/ui_de.json` kamen darin auch nicht vor. Genau das misst diese
// Probe, und zwar gegen die ausgelieferte Seite.
//
// Zwei Dinge, die man wissen muss, um sie zu lesen:
//
// 1. `lint()` laeuft nur, wenn der Schritt **nicht** besteht (`core/text.py:497`: nach
//    `if result["passed"]` kommt ein `return`). Jede Probe muss also absichtlich falschen Code
//    abschicken. Das ist keine Schwaeche der Probe, sondern das Verhalten: wer besteht, bekommt
//    keine Stilhinweise.
// 2. `lint()` haengt das Modul in eine Funktion, damit pyflakes globale Namen als lokale sieht
//    (`core/linting.py`). Darum meldet schon ein `result = ...` eine unbenutzte Variable -- und
//    darum endet der Fall ohne Meldung mit `print(...)` statt mit einer Zuweisung.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const SEITE = "EiDL_0_Vektoren";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

// Je Fall: Code, der den Schritt nicht besteht, und der Textbaustein, der in der Meldung stehen
// muss. Gesucht wird ohne Backticks, weil Markdown sie zu <code> macht.
const FAELLE = [
  ["UnusedImport", "import random\nresult = v + w\n", "Unbenutzter Import"],
  ["UnusedVariable", "unbenutzt = 1\nresult = v + w\n", "Unbenutzte Variable"],
  ["IsLiteral", "x = 'a'\nprint('aa' is x * 2)\nresult = v + w\n", "-Vergleich mit einem Literal"],
  ["MultiValueRepeatedKeyLiteral", "print({'k': 1, 'k': 2})\nresult = v + w\n",
   "mehrfach mit verschiedenen Werten"],
  ["RedefinedWhileUnused", "def g():\n    return 1\n\n\ndef g():\n    return 2\n\n\nresult = g()\n",
   "neu belegt, ohne es benutzt zu haben"],
  ["ImportShadowedByLoopVar", "import pd\nfor pd in [1]:\n    print(pd)\nresult = v + w\n",
   "von einer Schleifenvariablen verdeckt"],
  ["ImportStarNotPermitted", "def f():\n    from modul import *\nresult = v + w\n", "Import mit"],
];

// Der Gegenfall: faellt durch, erzeugt aber keine Lint-Meldung. Ohne ihn wuesste man nicht, ob die
// Probe die Meldungen findet oder nur den Abschnitt, der immer da ist.
const OHNE_MELDUNG = "def hadamard(v, w):\n    return v + w\n\n\nprint(hadamard(v, w))\n";

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const konsole = [];
  page.on("console", (m) => m.type() === "error" && konsole.push(m.text()));
  // Diese Probe schickt absichtlich Code mit Importen ab, die es im Tar nicht gibt
  // (`import random`, `import pd`, `from modul import *`) -- sonst gaebe es keinen unbenutzten
  // Import und keine verdeckende Schleifenvariable zu melden. `pyodide_worker_runner` versucht
  // daraufhin `micropip` nachzuladen und scheitert. Das ist nicht der Fehlerfall dieser Probe,
  // sondern das Verhalten, das jede Studierende sieht, die ein fremdes Modul importiert -- also
  // wird hier nicht „keine Konsolenfehler" verlangt, sondern dass **nur** diese auftreten und
  // dass dabei **kein fremder Host** angesprochen wird. Letzteres ist die Zusage, die zaehlt.
  const ERWARTETE_FEHLER =
    /(micropip|packaging|Failed to fetch|No module named 'micropip'|install_imports|pyodide_worker_runner)/;
  const eigen = new Set(["127.0.0.1", "localhost", new URL(BASE).hostname]);
  const fremd = new Set();
  const micropip_versuche = new Set();
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (!u.protocol.startsWith("http")) return;
    if (!eigen.has(u.hostname)) fremd.add(u.hostname);
    if (/micropip|packaging/.test(u.pathname)) micropip_versuche.add(u.href);
  });

  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 90000 });

  const rueckmeldung = async () =>
    (await page.locator(".assistant-lint-message, .assistant-messages-message").allInnerTexts()).join("|");

  const laufen = async (code) => {
    const vorher = await rueckmeldung();
    await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
    await page.locator('[data-role="run"]').click();
    // Warten, bis sich die Rueckmeldung geaendert hat -- kein fester Schlaf.
    await page
      .waitForFunction(
        (v) =>
          [...document.querySelectorAll(".assistant-lint-message, .assistant-messages-message")]
            .map((e) => e.innerText)
            .join("|") !== v,
        vorher,
        { timeout: 90000 }
      )
      .catch(() => {});
    return (await page.locator(".assistant-lint-message").allInnerTexts()).join("\n");
  };

  for (const [art, code, baustein] of FAELLE) {
    const text = await laufen(code);
    sagt(text.includes(baustein), `${art}: Meldung enthaelt „${baustein}"`);
  }

  const leer = await laufen(OHNE_MELDUNG);
  sagt(leer.trim() === "", `Gegenprobe: Code ohne Lint-Befund gibt keine Meldung (bekam: „${leer.slice(0, 60)}")`);

  sagt(fremd.size === 0, `kein fremder Host angesprochen (${[...fremd].join(", ") || "keiner"})`);
  const unerwartet = konsole.filter((t) => !ERWARTETE_FEHLER.test(t));
  sagt(unerwartet.length === 0,
       `keine Konsolenfehler ausser den micropip-Versuchen (${konsole.length} insgesamt, ` +
       `${unerwartet.length} unerwartet)`);
  if (unerwartet.length) {
    console.log("--- unerwartete Konsolenfehler, wortwoertlich ---");
    unerwartet.forEach((t, i) => console.log(`[${i}] ${t.slice(0, 300)}`));
  }
  // Und wohin der micropip-Versuch ging: er muss auf der eigenen Adresse landen (es gibt dort kein
  // Rad, also 404), nicht auf einem CDN. Ohne diese Zeile waere „Failed to fetch" nicht zu deuten.
  const auswaerts = [...micropip_versuche].filter((u) => !eigen.has(new URL(u).hostname));
  sagt(auswaerts.length === 0,
       `micropip-Versuche blieben auf der eigenen Adresse (${micropip_versuche.size} Versuche, ` +
       `${auswaerts.length} nach auswaerts)`);
  if (micropip_versuche.size) {
    console.log(`   erster Versuch: ${[...micropip_versuche][0]}`);
  }

  await browser.close();
  console.log(ok ? "lint_meldungen: alles gruen" : "lint_meldungen: FEHLGESCHLAGEN");
  process.exit(ok ? 0 : 1);
})();
