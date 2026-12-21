// End-to-End-Test der gebauten App in Chromium: Seite öffnen, Lösungen in den Editor tippen, „Run“ klicken,
// prüfen, dass der Step besteht (nächster Step erscheint) bzw. eine falsche Lösung eine Rückmeldung bekommt.
// Protokolliert alle Requests an fremde Hosts.
//   node eidl/e2e/e2e_browser.js [BASE_URL] [SCREENSHOT_DIR]
// Die Aufgabendaten liegen seit dem 13.11.2026 als Tensor im Namensraum: kein torch.tensor(...) mehr.
// playwright ist keine Abhängigkeit dieses Repos: entweder `npm i playwright` in einem Ordner neben dem
// Repo und NODE_PATH darauf zeigen, oder vorher global installieren. Die Browser liegen in ~/.cache/ms-playwright.
//
// Das hat am 16.11.2026 einmal zugeschlagen, und zwar ohne dass hier etwas geändert worden wäre: der
// Cache ist *geteilt*, und playwright räumt beim Installieren alte Browser-Revisionen weg. Ein
// Schwesterprojekt zog auf playwright 1.65.1 (Revision 1255) und nahm damit die 1243 mit, die das
// playwright 1.63.0 hinter NODE_PATH erwartete -- alle sechs Proben starteten danach mit
// „Executable doesn't exist at .../chromium_headless_shell-1243" und null Haken. Die Proben liefen
// eine Stunde vorher noch. Zwei Auswege: NODE_PATH auf eine playwright-Fassung zeigen lassen, deren
// Revision im Cache liegt (so ist es an diesem Tag gemacht worden), oder `npx playwright install
// chromium-headless-shell` für die erwartete Fassung. Dauerhaft wäre playwright hier eine gepinnte
// devDependency samt eigenem Browser-Pfad -- dann hängt die Abnahme nicht an einem Cache, den
// andere Projekte mitbenutzen.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const SHOTS = process.argv[3] || ".";
const MELDUNG = /Shape|erwartet|fehlt|weicht|knapp daneben|stimmt noch nicht/;

