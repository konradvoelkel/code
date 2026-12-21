// Ersatz fuer `react-toggle` (Abhängigkeitsabbau, Stufe Q, 18.11.2026).
//
// Warum es das gibt: `react-toggle` 4.1.3 erklaert `react: ">= 15.3.0 < 19"` und ist seit
// Maerz 2023 unberuehrt -- die zweite der beiden Sperren gegen React 19. Benutzt wird es an
// **einer** Stelle: dem Schalter „Entwicklermodus" in den Einstellungen.
//
// Nachgebaut ist nur, was diese eine Stelle braucht: `defaultChecked` und `onChange` mit einem
// Ereignis, dessen `target.checked` den neuen Zustand traegt. Die Schalterfolie liegt dabei auf
// einem echten `<input type="checkbox">` -- nicht auf einem `<div>` mit `onClick` wie im
// Original. Das ist der Grund, warum der Ersatz kuerzer ist als das Paket: Tastaturbedienung,
// Fokus und Vorlesbarkeit kommen vom Element selbst, und `App.js` hat den Schalter ohnehin in ein
// `<label>` gestellt.
//
// Das Aussehen steht in `css/main.scss` unter `.eidl-toggle` (eigene Klassen, keine
// nachgebauten): rund 30 Zeilen statt der 141 der Paket-CSS, und ohne eine fremde Datei in den
// eigenen Quelltext zu kopieren -- das waere eine Lizenzfrage, die diese Aenderung nicht loesen
// will.
import React, {useState} from "react";

export default function Toggle({defaultChecked = false, disabled = false, onChange = () => {}}) {
  const [an, setAn] = useState(defaultChecked);
  return (
    <span className={`eidl-toggle${an ? " eidl-toggle--an" : ""}${disabled ? " eidl-toggle--aus" : ""}`}>
      <input
        type="checkbox"
        className="eidl-toggle__kasten"
        checked={an}
        disabled={disabled}
        onChange={(ereignis) => {
          setAn(ereignis.target.checked);
          onChange(ereignis);
        }}
      />
      <span className="eidl-toggle__bahn" aria-hidden="true"/>
      <span className="eidl-toggle__knopf" aria-hidden="true"/>
    </span>
  );
}
