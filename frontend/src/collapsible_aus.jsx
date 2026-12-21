// Ersatz fuer `react-collapsible` (Abhängigkeitsabbau, Stufe Q, 18.11.2026).
//
// Warum es das gibt: `react-collapsible` 2.10.0 erklaert `react: "~15 || ~16 || ~17 || ~18"` und
// ist seit Juni 2022 unberuehrt -- es ist eine der beiden Sperren gegen React 19 (die dritte,
// `react-beautiful-dnd`, ist seit Stufe O ein Stub). Statt auf eine neue Fassung zu warten, die es
// nicht gibt, steht die Aufklappbox jetzt hier: 60 Zeilen fuer drei Verwendungen in `App.js`
// (Anforderungen, Bewertung, Hinweise).
//
// **Das Markup ist nachgebaut und nicht neu erfunden**, denn das Aussehen haengt daran:
// `css/main.scss` formatiert `.card__trigger` samt `&.is-open` (der Pfeil, der sich dreht), und
// `App.js` reicht `classParentString="assistant-hints card"` herein -- also zwei Klassen auf
// einmal, und `${classParentString}__trigger` ergibt daraus `assistant-hints card__trigger`.
// Gelesen in `node_modules/react-collapsible/dist/index.js`, nicht geraten:
//
//   <div class="{parent} {className}">
//     <span class="{parent}__trigger {is-closed|is-open}" role="button" aria-expanded aria-controls>
//     <div class="{parent}__contentOuter {contentOuterClassName}" role="region" style="height…">
//       <div class="{parent}__contentInner {contentInnerClassName}">
//
// Auch die Hoehenanimation ist nachgebaut: zu zeigen ist `scrollHeight`, danach `auto` (damit
// spaeter wachsender Inhalt passt), beim Schliessen erst `scrollHeight`, dann im naechsten Bild 0.
// Ohne das springt der Inhalt auf, statt zu gleiten -- eine Aenderung, die Studierende sehen, und
// damit keine Wartung.
//
// **Vom Nachbau abgewichen am 22.11.2026** (Prüfung gegen Modern Web Guidance, Punkt 1), an drei Stellen:
// - Der Ausloeser ist ein `<button>` statt `<span role="button" tabIndex=0 onKeyPress>`. Enter und
//   Leertaste kommen damit vom Browser (Leertaste beim Loslassen, wie es sich gehoert), und
//   `onKeyPress` ist veraltet.
// - Der zugeklappte Inhalt ist `inert`. Vorher hatte er nur `height: 0` und `overflow: hidden`:
//   unsichtbar, aber mit Tab erreichbar und fuer die Vorlesestimme da -- wer durch die Seite
//   tabbte, landete auf „Hinweis anzeigen“ in einer Box, die zu war. `inert` ist Baseline seit
//   April 2023, also inzwischen Widely available.
// - `role="region"` ist weg: eine Region ohne Namen ist nur Laerm im Landmark-Menue.
// Weil ein `<button>` nur Phrasing-Inhalt haben darf, reichen die Aufrufer ihre Kopfzeile als
// `<span className="card-header">` herein; `main.scss` setzt sie auf `display: block`.
//
// Nachgebaut sind nur die Eigenschaften, die dieses Projekt benutzt: `classParentString`,
// `contentInnerClassName`, `trigger`, `onOpening`, `onClosing`. Wer eine weitere braucht,
// ergaenzt sie hier -- und merkt es sofort, weil sie sonst wirkungslos ist.
import React, {useCallback, useEffect, useRef, useState} from "react";

export default function Collapsible({
  classParentString = "Collapsible",
  className = "",
  openedClassName = "",
  contentOuterClassName = "",
  contentInnerClassName = "",
  trigger,
  triggerWhenOpen,
  transitionTime = 400,
  easing = "linear",
  open = false,
  onOpening = () => {},
  onClosing = () => {},
  children,
}) {
  const [offen, setOffen] = useState(open);
  const [hoehe, setHoehe] = useState(open ? "auto" : 0);
  const inner = useRef(null);
  const id = useRef(`collapsible-${Math.random().toString(36).slice(2)}`);

  // Beim Oeffnen von 0 auf die gemessene Hoehe, beim Schliessen von der gemessenen auf 0. Das
  // `requestAnimationFrame` beim Schliessen ist noetig, weil ein Uebergang von `auto` auf 0 nicht
  // animiert wird -- erst eine Zahl hinschreiben, dann im naechsten Bild die 0.
  useEffect(() => {
    const element = inner.current;
    if (!element) return undefined;
    if (offen) {
      setHoehe(element.scrollHeight);
      const timer = window.setTimeout(() => setHoehe("auto"), transitionTime);
      return () => window.clearTimeout(timer);
    }
    setHoehe(element.scrollHeight);
    const bild = window.requestAnimationFrame(() => setHoehe(0));
    return () => window.cancelAnimationFrame(bild);
  }, [offen, transitionTime]);

  const umschalten = useCallback((ereignis) => {
    ereignis.preventDefault();
    setOffen((war) => {
      if (war) onClosing(); else onOpening();
      return !war;
    });
  }, [onOpening, onClosing]);

  const zustand = offen ? "is-open" : "is-closed";
  return (
    <div className={`${classParentString} ${offen ? openedClassName : className}`.trim()}>
      <button
        type="button"
        className={`${classParentString}__trigger ${zustand}`.trim()}
        onClick={umschalten}
        aria-expanded={offen}
        aria-controls={id.current}
      >
        {offen && triggerWhenOpen !== undefined ? triggerWhenOpen : trigger}
      </button>
      <div
        id={id.current}
        className={`${classParentString}__contentOuter ${contentOuterClassName}`.trim()}
        style={{
          height: hoehe,
          overflow: hoehe === "auto" ? "visible" : "hidden",
          transition: `height ${transitionTime}ms ${easing}`,
        }}
        inert={!offen}
      >
        <div
          ref={inner}
          className={`${classParentString}__contentInner ${contentInnerClassName}`.trim()}
        >
          {children}
        </div>
      </div>
    </div>
  );
}
