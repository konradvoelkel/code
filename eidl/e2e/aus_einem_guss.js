// Alle Seiten dieses Angebots tragen dieselbe Handschrift -- gemessen, nicht beteuert.
//   node eidl/e2e/aus_einem_guss.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Warum es diese Probe gibt (18.11.2026): das Angebot bestand aus vier Seiten und hatte **vier**
// Gestaltungssysteme, von denen keines jemand hier entschieden hatte -- sie waren geerbt und
// nie nachgemessen worden:
//
//   * Startseite, Impressum, Datenschutz: Markenfarbton 295 Grad, `system-ui`, 17 px.
//   * Kursseite: Bootstraps Blau (257 Grad, **38 Grad daneben**) und sein Schriftstapel
//     (`-apple-system, BlinkMacSystemFont …`, 16 px). Das Blau war dort die *einzige* bunte
//     Farbe und mit Chroma 0,182 anderthalbmal so gesaettigt wie die Marke.
//   * Inhaltsverzeichnis: das Gruen eines dunklen Bootstrap-Themes (`#00bc8c`, **128 Grad
//     daneben**), `"Helvetica Neue", Helvetica, Arial`, eine eigene Skala von 14 bis 60 px --
//     und als einzige Seite dunkel.
//   * dazu in `.backend .container` ein vierter Schriftstapel mit `Ubuntu` an erster Stelle.
//
// Beides, Farbe und Schrift, ist am 18.11.2026 auf je eine Quelle gezogen worden
// (`frontend/src/css/_marke.scss`). Diese Probe haelt das fest. Sie prueft **nicht**, ob etwas
// schoen ist -- das kann sie nicht --, sondern ob die Seiten **dasselbe System** benutzen. Das
// ist die Frage, die hier dreimal falsch beantwortet war.
//
// === WARUM ES PUNKT 4 UND 5 GIBT (noch am selben Tag) ===
//
// Mit den Punkten 1 bis 3 war diese Probe gruen -- und der Eigentuemer sah mit blossem Auge
// einen leuchtend gruenen Knopf (`btn-success`, #28a745, **148 Grad** von der Marke). Der Grund
// ist der wichtigste Satz dieser Datei:
//
//   **Eine Probe, die eine Seite laedt und misst, sieht nur die Zustaende, die sie erreicht.**
//
// `btn-success` erscheint erst, wenn eine Aufgabe sitzt („Naechste Seite") oder etwas abzusenden
// ist; `@keyframes next-step-flash` blitzt den Bruchteil einer Sekunde; `.mod-kasten` rendert nur
// mit `?mod=1`; `.step-passed-badge` nur nach bestandener Aufgabe. Gemessen im **ausgelieferten
// Stylesheet** waren es 39 fremde Farbwerte, von denen die Punkte 1 bis 3 genau **null** sahen.
//
// Punkt 4 liest darum das Stylesheet statt das Dokument, und Punkt 5 instanziiert die
// Bootstrap-Klassen, die das Buendel ueberhaupt ausgibt, und misst sie einzeln. Beides braucht
// keinen Zustand und keine Navigation.
//
// Punkt 7 misst etwas anderes als alle uebrigen: **Helligkeit statt Farbton.** Der dunkle
// Codeblock im Aufgabentext hatte Chroma 0,016 und galt den Punkten 1 und 4 damit als *neutral*
// -- ein schwarzer Kasten in einer weissen Spalte ist kein fremder Farbton, faellt aber mehr auf
// als jeder. Punkt 7 verlangt darum, dass in der Textspalte keine Flaeche vom Grund der Seite
// abfaellt. Editor und Terminal duerfen es: sie liegen nicht darin.
//
// Er ist am 18.11.2026 ein zweites Mal geschrieben worden, nachdem seine erste Fassung einen
// Mangel uebersah, den das Auge auf der ersten Aufnahme fand -- siehe die Begruendung bei der
// Funktion selbst. Kurz: er lief nur im hellen Schema, suchte nur *dunkle* Flaechen und
// verschluckte Flaechen unter 8 px Hoehe. Alle drei waren noetig, um den Balken zu verstecken.
//
// Die Farbumrechnung wird aus `barrierefreiheit.js` herausgeschnitten statt hier noch einmal
// geschrieben: eine zweite Fassung waere eine zweite Fehlerquelle, und genau daran ist am selben
// Tag ein Wegwerf-Skript gescheitert (es las `oklch()` als RGB).
//
// Gegenproben (muessen rot sein):
//   EIDL_GEGENPROBE=fremdfarbe   ein Absatz in einem fremden Farbton    -> Punkt 1 wird rot
//   EIDL_GEGENPROBE=fremdschrift ein Absatz in einer fremden Schrift    -> Punkt 2 wird rot
//   EIDL_GEGENPROBE=anzeigeueberall die Anzeigeschrift auch im Fliesstext -> Punkt 2 wird rot
//   EIDL_GEGENPROBE=fremdregel   eine Regel mit fremder Farbe im Blatt  -> Punkt 4 wird rot
//   EIDL_GEGENPROBE=fremdknopf   `btn-info` als benutzte Klasse         -> Punkt 5 wird rot
//   EIDL_GEGENPROBE=blass        `text-light` als benutzte Klasse       -> Punkt 6 wird rot
//   EIDL_GEGENPROBE=dunkelkasten ein dunkler Kasten im Aufgabentext      -> Punkt 7 wird rot
//   EIDL_GEGENPROBE=hellbalken   ein fast weisser Balken im Aufgabentext -> Punkt 7 wird rot
//   EIDL_GEGENPROBE=helllinie    eine fast weisse Linie im Aufgabentext  -> Punkt 7 wird rot
//                                (beide nur im dunklen Schema -- genau darum misst er beide;
//                                 und zwei, weil Flaeche und Rand zwei Messwege sind)
//   EIDL_GEGENPROBE=schriftadresse die woff2 antwortet 404               -> Punkt 8 wird rot
//   EIDL_GEGENPROBE=ohneviewport der viewport-Meta wird herausgeschnitten -> Punkt 9 wird rot
//                                (der Zustand von vor dem 19.11.2026: Layout-Viewport 980 px)
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const GEGENPROBE = process.env.EIDL_GEGENPROBE || "";

// Der Markenton. Steht hier als Zahl und nicht als Variable, damit die Probe auch dann noch
// etwas behauptet, wenn jemand das Token verstellt -- sie soll ja gerade das merken.
const MARKENTON = 295.1;
const TOLERANZ = 12;        // Grad. Genug fuer Rundung und Farbmischung, zu wenig fuer ein
                            // fremdes System: Bootstraps Blau lag 38 Grad daneben, das Gruen 128.

