// Die Weiche: Inhaltsverzeichnis oder Buch -- und sie steht seit dem 18.11.2026 (Verschlankung
// Stufe 2) auch im Bauplan und nicht nur zur Laufzeit.
//
// Vorher stand das ganze Buch in dieser Datei, und `render` entschied zwischen
// `<TableOfContents/>` und dem Buchrahmen. Beides lag damit in einem Brocken: wer das
// Inhaltsverzeichnis aufrief -- zwoelf Links -- lud den Editor mit. Gemessen am zwanzigsten
// Deploy holte das Verzeichnis **1 790 kB** in neun Anfragen, darunter `ace-builds` mit 946 810
// Byte Quelltext. Jetzt liegt der Buchteil in `Buch.js` hinter einem `import()`.
//
// Was hier bleibt, bleibt mit Grund:
//
//   * **Die vier Blaetter.** Vite macht aus dem CSS eines nachgeladenen Brockens eine zweite
//     Datei unter `static/css/`, und die erschiene erst nach dem ersten Bild. Ein Blatt.
//   * **Das Inhaltsverzeichnis.** Es ist die Seite, die ohne Editor auskommen soll; sie hinter
//     ein zweites `import()` zu legen, hiesse genau das zu verschenken, was dieser Schnitt
//     bringt. Mit `toc.scss` sind es 8 568 Byte Quelltext.
//   * **Der Platzhalter beim Warten.** Er ist Zeichen fuer Zeichen derselbe wie der in
//     `Buch.js` (`AppMain`, `laedtNoch`): dieselbe Klasse, derselbe Text. Sonst waere der
//     Ladebildschirm ein zweiter, und der Uebergang ein Sprung -- der Mangel, der am 18.11.2026
//     mit CLS 0,3876 gemessen wurde, kam genau daher.
import React from 'react';
// Bootstrap steht seit dem 18.11.2026 im Buendel statt als eigenes `<link>` im Kopf -- und
// zwar VOR `main.scss`, weil es im Kopf auch davor stand: bei gleicher Spezifitaet gewinnt das
// spaetere Blatt, und unsere Regeln sollen weiter gewinnen. Die Datei ist erzeugt
// (`scripts/erzeuge_bootstrap_klein.py`), 16 809 statt 159 515 Byte.
import "./css/bootstrap_klein.css"
import "./css/main.scss"
import "./css/pygments.css"
// github-markdown-css liegt seit dem 18.11.2026 (Verschlankung Stufe 2) nicht mehr als ganzes
// Blatt im Buendel, sondern eingedampft auf die Selektoren, die in `.markdown-body` ueberhaupt
// greifen koennen (`scripts/erzeuge_markdown_klein.py`): 14 457 -> 4 224 Byte, darunter ein
// vollstaendiges WOFF als data:-Adresse, das niemand gebraucht hat. Die Zutat liegt in
// `frontend/vendor/github-markdown.css`.
import "./css/markdown_klein.css"
// `react-toggle/style.css` ist in `vite.config.js` auf `src/leer.css` umgeleitet (das Aussehen
// steht in `main.scss` unter `.eidl-toggle`). Der Import bleibt hier, damit kein CSS am
// nachgeladenen Brocken haengt.
import "react-toggle/style.css"
import {connect} from "./kleinerStore";
import {TableOfContents} from "./TableOfContents";
import terms from "./terms.json"
import {vorab} from "./vorab";

// Der Buchteil wird nachgeladen -- seit Stufe 3, Punkt 1 (Preact, 19.11.2026) ohne `React.lazy` und
// `Suspense`. Preacts `Suspense` zeigt die Ersatzanzeige erst in einem ZWEITEN Durchgang; im ersten
// ist der verschobene Baum leer. Weil `createRoot` den vorgerenderten Text aus `#root` nimmt, stand
// dazwischen kein Text da (`eidl/e2e/vorgerendert.js`, Punkt 6: „keine Überschrift", bei 1280 und
// bei 412 px). Hier steht die Ersatzanzeige schon im allerersten Durchgang. Geholt wird der
// Buchteil erst, wenn er gebraucht wird -- das Inhaltsverzeichnis laedt ihn weiterhin nicht.
let buchModul = null;
let buchVersprechen = null;
const holeBuch = () => (buchVersprechen ||= import("./Buch").then((m) => (buchModul = m.default)));

function Buch(props) {
  const [geladen, setGeladen] = React.useState(() => buchModul);
  React.useEffect(() => {
    if (!geladen) holeBuch().then((b) => setGeladen(() => b));
  }, [geladen]);
  const B = geladen;
  return B ? <B {...props}/> : <Laden/>;
}

// Derselbe Platzhalter wie in `Buch.js`, und das ist eine Zusage und keine Dopplung:
// `tests/test_frontend.py` und die Browser-Proben warten auf den Aufgabentext, nicht auf diesen
// Kasten -- aber ein Auge sieht den Unterschied zwischen zwei Ladebildschirmen sofort.
// Waehrend der Buchteil nachlaedt: der vorgerenderte Text, wenn diese Seite einen traegt, sonst
// „Wird geladen ...". Derselbe Text an derselben Stelle wie in `index.html` -- React ersetzt ihn,
// es verschiebt ihn nicht (`vorab.js`).
const Laden = () => vorab
  ? <div className="book-container" dangerouslySetInnerHTML={{__html: vorab.html}}/>
  : <div className="eidl-laden"><p>{terms.loading_wait}</p></div>;

class AppComponent extends React.Component {
  render() {
    if (this.props.route === "toc") {
      return <TableOfContents/>
    }

    return <Buch {...this.props}/>
  }
}

export const App = connect(
  state => ({
    ...state.book,
  }),
)(AppComponent);
