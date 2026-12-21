/* Die Fusszeile der Kursseite und des Inhaltsverzeichnisses.
 *
 * Die Liste steht in `navigation.json` und nicht hier: dieselbe Datei baut auch die Fusszeile der
 * statischen Seiten (`deploy/site_texte.py`). Zwei Fassungen derselben Liste waere genau der
 * Zustand, den diese Datei beseitigt -- gemessen am 18.11.2026 hatte jede der vier Seiten eine
 * eigene, von Hand gepflegte Auswahl, und keine fuehrte zurueck zur Startseite.
 *
 * `aktuell` ist der Pfad der Seite, auf der die Zeile steht. Dieser Eintrag wird nicht verlinkt,
 * sondern als `aria-current="page"` ausgezeichnet: ein Link auf die Seite, auf der man schon ist,
 * kostet eine Vorlesestimme einen Tabulatorsprung und bringt niemandem etwas.
 */
import React from "react";
import navigation from "./navigation.json";

// `ort` (23.11.2026, erstes SEO-Audit, Befund 13): die Kursseite traegt die Zeile zweimal, am Ende
// der Textspalte (`breit`) und unter dem Editor (`schmal`), und `main.scss` zeigt je nach Breite
// genau eine. Die andere ist `display: none` und damit auch nicht im Zugaenglichkeitsbaum.
//
// `stand` (JJJJ-MM-TT, aus dem Buchindex; erstes SEO-Audit, Befund 11): wann die Aufgaben dieses
// Kapitels zuletzt geaendert wurden. Ein Absatz unter der Liste und kein Eintrag darin -- er ist
// kein Ziel.
const Fusszeile = ({aktuell, ort, stand}) => (
  <nav className={ort ? `eidl-fuss eidl-fuss-${ort}` : "eidl-fuss"} aria-label="Weitere Seiten">
    <ul>
      {navigation.seiten
        .filter((s) => s.fuss)
        .map((s) => (
          <li key={s.pfad}>
            {s.pfad === aktuell
              ? <span aria-current="page">{s.fuss}</span>
              : <a href={s.pfad}>{s.fuss}</a>}
          </li>
        ))}
      {navigation.skript && (
        <li>
          <a href={navigation.skript}>Skript</a>
        </li>
      )}
    </ul>
    {stand && <p className="eidl-stand">Stand: <time dateTime={stand}>{stand.split("-").reverse().join(".")}</time></p>}
  </nav>
);

export default Fusszeile;