// Die benannten Ausnahmen von Punkt 4. Ein Selektor, der eines dieser Stuecke enthaelt, zaehlt
// nicht als Befund, sondern wird gezaehlt und berichtet. Die Obergrenze ist der heutige Stand:
// sie darf fallen, nicht steigen. Steigt sie, ist ein neues fremdes System dazugekommen.
// Die Ausnahmen sind **ganze fremde Dateien**, erkennbar an ihrem Wurzelselektor, und nicht
// einzelne Regeln: `pygments.css` und `github-markdown.css` liegen als fremde Blaetter in
// `frontend/src/css/` und werden mitgebuendelt. Eigene Regeln unter denselben Selektoren tragen
// Token (`var(--marke)`) und keine Literale, koennen hier also gar nicht auftauchen -- die
// Grenze ist darum scharf. Dass aus diesen Blaettern nichts auf den Schirm kommt, sagt Punkt 1
// (das gerenderte Dokument); Punkt 4 sagt, dass in **unserem** CSS nichts Fremdes liegt.
// **Keine Ausnahmen mehr.** Es waren einmal drei, und alle drei sind am 18.11.2026 gefallen:
//   * `.output-prediction` -- das Bauteil ist weg (0 von 126 Schritten erreichbar),
//   * `.codehilite` -- Monokai ist durch eine Palette aus den vier entschiedenen Toenen ersetzt,
//   * `.markdown-body` -- GitHubs Syntaxpalette war **unbenutzt** (dreifach nachgewiesen: nicht
//     in `pages.json`, nicht im Buendel, nicht vom Markdown-Renderer erzeugt) und ist geloescht.
//
// Die dritte hat dabei etwas Unbequemes gezeigt. Sie hiess „ganzes fremdes Blatt" und ruhte auf
// der Annahme, ein mitgeliefertes Blatt sei unveraendert. `github-markdown.css` war es nicht:
// der Upstream hatte darin `.markdown-body pre` auf `rgb(39, 40, 34)` gesetzt, Monokais dunkle
// Flaeche. **Eine Ausnahme ist nur so gut wie die Annahme, auf der sie steht.**
//
// **Seit dem 27.11.2026 wieder eine, und eng:** `.ace-monokai`. Monokai im Editor ist entschieden
// (siehe oben und `pygments.css`), und `main.scss` hebt drei seiner Farben auf den AA-Kontrast
// (barrierefreiheit.js). Zwei davon sind bunt: #95917b (Kommentare) und #fa4e8c (Schluessel-
// woerter); die dritte, #999a94 fuer die Zeilennummern, ist neutral und zaehlt hier nicht.
const AUSNAHMEN = [[".ace-monokai", "Monokai im Editor, zwei Farben auf AA gehoben"]];
// Der heutige Stand, gemessen. Er darf fallen und nicht steigen: steigt er, ist ein fremdes
// System dazugekommen oder gewachsen.
const AUSNAHMEN_HOECHSTENS = 2;

// Bootstraps Bedeutungsnamen. Punkt 5 sucht sie im ausgelieferten Buendel und misst nur die,
// die wirklich vorkommen -- `btn-warning` steht in Bootstrap, aber wenn die App es nie ausgibt,
// ist seine Farbe keine Farbe dieser Seite.
const BS_VARIANTEN = ["primary", "secondary", "success", "danger", "warning", "info", "light", "dark"];
const BS_FAMILIEN = ["btn", "bg", "text", "alert", "badge", "border", "list-group-item"];

// Erlaubte Farbtoene: die Marke **und** die drei Bedeutungstoene. Dass `btn-success` nicht im
// Markenton liegt, ist ja gerade der Sinn -- Farbe traegt hier Bedeutung. Verlangt ist nicht
// „alles lila", sondern „kein Ton, den niemand entschieden hat". Die Zahlen stehen hier noch
// einmal als Zahlen und nicht als Token, damit die Probe merkt, wenn jemand die Token verstellt.
const TOENE = [[295.1, "Marke"], [150, "gelungen"], [25, "misslungen"], [85, "hinweis"]];

const SEITEN = [
  ["Startseite", "/", null],
  ["Impressum", "/impressum/", null],
  ["Ueber", "/ueber/", null],
  ["Kursseite", "/eidl/?page=EiDL_0_Vektoren",
    () => (document.querySelector("#step-text-0")?.textContent || "").length > 100],
  ["Inhaltsverzeichnis", "/eidl/#toc",
    () => (document.querySelector(".toc-ol")?.textContent || "").length > 20],
];

const QUELLE = fs.readFileSync(path.join(__dirname, "barrierefreiheit.js"), "utf-8");
const UMRECHNUNG = QUELLE.slice(QUELLE.indexOf("  const unlesbar = [];"), QUELLE.indexOf("  const zahlen = farbe;"));

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

