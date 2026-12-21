// Ersatz fuer `react-beautiful-dnd` (Abhängigkeitsabbau §O, 17.11.2026).
//
// Warum es das gibt: Das Paket liefert das Ziehen und Ablegen fuer `Parsons` in `src/Hints.js` --
// die Aufgabenform, bei der man vorgegebene Codezeilen in die richtige Reihenfolge schiebt.
// futurecoder bietet sie an, wenn ein Schritt `solution.lines` traegt. In dieser Auslieferung
// traegt das **kein einziger** Schritt: gemessen an der ausgelieferten `pages.json`, 0 von 126
// (§M hatte dasselbe schon an 126 Schritten gezaehlt). Das Paket lag trotzdem mit 235,4 kB
// Quelltext im Bundle, denn die Importe stehen statisch im Modulkopf von `Hints.js`.
//
// Es ist ausserdem eine der drei Sperren gegen React 19: `react-beautiful-dnd` erklaert in seiner
// neuesten Fassung `react@<=18`. Dieser Ersatz nimmt die Sperre weg, ohne eine Upstream-Datei
// anzufassen -- `craco.config.js` leitet den Namen hierher um, wie bei Firebase und Sentry.
//
// Jeder Name hier ist eine Reissleine, kein Ersatzverhalten: wird doch eine dieser Komponenten
// gerendert, dann traegt ein Schritt `solution.lines`, und dann ist die Entscheidung falsch und
// nicht die Darstellung. Ein lauter Fehler in der Fehlergrenze (`sentry_aus.jsx`) ist besser als
// eine Aufgabe, bei der sich nichts ziehen laesst und niemand weiss, warum.
const MELDUNG =
  "[EiDL] Diese Aufgabe verlangt das Ziehen von Codezeilen (Parsons), und dafuer ist in dieser " +
  "Auslieferung kein Paket gebaut: react-beautiful-dnd ist durch src/dnd_aus.jsx ersetzt, weil " +
  "kein Schritt solution.lines traegt (Abhängigkeitsabbau §O). Wer diese Aufgabenform will, " +
  "nimmt die Umleitung in craco.config.js heraus und waehlt ein Paket, das React 19 kann.";

export const DragDropContext = () => {
  throw new Error(MELDUNG);
};

export const Droppable = () => {
  throw new Error(MELDUNG);
};

export const Draggable = () => {
  throw new Error(MELDUNG);
};
