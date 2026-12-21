// Vergleichsbilder aller fuenf Seiten in beiden Schemata.
//
//   node eidl/e2e/bilder.js <BASE_URL> <ZIELORDNER>
//
// Warum es das gibt (18.11.2026): „ohne Aenderung an der Optik" ist eine Behauptung, solange
// niemand hinsieht. Die elf Proben messen Farben, Schriften, Flaechen und Adressen -- aber dass
// eine geloeschte CSS-Regel kein Bauteil verschiebt, sieht nur ein Bild. Vor jedem Eingriff in
// das Blatt wird einmal aufgenommen, nachher noch einmal, und `vergleiche_bilder.py` zaehlt die
// Pixel, die sich unterscheiden.
//
// Feste Groesse, feste Wartezeiten, `animations: "disabled"`: ein Vergleich ist nur so gut wie
// seine Wiederholbarkeit. Die Aufklappboxen werden geoeffnet, damit auch ihre Innereien im Bild
// stehen; der Editor bekommt KEINEN Code, weil ein Cursor blinkt.
const {chromium} = require("playwright");
const fs = require("fs");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const ZIEL = process.argv[3] || "/tmp/eidl_bilder";

// Die vierte Spalte ist eine ERWARTUNG und kein Luxus (19.11.2026). Bis dahin stand hier nur
// „warte, bis irgendein Text da ist" -- und genau das hat sich gerächt: die Aufnahme „kurs"
// zeigte seit ihrem ersten Lauf die **Willkommen-Seite**. Diese sechs Seiten werden in EINEM
// Kontext besucht, das Verzeichnis kommt vor der Kursseite, also war beim Aufruf von
// `?page=EiDL_0_Vektoren` schon eine Seite gemerkt, und die Abfrage wurde ignoriert (behoben in
// `book/store.js`: die Adresse gewinnt). Jedes „0 abweichende Pixel" war richtig für die Bilder,
// die aufgenommen wurden -- und unter ihnen war keine Aufgabenseite.
//
// Eine Bildersammlung, die nur sich selbst mit sich selbst vergleicht, kann sich ewig
// zustimmen. Darum sagt jede Zeile jetzt, was auf dem Bild zu sehen sein MUSS, und das Skript
// bricht ab, wenn es nicht da ist.
const SEITEN = [
  ["start", "/", null, "EiDL interaktiv"],
  ["ueber", "/ueber/", null, "Über EiDL interaktiv"],
  ["impressum", "/impressum/", null, "Impressum"],
  ["datenschutz", "/datenschutz/", null, "Datenschutz"],
  ["verzeichnis", "/eidl/#toc", () => (document.querySelector(".toc-ol")?.textContent || "").length > 20,
    "Inhaltsverzeichnis"],
  ["kurs", "/eidl/?page=EiDL_0_Vektoren", () => (document.querySelector("#step-text-0")?.textContent || "").length > 100,
    "Vektoren"],
];

(async () => {
  fs.mkdirSync(ZIEL, {recursive: true});
  const browser = await chromium.launch();
  let n = 0;
  for (const schema of ["light", "dark"]) {
    const ctx = await browser.newContext({
      colorScheme: schema,
      viewport: {width: 1280, height: 900},
      deviceScaleFactor: 1,
      reducedMotion: "reduce",
    });
    const page = await ctx.newPage();
    for (const [name, pfad, bereit, erwartet] of SEITEN) {
      await page.goto(BASE + pfad, {waitUntil: "load"});
      if (bereit) await page.waitForFunction(bereit, {timeout: 60000}).catch(() => {});
      await page.waitForTimeout(bereit ? 4000 : 1200);
      if (name === "kurs") {
        for (const t of ["Anforderungen", "Rückmeldung", "Hinweise"]) {
          await page.locator(`text=${t}`).first().click({timeout: 2000}).catch(() => {});
          await page.waitForTimeout(250);
        }
        await page.waitForTimeout(1200);
      }
      // Steht auf der Seite, was dort stehen soll? Gesucht wird in der ersten Überschrift der
      // Seite -- bei den statischen das `h1`, bei der App die Überschrift der Textspalte bzw.
      // des Verzeichnisses. Stimmt sie nicht, ist das Bild wertlos, und ein wertloses Bild in
      // einem Vergleich ist schlimmer als keines.
      // ALLE Ueberschriften der Ebene 1, nicht die erste: das Inhaltsverzeichnis traegt oben
      // den Namen der Seite und darunter erst „Inhaltsverzeichnis".
      const gesehen = await page.evaluate(() =>
        [...document.querySelectorAll("h1")].map((h) => h.textContent.trim()).join(" | "));
      if (erwartet && !gesehen.includes(erwartet)) {
        console.error(`bilder.js: auf "${name}" (${pfad}) steht "${gesehen}", erwartet war`
          + ` "${erwartet}". Das Bild waere eine Aussage ueber die falsche Seite.`);
        process.exit(1);
      }
      const datei = `${ZIEL}/${name}_${schema}.png`;
      await page.screenshot({path: datei, fullPage: true, animations: "disabled"});
      n++;
      console.log(`${datei}`);
    }
    await ctx.close();
  }
  await browser.close();
  console.log(`\n${n} Bilder in ${ZIEL}`);
})();