function messen({code, gegenprobe}) {   // playwright reicht genau EIN Argument durch
  const { farbe, unlesbar } = new Function(code + "; return {farbe, unlesbar};")();
  if (gegenprobe === "fremdfarbe") {
    const p = document.createElement("p");
    p.textContent = "Ein fremder Farbton.";
    p.style.cssText = "color: oklch(0.55 0.15 150); font-size: 16px";   // Gruen, 145 Grad daneben
    document.body.append(p);
  }
  if (gegenprobe === "fremdschrift") {
    const p = document.createElement("p");
    p.textContent = "Eine fremde Schrift.";
    p.style.cssText = 'font-family: "Comic Sans MS", cursive; font-size: 16px';
    document.body.append(p);
  }
  if (gegenprobe === "anzeigeueberall") {
    // Die Anzeigeschrift im Fliesstext ist genau der Fehler, den Punkt 2 jetzt noch finden soll:
    // zwei erlaubte Stapel heisst nicht, dass sie beliebig stehen duerfen.
    const p = document.createElement("p");
    p.textContent = "Fliesstext in der Anzeigeschrift.";
    p.style.cssText = 'font-family: "Space Grotesk Variable", sans-serif; font-size: 16px';
    document.body.append(p);
  }
  const oklch = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const [r, g, b] = [f(c[0]), f(c[1]), f(c[2])];
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
    const B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    return { L, C: Math.hypot(A, B), H: ((Math.atan2(B, A) * 180 / Math.PI) % 360 + 360) % 360 };
  };
  const wo = (el) => el.nodeName.toLowerCase() + (el.className && typeof el.className === "string"
    ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "");

  const fremdeFarben = [];
  const schriften = {};
  for (const el of document.querySelectorAll("body *")) {
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    const st = getComputedStyle(el);

    // --- Schrift: nur Elemente mit eigenem Text, und ohne die bewusst feste Schrift ---
    let eigener = "";
    for (const k of el.childNodes) if (k.nodeType === 3) eigener += k.textContent;
    if (eigener.trim()) {
      const ff = st.fontFamily;
      const fest = /mono|courier|consolas|menlo/i.test(ff);
      if (!fest) {
        // Die Rolle gehoert zur Messung: seit dem 18.11.2026 gibt es ZWEI Stapel, und das ist
        // eine Entscheidung und kein Ausrutscher -- Ueberschriften tragen die Anzeigeschrift,
        // Fliesstext die Systemschrift. Ein Stapel ohne Rolle waere wieder ein viertes System.
        // Nach der naechsten Ueberschrift darueber, nicht nach dem Element selbst (27.11.2026): die
        // Aufgabennummer ist ein `<span class="aufgabe-nr">` im `<h2>` und gehoert zur Ueberschrift.
        const rolle = el.closest("h1, h2, h3, h4, h5, h6") ? "Ueberschrift" : "Fliesstext";
        const schl = rolle + "|" + ff;
        schriften[schl] = schriften[schl] || { n: 0, wo: wo(el), rolle, ff };
        schriften[schl].n++;
      }
    }

    // --- Farbe: jede bunte Flaeche, Schrift und Linie ---
    // Ausser im Editor (27.11.2026). Entschieden ist das seit dem 18.11.2026 in `pygments.css`: „Der
    // Editor bleibt dunkel. Ace benutzt sein eigenes Monokai“. Bis Kapitel 0 ein Geruest bekam, war der
    // Editor beim Messen leer, und seine Syntaxfarben standen nie auf der Seite.
    if (el.closest(".ace_editor")) continue;
    for (const [rolle, wert] of [["Flaeche", st.backgroundColor],
                                 ["Text", eigener.trim() ? st.color : ""],
                                 ["Linie", parseFloat(st.borderTopWidth) > 0 ? st.borderTopColor : ""]]) {
      if (!wert) continue;
      const c = farbe(wert);
      if (!c || c[3] === 0) continue;
      const o = oklch(c);
      if (o.C < 0.02) continue;                 // neutral: kein Farbton, keine Aussage
      const d = Math.min(Math.abs(o.H - 295.1), 360 - Math.abs(o.H - 295.1));
      if (d > 12) fremdeFarben.push({
        rolle, wo: wo(el), abstand: Math.round(d),
        farbe: `oklch(${o.L.toFixed(3)} ${o.C.toFixed(3)} ${o.H.toFixed(1)})`,
      });
    }
  }
  return {
    fremdeFarben: fremdeFarben.filter((x, i, a) => a.findIndex((y) => y.farbe === x.farbe && y.rolle === x.rolle) === i),
    schriften: Object.values(schriften).sort((a, b) => b.n - a.n),
    unlesbar: [...new Set(unlesbar)],
  };
}

// --- Punkt 4: das Inventar des ausgelieferten Blattes, nicht des Dokuments ---------------------
async function inventar({code, ausnahmen, gegenprobe}) {
  const { farbe } = new Function(code + "; return {farbe, unlesbar};")();
  const oklch = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const [r, g, b] = [f(c[0]), f(c[1]), f(c[2])];
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
    const B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    return { L, C: Math.hypot(A, B), H: ((Math.atan2(B, A) * 180 / Math.PI) % 360 + 360) % 360 };
  };
  // Nur die eigenen Blaetter: `main.*.css` ist alles, was aus `frontend/src/css/` gebaut wird
  // (main.scss, toc.scss, pygments.css, github-markdown.css). `bootstrap-4.4.1.min.css` bleibt
  // draussen und wird stattdessen in Punkt 5 **ueber die benutzten Klassen** gemessen -- es
  // enthaelt 63 fremde Werte in Klassen, die diese App nie ausgibt, und die waeren hier Laerm.
  const blaetter = [...document.querySelectorAll('link[rel="stylesheet"]')]
    .map((l) => l.href).filter((h) => /\/static\/css\/main\./.test(h));
  if (!blaetter.length) return { fehler: "kein eigenes Stylesheet gefunden", befunde: [], ausgenommen: 0 };

  let text = (await Promise.all(blaetter.map((h) => fetch(h).then((r) => r.text())))).join("\n");
  if (gegenprobe === "fremdregel") text += "\n.eidl-gegenprobe{color:#28a745}\n";

  const befunde = [];
  let ausgenommen = 0;
  const muster = /#([0-9a-fA-F]{6})\b|#([0-9a-fA-F]{3})\b|rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/g;
  let m;
  while ((m = muster.exec(text)) !== null) {
    let r, g, b;
    if (m[1]) [r, g, b] = [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16));
    else if (m[2]) [r, g, b] = [...m[2]].map((c) => parseInt(c + c, 16));
    else [r, g, b] = [+m[3], +m[4], +m[5]];
    const o = oklch([r, g, b, 1]);
    if (o.C < 0.02) continue;
    const d = Math.min(Math.abs(o.H - 295.1), 360 - Math.abs(o.H - 295.1));
    if (d <= 12) continue;
    // Der Selektor ist alles zwischen der letzten `}` und der naechsten `{` davor.
    const davor = text.slice(0, m.index);
    const sel = (davor.slice(davor.lastIndexOf("}") + 1).split("{")[0] || "").trim().slice(-160);
    const treffer = ausnahmen.find(([stueck]) => sel.includes(stueck));
    if (treffer) { ausgenommen++; continue; }
    befunde.push({ wert: `#${[r, g, b].map((v) => v.toString(16).padStart(2, "0")).join("")}`,
                   abstand: Math.round(d), selektor: sel.slice(-70) });
  }
  return { befunde: befunde.filter((x, i, a) => a.findIndex((y) => y.wert === x.wert && y.selektor === x.selektor) === i),
           ausgenommen };
}