const FAELLE = [
  // [Seite, Code, Text, der danach erscheinen muss (Titel des nächsten Steps) | null bei erwartetem
  //  Misserfolg, optional: Muster, das die Graderantwort treffen muss (Vorgabe: MELDUNG unten)]
  // Seit dem Grader-Durchgang 002 (19.11.2026) nennt eine Wertabweichung keinen Erwartungswert
  // mehr; sie sagt "weicht ab", "knapp daneben" oder "stimmt noch nicht". Das alte "erwartet"
  // steht nur noch bei einer falschen Form.
  ["Willkommen", "import torch\n\nx = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)\ny = (x ** 2).sum()\ny.backward()\nprint(x.grad)",
   "ist der Gradient von"],
  ["EiDL_8_Representation_Learning",
   "torch.manual_seed(0)\nencode, decode = torch.nn.Linear(6, 2), torch.nn.Linear(2, 6)\nXt = torch.tensor(X)\n" +
   "verlust = lambda: torch.nn.MSELoss()(decode(encode(Xt)), Xt)\nloss_start = verlust().item()\n" +
   "opt = torch.optim.Adam(list(encode.parameters()) + list(decode.parameters()), lr=0.1)\nfor epoch in range(25):\n" +
   "    opt.zero_grad()\n    l = verlust()\n    l.backward()\n    opt.step()\nloss_ende = verlust().item()\nz_shape = tuple(encode(Xt).shape)",
   "Wohin gehört das Rauschen?"],
  ["EiDL_0_Vektoren", "def hadamard(v, w):\n    return v * w\nresult = hadamard(v, w)",
   "Über welche Achse wird summiert?"],
  ["EiDL_0_Vektoren", "result = (v * w).sum(dim=1)", null],
  ["EiDL_0_Vektoren", "result = (v * w).sum(dim=0)", "Stehen zwei Vektoren senkrecht?"],
  // 0.3 prüft eine Funktion, die der Grader selbst aufruft: geratene Konstanten müssen durchfallen.
  ["EiDL_0_Vektoren", "a = True\nb = False", null],
  ["EiDL_0_Vektoren", "def is_orthogonal(v, w):\n    return abs(torch.dot(v, w).item()) < 1e-6",
   "Ein senkrechter Vektor ohne Rechnung"],
  // Welt 5 nach Entscheidung 3: der Grader wertet die Funktion an eigenen Stellen aus. 5.4 ist der
  // vierte Step seiner Seite, also muessen 5.1 bis 5.3 davor geloest werden.
  ["EiDL_5_Aktivierungen_Netze_von_Hand",
   "relu = lambda x: torch.maximum(x, torch.tensor(0.0))\n" +
   "tanh = lambda x: (torch.exp(2 * x) - 1) / (torch.exp(2 * x) + 1)\n" +
   "silu = lambda x: x * torch.sigmoid(x)\nleaky = lambda x: torch.where(x > 0, x, 0.01 * x)",
   "Der Betrag aus zwei ReLUs"],
  ["EiDL_5_Aktivierungen_Netze_von_Hand", "betrag = lambda x: torch.relu(x) + torch.relu(-x)",
   "XOR mit zwei Schichten"],
  ["EiDL_5_Aktivierungen_Netze_von_Hand",
   "def xor_netz(X):\n    W1 = torch.tensor([[1.0, -1.0], [1.0, -1.0]])\n" +
   "    b1 = torch.tensor([-0.5, 1.5])\n    H = (X @ W1 + b1 > 0).float()\n" +
   "    return (H @ torch.tensor([1.0, 1.0]) - 1.5 > 0).float()",
   "x² aus fünf ReLUs"],
  // Die Abkuerzung, die bis zum 13.11.2026 bestand und die der Hinweis selbst eingestand.
  ["EiDL_5_Aktivierungen_Netze_von_Hand", "Q = lambda x: x ** 2", null, /Stützstelle|linear weiterläuft/],
  ["EiDL_5_Aktivierungen_Netze_von_Hand",
   "def Q(x):\n    k = torch.arange(-2, 3).float()\n" +
   "    return -5 * x - 6 + 2 * torch.relu(x.unsqueeze(1) - k).sum(dim=1)",
   "Ein Produkt aus Quadraten"],
  // Die Lücke aus dem Gerüst (27.11.2026): früher ein TypeError über 'ellipsis', jetzt nennt
  // die Meldung die Zeile, in der noch etwas fehlt (`_luecken` in core/eidl_steps.py).
  ["EiDL_5_Aktivierungen_Netze_von_Hand", "def produkt(x, y):\n    return ((x + y) ** 2 - ...) / 4", null,
   /in Zeile 2 noch/],
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  // „Eigen“ ist der Host, gegen den der Lauf geht -- sonst meldet ein Lauf gegen die Live-Seite
  // deren eigene Adressen als fremd, und die Zeile prüft nichts mehr (13.11.2026 gemessen).
  const eigen = new Set(["127.0.0.1", "localhost", new URL(BASE).hostname]);
  const fremd = new Set();
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (!eigen.has(u.hostname) && u.protocol.startsWith("http")) fremd.add(u.origin + u.pathname);
  });
  const konsolenFehler = [];
  page.on("console", (m) => { if (m.type() === "error") konsolenFehler.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => konsolenFehler.push("pageerror: " + e.message.slice(0, 200)));

  const t0 = Date.now();
  await page.goto(`${BASE}/eidl/?page=${FAELLE[0][0]}`);
  await page.waitForSelector("#editor", { timeout: 60000 });
  console.log(`Seite geladen nach ${((Date.now() - t0) / 1000).toFixed(1)} s; crossOriginIsolated=${await page.evaluate(() => crossOriginIsolated)}`);

  let ok = true;
  let aktuelleSeite = FAELLE[0][0];
  for (const [seite, code, erwartet, muster] of FAELLE) {
    if (seite !== aktuelleSeite) {
      // Gespeicherter Fortschritt (localforage) hat Vorrang vor ?page= – daher frischer Speicher pro Seite
      await page.evaluate(async () => {
        indexedDB.databases && (await indexedDB.databases()).forEach((d) => indexedDB.deleteDatabase(d.name));
        localStorage.clear();
      });
      await page.goto(`${BASE}/eidl/?page=${seite}`);
      await page.waitForSelector("#editor", { timeout: 60000 });
      aktuelleSeite = seite;
    }
    await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
    // Vor dem Lauf den Text der Graderantwort merken, nicht ihre Anzahl: futurecoder ERSETZT den
    // Text im selben `.assistant-messages-message`. Eine zweite Gegenprobe auf demselben Step las
    // sonst die Antwort der ersten (13.11.2026 gemessen, erst zu früh gelesen, dann auf eine
    // Anzahl gewartet, die sich nie ändert).
    const vorher = (await page.locator(".assistant-messages-message").allInnerTexts()).join("|");
    const t1 = Date.now();
    await page.locator('[data-role="run"]').click();
    if (erwartet) {
      try {
        await page.getByText(erwartet).first().waitFor({ timeout: 180000 });
        console.log(`✓ bestanden nach ${((Date.now() - t1) / 1000).toFixed(1)} s → „${erwartet}“`);
      } catch (e) {
        ok = false;
        console.log(`✗ „${erwartet}“ erschien nicht`);
      }
    } else {
      // Nur die Rückmeldung des Graders zählt, nicht die ganze Seite: seit die Aufgabentexte
      // Wörter wie „Shape“ selbst enthalten (Welt 0, 12.11.2026), bestand eine seitenweite Suche
      // auch dann, wenn der Grader gar nichts gesagt hat. Die Meldungen stehen in
      // `.assistant-messages-message` (frontend/src/App.js, SectionMessages).
      const alle = page.locator(".assistant-messages-message");
      try {
        await page.waitForFunction(
          (alt) => {
            const t = [...document.querySelectorAll(".assistant-messages-message")]
              .map((e) => e.innerText).join("|");
            return t && t !== alt;
          }, vorher, { timeout: 180000 });
        const neueste = await alle.nth(await alle.count() - 1).innerText();
        const treffer = (muster || MELDUNG).test(neueste);
        if (!treffer) ok = false;
        console.log(`${treffer ? "✓" : "✗"} falsche Lösung ${treffer ? "abgelehnt" : "ohne passende Antwort"}: `
                    + `„${neueste.replace(/\s+/g, " ").slice(0, 86)}“`);
      } catch (e) {
        ok = false;
        console.log("✗ keine neue Rückmeldung zur falschen Lösung");
      }
    }
  }
  await page.screenshot({ path: `${SHOTS}/eidl_e2e.png`, fullPage: false });
  for (const pfad of ["/impressum/", "/datenschutz/", "/"]) {
    const r = await page.goto(`${BASE}${pfad}`);
    const titel = await page.locator("h1").first().innerText().catch(() => "");
    console.log(`${r.status() === 200 && titel ? "✓" : "✗"} ${pfad} → ${r.status()} „${titel}“`);
    if (r.status() !== 200 || !titel) ok = false;
  }
  const kekse = await page.context().cookies();
  console.log("Cookies:", kekse.length ? kekse.map((c) => c.name) : "keine");
  if (kekse.length) ok = false;
  if (konsolenFehler.length) ok = false;
  console.log("Fremde Hosts:", fremd.size ? [...fremd] : "keine");
  console.log("Konsolenfehler:", konsolenFehler.length ? konsolenFehler.slice(0, 5) : "keine");
  await browser.close();
  process.exit(ok ? 0 : 1);
})();