// --- Punkt 7: keine Flaeche in der Textspalte, die vom Grund der Seite abfaellt ----------------
// Gemessen wird die Helligkeit (OKLCH L) jeder nicht-durchsichtigen Flaeche unter `.book-text`,
// und geurteilt wird **gegen den Grund der Seite selbst**, nicht gegen eine feste Zahl. Der
// Editor (Ace) und das Terminal duerfen abfallen -- sie liegen ausserhalb, und ein Editor ist
// kein Fliesstext.
//
// DIESER PUNKT IST AM 18.11.2026 ZUM ZWEITEN MAL GESCHRIEBEN WORDEN, und zwar weil er in seiner
// ersten Fassung einen Mangel uebersah, den das Auge auf der ersten Aufnahme fand: `hr` im
// Aufgabentext war ein 4 px hoher Balken in rgb(225,228,232) -- auf Weiss ein blasser Streifen,
// auf dem dunklen Grund ein fast weisser Balken. Drei Gruende, alle drei behoben:
//
//   1. **Er lief nur im hellen Schema.** Seit die Kursseite am Dunkelmodus teilnimmt, ist ein
//      Schema nur die Haelfte der Auslieferung. Jetzt laeuft er in beiden.
//   2. **Er suchte nur dunkle Flaechen** (`l < 0.75`). Das war die richtige Frage, solange der
//      Grund weiss war; auf dunklem Grund ist der Fremdkoerper der helle. Gefragt ist also nicht
//      „nicht dunkel", sondern **„nicht weit weg vom eigenen Grund"**: `|l - grundL| > 0,25`.
//      Im hellen Schema ist das dieselbe Grenze wie vorher (Grund 1,0 -> 0,75), im dunklen
//      spiegelt sie sich von selbst (Grund 0,195 -> 0,445). Eine Zahl, zwei Schemata, keine
//      Fallunterscheidung -- und `--flaeche` liegt in beiden Schemata innerhalb (0,949 bzw.
//      0,30), die Ampelflaechen auch.
//   3. **Er uebersah duenne Flaechen.** Die alte Schranke war `width < 8 || height < 8`, und der
//      Balken ist 4 px hoch. Gemessen wird jetzt nach **Flaeche**: mindestens 300 px² und in
//      jeder Richtung mindestens 2 px. Ein Balken ueber die ganze Spalte faellt darunter, ein
//      Zierpunkt von 6 px nicht.
//   4. **Er las nur `backgroundColor`.** Beim Weiten fiel ein zweiter Mangel derselben Art auf,
//      den auch die ersten drei Korrekturen nicht gefunden haetten: `h1` im Aufgabentext trug
//      `border-bottom: 1px solid #eaecef` (L 0,942) -- im Dunkeln eine fast weisse Haarlinie
//      unter jeder Ueberschrift. Gemessen werden jetzt auch die gesetzten Raender.
//
// Der Alphakanal wird gegen den **Grund** verrechnet und nicht mehr gegen Weiss -- `rgba(27,31,35,
// 0.05)` sieht auf hellem Grund fast weiss und auf dunklem fast dunkel aus, und beides ist
// richtig so. Gegen Weiss zu rechnen haette im dunklen Schema einen erfundenen Befund ergeben.
//
// WAS DIESER PUNKT WEITERHIN NICHT SIEHT, damit es niemand fuer gemessen haelt:
//   * **`background-image`** (Farbverlauf, Muster, Bild) bei durchsichtiger `background-color` --
//     gemessen wird der berechnete Farbwert, nicht das gerenderte Pixel. Im Aufgabentext liegt
//     heute kein Verlauf; das Raster der Kopfzeilen liegt ausserhalb von `.book-text`.
//   * **Pseudoelemente** `::before`/`::after` -- sie stehen nicht in `querySelectorAll("*")`.
//   * **Alles, was auf einer anderen Seite steht.** Dieser Punkt misst eine Aufgabenseite. Dass
//     `kbd`, Tabellen und Bilder im Blatt keine Festwerte mehr tragen, ist darum im Blatt selbst
//     erledigt worden und nicht hier -- eine unbenutzte Klasse kann keine Probe sehen.
function helligkeit({code, gegenprobe, schema}) {
  const { farbe } = new Function(code + "; return {farbe, unlesbar};")();
  if (gegenprobe === "dunkelkasten") {
    const d = document.createElement("div");
    d.textContent = "Ein dunkler Kasten.";
    d.style.cssText = "background: #272822; color: #eee; padding: 1rem; width: 200px; height: 60px";
    document.querySelector(".book-text")?.append(d);
  }
  // Die Gegenprobe zum Spiegelfall, und sie ist genau der Mangel, den dieser Punkt vorher nicht
  // sah: ein 4 px hoher, fast weisser Balken. Im hellen Schema liegt er dicht am Grund und wird
  // zu Recht nicht gemeldet -- rot wird der Punkt im dunklen. Genau darum muessen beide laufen.
  if (gegenprobe === "hellbalken") {
    const d = document.createElement("div");
    d.style.cssText = "background: #e1e4e8; height: 4px; margin: 24px 0";
    document.querySelector(".book-text")?.append(d);
  }
  // Und derselbe Fall noch einmal als **Rand** statt als Flaeche. Zwei Gegenproben und nicht
  // eine, weil es zwei Messwege sind: `backgroundColor` und `border*Color`. Genau daran hing der
  // zweite Mangel vom 18.11.2026 -- `h1` im Aufgabentext trug `border-bottom: 1px solid #eaecef`
  // (L 0,942), im Dunkeln eine fast weisse Haarlinie, und eine Probe, die nur Flaechen misst,
  // haette sie auch in beiden Schemata nicht gesehen.
  if (gegenprobe === "helllinie") {
    const d = document.createElement("div");
    d.textContent = "Ein Kasten mit fast weisser Linie.";
    d.style.cssText = "border-top: 2px solid #e1e4e8; padding: .5rem; width: 240px";
    document.querySelector(".book-text")?.append(d);
  }
  const L = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const [r, g, b] = [f(c[0]), f(c[1]), f(c[2])];
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  };
  const spalte = document.querySelector(".book-text");
  if (!spalte) return { schema, fehler: "keine .book-text gefunden", abweichend: [], gezaehlt: 0 };
  // DER GRUND DER SEITE, und er wird gesucht und nicht angenommen: `body` kann durchsichtig
  // sein, dann traegt `html` die Flaeche. Findet sich keine, ist Weiss die Annahme des Browsers.
  let grundRoh = null;
  for (const el of [document.body, document.documentElement]) {
    const f = farbe(getComputedStyle(el).backgroundColor);
    if (f && f[3] !== 0) { grundRoh = f; break; }
  }
  const grund = grundRoh ? [grundRoh[0], grundRoh[1], grundRoh[2]] : [255, 255, 255];
  const grundL = L(grund);
  const ABSTAND = 0.25;
  const beschreibe = (el) => el.nodeName.toLowerCase()
    + (typeof el.className === "string" && el.className
      ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "");
  const abweichend = [];
  let gezaehlt = 0;
  for (const el of [spalte, ...spalte.querySelectorAll("*")]) {
    const r = el.getBoundingClientRect();
    // Nach Flaeche und nicht nach Kantenlaenge: ein 4 px hoher Balken ueber die Spalte ist eine
    // Flaeche, ein Zierpunkt von 6 px nicht. Die alte Schranke (`height < 8`) hat genau den
    // Balken verschluckt, um den es hier geht.
    if (r.width < 2 || r.height < 2 || r.width * r.height < 300) continue;
    // Bedienelemente sind ausgenommen, und das ist keine Bequemlichkeit: ein Knopf SOLL eine
    // farbige Flaeche tragen, das ist seine Form. Gemessen wird hier, ob *Lesestoff* auf einer
    // hellen Flaeche steht. Ob die Schrift auf einem Knopf lesbar ist, sagt Punkt 6.
    if (el.closest("button, .btn, input, select, textarea")) continue;
    const st = getComputedStyle(el);
    // DIE GESETZTEN RAENDER GEHOEREN DAZU, und das ist am 18.11.2026 gemessen worden: ein 1 px
    // heller Strich auf dunklem Grund ist dieselbe Sache wie ein heller Balken, nur duenner.
    // `h1` im Aufgabentext trug `1px solid #eaecef` (L 0,942, Abstand 0,747 zum dunklen Grund).
    // Eine Probe, die nur `backgroundColor` liest, sieht davon nichts -- auch dann nicht, wenn
    // sie beide Schemata misst. Gegenprobe `helllinie`.
    for (const seite of ["Top", "Right", "Bottom", "Left"]) {
      if (st["border" + seite + "Style"] === "none") continue;
      if (parseFloat(st["border" + seite + "Width"]) < 1) continue;
      const rr = farbe(st["border" + seite + "Color"]);
      if (!rr || rr[3] === 0) continue;
      gezaehlt++;
      const ra = rr[3] === undefined ? 1 : rr[3];
      const rl = L([0, 1, 2].map((i) => rr[i] * ra + grund[i] * (1 - ra)));
      if (Math.abs(rl - grundL) > ABSTAND) abweichend.push({
        wo: beschreibe(el) + " Rand " + seite,
        helligkeit: Math.round(rl * 1000) / 1000,
        richtung: rl < grundL ? "dunkler" : "heller",
      });
    }
    const roh = farbe(st.backgroundColor);
    if (!roh || roh[3] === 0) continue;   // durchsichtig: erbt die Flaeche darunter
    gezaehlt++;
    // **Der Alphakanal gehoert hineingerechnet, bevor geurteilt wird.** `rgba(27,31,35,0.05)`
    // (github-markdown-css fuer `code` im Fliesstext) ist roh fast schwarz und sichtbar fast
    // weiss. Genau dieser Fehler hat am 17.11.2026 drei erfundene Kontrastbefunde erzeugt; hier
    // haette er einen erfundenen Helligkeitsbefund erzeugt. Verrechnet wird gegen den **Grund**
    // und nicht gegen Weiss: was gemessen werden soll, ist die Flaeche, die man sieht, und die
    // haengt im dunklen Schema am dunklen Grund.
    const a = roh[3] === undefined ? 1 : roh[3];
    const c = [0, 1, 2].map((i) => roh[i] * a + grund[i] * (1 - a));
    const l = L(c);
    if (Math.abs(l - grundL) > ABSTAND) abweichend.push({
      wo: beschreibe(el),
      helligkeit: Math.round(l * 1000) / 1000,
      richtung: l < grundL ? "dunkler" : "heller",
    });
  }
  return {
    schema,
    grund: `L ${Math.round(grundL * 1000) / 1000}`,
    abstand: ABSTAND,
    abweichend: abweichend.filter((x, i, a) => a.findIndex((y) => y.wo === x.wo) === i),
    gezaehlt,
  };
}

// --- Punkt 5: die Bootstrap-Klassen, die das Buendel wirklich ausgibt --------------------------
async function benutzteKlassen({code, varianten, familien, toene, gegenprobe}) {
  const { farbe } = new Function(code + "; return {farbe, unlesbar};")();
  const oklch = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const [r, g, b] = [f(c[0]), f(c[1]), f(c[2])];
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
    const B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    return { L, C: Math.hypot(A, B), H: ((Math.atan2(B, A) * 180 / Math.PI) % 360 + 360) % 360 };
  };
  const skripte = [...document.querySelectorAll("script[src]")].map((s) => s.src)
    .filter((h) => /\/static\/js\/main\./.test(h));
  if (!skripte.length) return { fehler: "kein Hauptbuendel gefunden", gefunden: [], laut: [] };
  const js = (await Promise.all(skripte.map((h) => fetch(h).then((r) => r.text())))).join("\n");

  const gefunden = [];
  for (const fam of familien) {
    for (const v of varianten) {
      const name = `${fam}-${v}`;
      // Wortgrenze auf beiden Seiten: `btn-primary` ja, `btn-primary-foo` nein.
      if (new RegExp(`[\\s"'\`]${name}[\\s"'\`]`).test(js)) gefunden.push(name);
    }
  }
  // DIE BEIDEN GEGENPROBEN BRINGEN IHRE REGEL SEIT DEM 18.11.2026 SELBST MIT, und der Grund ist
  // eine Lehre fuer sich. Sie schoben bis dahin nur den Klassennamen in die Liste und verliessen
  // sich darauf, dass Bootstrap die zugehoerige Regel schon ausliefert. Als Bootstrap auf die
  // erreichbaren Selektoren eingedampft wurde (Verschlankung Stufe 1), verschwanden `.btn-info`
  // und `.text-light` -- beide benutzt niemand --, und damit wurden **beide Gegenproben gruen
  // und wertlos**: die instanziierte Klasse trug keine Farbe mehr, also fand die Probe nichts
  // Fremdes. Nichts war kaputt, und zwei Beweise waren weg.
  //
  // Eine Gegenprobe darf nicht davon leben, dass irgendwo noch totes CSS liegt. Sie setzt die
  // Regel jetzt selbst -- mit genau den Werten, die Bootstrap 4.4.1 dafuer hatte --, und misst
  // damit den **Messweg** und nicht den Lieferumfang eines fremden Blattes.
  const stelleBereit = (css) => {
    const st = document.createElement("style");
    st.textContent = css;
    document.head.append(st);
  };
  // `btn-info` liegt bei 212 Grad -- 83 von der Marke und 85 vom naechsten Bedeutungston.
  if (gegenprobe === "fremdknopf") {
    stelleBereit(".btn-info{color:#fff;background-color:#17a2b8;border-color:#17a2b8}");
    gefunden.push("btn-info");
  }
  // `text-light` setzt fast weisse Schrift ohne eigene Flaeche -- auf Weiss ist das 1,1 : 1.
  if (gegenprobe === "blass") {
    stelleBereit(".text-light{color:#f8f9fa!important}");
    gefunden.push("text-light");
  }
  if (!gefunden.length) return { gefunden: [], laut: [], leer: true };

  // Der Kontrast derselben Klassen. Er gehoert hierher und nicht in `barrierefreiheit.js`:
  // jene Probe misst das gerenderte Dokument, und `alert-success` rendert dort nie. Gerechnet
  // wird Text auf der eigenen Flaeche, mit weissem Grund dahinter, wo die Flaeche durchsichtig
  // ist. Dass das noetig ist, hat sich am 18.11.2026 gezeigt: der erste Entwurf fuer den
  // Hinweiston kam bei Chroma 0,119 auf **3,73 : 1** und waere ohne diese Zeilen durchgegangen.
  const leucht = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  };
  const ueber = (vorn, hinten) => {            // Alphakanal gegen den Hintergrund rechnen
    const a = vorn[3] === undefined ? 1 : vorn[3];
    return [0, 1, 2].map((i) => vorn[i] * a + hinten[i] * (1 - a));
  };
  const kontrast = (a, b) => {
    const [x, y] = [leucht(a) + 0.05, leucht(b) + 0.05];
    return x > y ? x / y : y / x;
  };

  const probe = document.createElement("div");
  probe.style.cssText = "position:fixed;left:-9999px;top:0;width:120px";
  document.body.append(probe);
  const laut = [];
  const blass = [];
  for (const name of gefunden) {
    const el = document.createElement(name.startsWith("btn") ? "button" : "div");
    el.className = name.startsWith("btn") ? `btn ${name}` : name;
    el.textContent = "Probe";
    el.style.cssText = "display:block;width:120px;height:32px";
    probe.append(el);
    const st = getComputedStyle(el);
    for (const [rolle, wert] of [["Flaeche", st.backgroundColor], ["Text", st.color],
                                 ["Linie", st.borderTopColor]]) {
      const c = farbe(wert);
      if (!c || c[3] === 0) continue;
      const o = oklch(c);
      if (o.C < 0.02) continue;
      // Abstand zum NAECHSTEN erlaubten Ton, nicht zur Marke.
      let d = 360, naechster = "";
      for (const [ton, wie] of toene) {
        const e = Math.min(Math.abs(o.H - ton), 360 - Math.abs(o.H - ton));
        if (e < d) { d = e; naechster = wie; }
      }
      if (d > 12) laut.push({ klasse: name, rolle, abstand: Math.round(d), naechster,
                              farbe: `oklch(${o.L.toFixed(3)} ${o.C.toFixed(3)} ${o.H.toFixed(1)})` });
    }
    // Kontrast: nur dort, wo die Klasse ueberhaupt eine Schriftfarbe oder eine Flaeche setzt.
    const vorn = farbe(st.color);
    const hintenRoh = farbe(st.backgroundColor);
    if (vorn) {
      const hinten = (hintenRoh && hintenRoh[3] > 0) ? ueber(hintenRoh, [255, 255, 255])
                                                     : [255, 255, 255];
      const k = kontrast(ueber(vorn, hinten), hinten);
      if (k < 4.5) blass.push({ klasse: name, kontrast: Math.round(k * 100) / 100 });
    }
  }
  probe.remove();
  return { gefunden, blass,
           laut: laut.filter((x, i, a) => a.findIndex((y) => y.klasse === x.klasse && y.rolle === x.rolle) === i) };
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

  const alleFarben = [];
  const alleSchriften = new Map();
  const alleUnlesbar = new Set();
  let inv = null;
  let kl = null;
  const hell = [];

  // PUNKT 8 braucht etwas, was die anderen sieben nicht brauchen: das *Netz*. Punkt 2 misst den
  // Schriftstapel, und ein Stapel sagt `"Space Grotesk Variable", system-ui` auch dann noch,
  // wenn die Datei 404 gibt -- der Browser faellt still auf die Systemschrift zurueck, und die
  // Seite sieht genau so aus wie vor der Einfuehrung der Anzeigeschrift. Gemessen wird darum die
  // Antwort auf die Anfrage, und zwar auf jeder Seite.
  const schriftAnfragen = [];
  const schriftLagen = [];
  let aktuelleSeite = "";
  page.on("response", (r) => {
    if (/\.woff2(\?|$)/.test(r.url())) {
      schriftAnfragen.push({ seite: aktuelleSeite, url: r.url(), status: r.status() });
    }
  });
  if (GEGENPROBE === "schriftadresse") {
    // Eine falsche Adresse sieht fuer den Browser so aus: die Anfrage geht hinaus und kommt
    // ohne Datei zurueck. Genau das wird hier nachgestellt.
    await page.route("**/*.woff2", (r) => r.fulfill({ status: 404, contentType: "font/woff2", body: "" }));
  }

  for (const [name, pfad, bereit] of SEITEN) {
    aktuelleSeite = name;
    await page.goto(`${BASE}${pfad}`, { waitUntil: "load" });
    if (bereit) await page.waitForFunction(bereit, { timeout: 40000 });
    await page.waitForTimeout(bereit ? 4000 : 1200);
    const m = await page.evaluate(messen, {code: UMRECHNUNG, gegenprobe: GEGENPROBE});
    for (const f of m.fremdeFarben) alleFarben.push({ seite: name, ...f });
    for (const s of m.schriften) {
      const schl = s.rolle + "|" + s.ff;
      const e = alleSchriften.get(schl) || { n: 0, seiten: new Set(), wo: s.wo, rolle: s.rolle, ff: s.ff };
      e.n += s.n; e.seiten.add(name);
      alleSchriften.set(schl, e);
    }
    for (const u of m.unlesbar) alleUnlesbar.add(u);
    // Die Schrift wird ausdruecklich angefordert und nicht nur abgewartet: `font-display: swap`
    // mit `unicode-range` laedt erst, wenn ein passendes Zeichen zu setzen ist, und das haengt an
    // der Seite. `load()` macht die Messung von dieser Reihenfolge unabhaengig -- gefragt ist
    // hier, ob die Datei **zu holen** ist, nicht ob eine Ueberschrift sie gerade braucht (das
    // sagt Punkt 2).
    schriftLagen.push(await page.evaluate(async (seite) => {
      const zaehlen = () => [...document.fonts].filter((f) => /Space Grotesk/.test(f.family));
      if (!zaehlen().length) return { seite, erklaert: 0, geladen: 0, fehler: 0 };
      try { await document.fonts.load('600 2rem "Space Grotesk Variable"', "Aa"); } catch (e) { /* Status zaehlt */ }
      const f = zaehlen();
      return {
        seite,
        erklaert: f.length,
        geladen: f.filter((x) => x.status === "loaded").length,
        fehler: f.filter((x) => x.status === "error").length,
      };
    }, name));
    // Blatt und Buendel gehoeren der Kursseite; einmal messen reicht.
    if (name === "Kursseite") {
      inv = await page.evaluate(inventar,
        {code: UMRECHNUNG, ausnahmen: AUSNAHMEN, gegenprobe: GEGENPROBE});
      kl = await page.evaluate(benutzteKlassen,
        {code: UMRECHNUNG, varianten: BS_VARIANTEN, familien: BS_FAMILIEN, toene: TOENE,
         gegenprobe: GEGENPROBE});
      // BEIDE SCHEMATA, und zwar mit `emulateMedia` statt mit einem zweiten Kontext: ein zweiter
      // Kontext muesste die Kursseite noch einmal laden (vier Sekunden Pyodide), und
      // `prefers-color-scheme` ist eine Medienabfrage -- der Browser rechnet die Stile sofort
      // neu, ohne Neuladen. Gemessen wird mit **derselben** Funktion; eine zweite Fassung fuer
      // das dunkle Schema waere eine zweite Fehlerquelle.
      for (const schema of ["light", "dark"]) {
        await page.emulateMedia({ colorScheme: schema });
        await page.waitForTimeout(250);
        hell.push(await page.evaluate(helligkeit,
          {code: UMRECHNUNG, gegenprobe: GEGENPROBE, schema}));
      }
      // Zurueck auf hell: die naechste Seite (das Inhaltsverzeichnis) wird von den Punkten 1
      // bis 3 gemessen, und die haben ihre Zahlen im hellen Schema.
      await page.emulateMedia({ colorScheme: "light" });
    }
  }

  // ---------- 1: ein Farbton ----------
  sagt(alleFarben.length === 0,
    `jede bunte Farbe auf allen ${SEITEN.length} Seiten liegt im Markenton ${MARKENTON} Grad (±${TOLERANZ})`
    + (alleFarben.length ? ` -- fremd: ${JSON.stringify(alleFarben.slice(0, 5))}` : ""));

  // ---------- 2: ein Stapel je Rolle, und zwar der richtige ----------
  // Die Regel hiess bis zum 18.11.2026 „**ein** Schriftstapel". Mit der Anzeigeschrift sind es
  // zwei -- und das ist genau wie bei der Ampel keine Aufweichung, sondern eine Praezisierung:
  // verlangt ist nicht „ueberall dasselbe", sondern „keine Schrift, die niemand entschieden
  // hat". Also: je Rolle genau ein Stapel, Ueberschriften auf der Anzeigeschrift, Fliesstext auf
  // der Systemschrift -- und kein dritter.
  const stapel = [...alleSchriften.values()];
  const jeRolle = {};
  for (const s of stapel) (jeRolle[s.rolle] = jeRolle[s.rolle] || []).push(s);
  const rollen = Object.keys(jeRolle).sort();
  const mehrfach = rollen.filter((r) => jeRolle[r].length !== 1);
  const ueberschrift = jeRolle["Ueberschrift"]?.[0]?.ff || "";
  const fliess = jeRolle["Fliesstext"]?.[0]?.ff || "";
  const richtigVerteilt = /Space Grotesk/.test(ueberschrift) && !/Space Grotesk/.test(fliess);
  sagt(mehrfach.length === 0 && rollen.length === 2 && richtigVerteilt,
    `je Rolle genau ein Schriftstapel auf allen ${SEITEN.length} Seiten`
    + ` -- Ueberschrift: ${ueberschrift.slice(0, 30)}…, Fliesstext: ${fliess.slice(0, 30)}…`
    + (mehrfach.length ? ` -- MEHRFACH: ${JSON.stringify(mehrfach.map((r) =>
        ({ rolle: r, stapel: jeRolle[r].map((s) => ({ ff: s.ff.slice(0, 36), seiten: [...s.seiten], wo: s.wo })) })))}`
      : "")
    + (!richtigVerteilt ? " -- die Anzeigeschrift steht nicht (nur) auf den Ueberschriften" : "")
    + (rollen.length !== 2 ? ` -- ${rollen.length} Rollen statt 2: ${rollen}` : ""));

  // ---------- 3: die Probe auf die Probe ----------
  // Ohne diesen Punkt waere eine Seite ohne bunte Farbe und ohne Text in jeder Hinsicht „aus
  // einem Guss". Gezaehlt wird darum, dass ueberhaupt etwas gemessen wurde.
  const gemessen = stapel.reduce((a, v) => a + v.n, 0);
  sagt(gemessen >= 40 && alleUnlesbar.size === 0,
    `gemessen wurden ${gemessen} Textstellen auf ${SEITEN.length} Seiten, keine Farbe unlesbar`
    + (alleUnlesbar.size ? ` -- unlesbar: ${JSON.stringify([...alleUnlesbar])}` : ""));

  // ---------- 4: das CSS-Inventar (Zustaende, die kein Besuch erreicht) ----------
  sagt(inv && !inv.fehler && inv.befunde.length === 0 && inv.ausgenommen <= AUSNAHMEN_HOECHSTENS,
    `im ausgelieferten Blatt keine fremde Farbe ausserhalb der ${AUSNAHMEN.length} benannten Ausnahmen`
    + (inv?.fehler ? ` -- ${inv.fehler}`
      : ` (${inv.ausgenommen} ausgenommene Werte, hoechstens ${AUSNAHMEN_HOECHSTENS}: `
        + AUSNAHMEN.map(([s, w]) => `${s} = ${w}`).join("; ") + ")")
    + (inv?.befunde?.length ? ` -- FREMD: ${JSON.stringify(inv.befunde.slice(0, 6))}` : ""));

  // ---------- 5: die Bootstrap-Klassen, die das Buendel ausgibt ----------
  sagt(kl && !kl.fehler && !kl.leer && kl.laut.length === 0,
    `die ${kl?.gefunden?.length ?? 0} vom Buendel benutzten Bootstrap-Klassen `
    + `(${(kl?.gefunden || []).join(", ")}) liegen auf einem der ${TOENE.length} entschiedenen `
    + `Toene (${TOENE.map(([g, w]) => `${w} ${g}`).join(", ")})`
    + (kl?.fehler ? ` -- ${kl.fehler}` : "")
    + (kl?.leer ? " -- KEINE gefunden, die Probe misst dann nichts" : "")
    + (kl?.laut?.length ? ` -- LAUT: ${JSON.stringify(kl.laut)}` : ""));

  // ---------- 6: und ihr Kontrast ----------
  sagt(kl && !kl.fehler && !kl.leer && (kl.blass || []).length === 0,
    `auf allen ${kl?.gefunden?.length ?? 0} dieser Klassen steht die Schrift mit mindestens `
    + `4,5 : 1 auf der eigenen Flaeche (WCAG 2.1 AA)`
    + ((kl?.blass || []).length ? ` -- ZU BLASS: ${JSON.stringify(kl.blass)}` : ""));

  // ---------- 7: keine Flaeche in der Textspalte, die vom Grund der Seite abfaellt ----------
  const hellFehler = hell.filter((h) => h.fehler);
  const hellBefunde = hell.flatMap((h) => (h.abweichend || []).map((x) => ({schema: h.schema, ...x})));
  sagt(hell.length === 2 && hellFehler.length === 0 && hellBefunde.length === 0,
    `in der Aufgabentextspalte liegt in BEIDEN Schemata jede gesetzte Flaeche und jede gesetzte `
    + `Linie naeher als L 0,25 am Grund der Seite `
    + `(${hell.map((h) => `${h.schema}: ${h.gezaehlt} gemessen, Grund ${h.grund}`).join("; ") || "nicht gemessen"}`
    + `; Editor und Terminal liegen ausserhalb und duerfen abfallen)`
    + (hell.length !== 2 ? ` -- NUR ${hell.length} Schema(ta) gemessen` : "")
    + (hellFehler.length ? ` -- ${hellFehler.map((h) => h.schema + ": " + h.fehler).join(", ")}` : "")
    + (hellBefunde.length ? ` -- ABWEICHEND: ${JSON.stringify(hellBefunde)}` : ""));

  // ---------- 8: eine Adresse, und die Schrift kommt dort auch an ----------
  // Dieser Punkt ist am 18.11.2026 dazugekommen, nachdem die Auslieferung die Schrift **zweimal**
  // trug: `/eidl/schrift/…` (aus `public/`, von den statischen Seiten benannt) und
  // `/eidl/static/media/…<hash>.woff2` (von Vite eingezogen, von der Kursseite benannt). Beide
  // Dateien gab es, beide Seiten sahen richtig aus, und keine der sieben Proben sagte etwas dazu:
  // Punkt 2 misst den Schriftstapel, und der ist in beiden Faellen derselbe. Was fehlte, war die
  // Frage nach der Datei.
  //
  // Zwei Aussagen in einem Punkt, weil sie dieselbe Sache von zwei Seiten fassen: die Schrift ist
  // **zu holen** (Status 200, Ladezustand `loaded`), und sie liegt an **einer** Adresse. Die
  // zweite ist die, die den doppelten Versand gemerkt haette.
  const adressen = [...new Set(schriftAnfragen.map((a) => a.url.replace(BASE, "")))];
  // 200 **oder 304**, und mindestens einmal 200. Der Punkt stand zuerst auf „alles 200" und war
  // damit gegen den Server rot, obwohl nichts fehlte: die Schrift traegt keinen `immutable`-Kopf
  // (sie liegt nicht unter `/eidl/static/*`), also fragt der Browser auf der zweiten Seite nach
  // und bekommt „unveraendert". Das ist ein Treffer und kein Fehlschlag -- gemessen am
  // 18.11.2026 am Server, nachdem es lokal gruen war, weil der Testserver kein ETag schickt.
  //
  // Weich ist das nicht: eine falsche Adresse antwortet 404, niemals 304. Und das „mindestens
  // einmal 200" haelt die Aussage scharf -- sonst koennte ein Lauf gruen werden, in dem die
  // Datei nie wirklich ueber die Leitung ging.
  const schlecht = schriftAnfragen.filter((a) => a.status !== 200 && a.status !== 304);
  const einmalGeliefert = schriftAnfragen.some((a) => a.status === 200);
  const ohneSchrift = schriftLagen.filter((s) => s.erklaert < 1 || s.geladen < 1 || s.fehler > 0);
  sagt(schriftAnfragen.length > 0 && einmalGeliefert && schlecht.length === 0
       && adressen.length === 1 && ohneSchrift.length === 0,
    `die Anzeigeschrift kommt auf allen ${SEITEN.length} Seiten an, von genau einer Adresse`
    + ` (${adressen.join(", ") || "KEINE Anfrage"}; `
    + `${schriftAnfragen.filter((a) => a.status === 200).length}x 200, `
    + `${schriftAnfragen.filter((a) => a.status === 304).length}x 304 unveraendert)`
    + (schriftAnfragen.length === 0 ? " -- NIEMAND hat die Schrift angefordert" : "")
    + (!einmalGeliefert ? " -- NIE wirklich geliefert, nur Zwischenspeicher" : "")
    + (schlecht.length ? ` -- NICHT 200: ${JSON.stringify(schlecht.slice(0, 4))}` : "")
    + (adressen.length > 1 ? ` -- ${adressen.length} ADRESSEN: dieselbe Schrift wird mehrfach ausgeliefert` : "")
    + (ohneSchrift.length ? ` -- NICHT GELADEN: ${JSON.stringify(ohneSchrift)}` : ""));

  // ---------- 9: jede Seite sagt dem Telefon, wie breit sie ist ----------
  // Dazugekommen am 19.11.2026 nach einem SEO-Durchgang, und der Befund war aelter als alle
  // Proben: `frontend/index.html` hatte **keinen** `viewport`-Meta, die vier statischen Seiten
  // schon. Ohne ihn legt ein Telefon den Layout-Viewport auf ~980 px und skaliert herunter --
  // die ganze responsive CSS greift nie. Gemessen vor der Behebung: Startseite, Ueber,
  // Impressum, Datenschutz 390 px, Kursseite und Inhaltsverzeichnis **980 px**.
  //
  // Warum keine der frueheren Messungen das gesehen hat, ist die eigentliche Lehre: Playwright
  // setzt den Viewport **direkt**. Die CLS-Messung „bei 412 px Breite" vom 18.11.2026 lief damit
  // in einem Fenster, das die Bedingung selbst herstellte, die auf einem echten Telefon fehlte.
  // Erst `isMobile: true` schaltet in Chromium die Auswertung des Metas ein -- und nur dann ist
  // die Frage ueberhaupt stellbar. **Ein Werkzeug, das die Bedingung selbst herstellt, kann ihr
  // Fehlen nicht sehen.**
  const telefon = await browser.newContext({
    viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true, deviceScaleFactor: 3,
  });
  const breiten = [];
  for (const [name, pfad, bereit] of SEITEN) {
    const seite = await telefon.newPage();
    if (GEGENPROBE === "ohneviewport") {
      // Den Meta aus der Antwort schneiden -- so, wie es vor dem 19.11.2026 war.
      await seite.route(/\/(|eidl\/|ueber\/|impressum\/|datenschutz\/)(\?.*)?$/, async (route) => {
        const antwort = await route.fetch();
        const text = (await antwort.text()).replace(/<meta[^>]*name="viewport"[^>]*>/gi, "");
        await route.fulfill({response: antwort, body: text});
      });
    }
    await seite.goto(BASE + pfad, {waitUntil: "load"});
    if (bereit) await seite.waitForFunction(bereit, {timeout: 60000}).catch(() => {});
    await seite.waitForTimeout(bereit ? 2500 : 800);
    breiten.push({
      name,
      ...(await seite.evaluate(() => ({
        layout: document.documentElement.clientWidth,
        meta: document.querySelector('meta[name="viewport"]')?.getAttribute("content") || null,
      }))),
    });
    await seite.close();
  }
  await telefon.close();
  const ohneMeta = breiten.filter((b) => !b.meta);
  const zuBreit = breiten.filter((b) => b.layout > 420);
  const metatexte = [...new Set(breiten.map((b) => b.meta).filter(Boolean))];
  sagt(ohneMeta.length === 0 && zuBreit.length === 0 && metatexte.length === 1,
    `alle ${SEITEN.length} Seiten erklaeren dem Telefon dieselbe Breite`
    + ` ("${metatexte[0] || "(keine)"}"), Layout-Viewport ${breiten[0]?.layout} px bei 390 px Fenster`
    + (ohneMeta.length ? ` -- OHNE META: ${ohneMeta.map((b) => b.name).join(", ")}` : "")
    + (zuBreit.length ? ` -- ZU BREIT: ${zuBreit.map((b) => `${b.name} ${b.layout} px`).join(", ")}` : "")
    + (metatexte.length > 1 ? ` -- ${metatexte.length} VERSCHIEDENE: ${JSON.stringify(metatexte)}` : ""));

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
