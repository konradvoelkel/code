// Nur die elf lodash-Funktionen, die dieses Frontend benutzt
// (Abhängigkeitsabbau §O, 17.11.2026).
//
// Warum es das gibt: `import _ from "lodash"` holt den Index, und der lag mit **533,1 kB
// Quelltext in einem Modul** im Bundle -- gemessen an der Quelltextkarte. Benutzt werden davon
// elf Funktionen, gezaehlt ueber alle Dateien in `src/`:
//
//   template  7x   truncate 4x   includes 4x   get 3x   find 2x
//   entries   2x   omit     1x   memoize  1x   flatMapDeep 1x   debounce 1x   merge 1x
//
// Am 18.11.2026 nachgezaehlt und zwei Zeilen gestrichen: `flatMapDeep` kommt in `src/` gar
// nicht mehr vor, und `template` ist durch `src/vorlage.js` ersetzt (das groesste der 227
// lodash-Module, 10 936 Byte, plus sein Rattenschwanz).
//
// `merge` stand nicht in der ersten Zaehlung, und der Build hat es gefunden
// (`Attempted import error: 'merge' is not exported from 'lodash'`): es kommt nicht als `_.merge`,
// sondern als benannter Import in `src/frontendlib/redact.js`. Wer `_\.\w+` zaehlt, zaehlt die
// Haelfte -- dieselbe Falle wie beim Korpus-Durchgang, nur in JavaScript. Darum stehen unten
// **beide** Formen: der Standardexport fuer `import _ from "lodash"` und die Einzelnamen fuer
// `import {merge} from "lodash"`.
//
// Hier stehen sie als Einzelimporte (`lodash/get` statt `lodash`), also dieselben Dateien aus
// demselben Paket -- **keine neuen Abhaengigkeiten**. Die Einzelpakete (`lodash.get` und
// Geschwister) waeren der naheliegende, aber schlechtere Weg: sie sind seit Jahren unberuehrt und
// tragen eigene Schwachstellenbefunde.
//
// `craco.config.js` leitet den Namen `lodash` (nur ihn, nicht `lodash/...`) hierher um, damit die
// Upstream-Dateien unangetastet `import _ from "lodash"` schreiben koennen. Wer eine elfte
// Funktion braucht, ergaenzt sie hier -- und merkt es sofort, weil `_.<name> is not a function`
// beim ersten Aufruf kommt und nicht irgendwann still.
//
// `_.template` stand hier als das Beispiel dafuer, warum nichts von Hand nachgebaut ist: eine
// kleine Vorlagensprache mit eigenen Regeln fuer Maskierung, und die Oberflaechentexte sind
// dagegen geschrieben. Am 18.11.2026 nachgesehen, was die acht Aufrufstellen wirklich
// brauchen: ausschliesslich `${name}`. `translations/ui_de.json` enthaelt kein einziges `<%`.
// Also doch nachgebaut -- aber mit einer Probe, die die Annahme festhaelt
// (`tests/test_vorlage.py`), und nicht auf Verdacht. Der Rest bleibt lodash.
import debounce from "lodash/debounce";
import entries from "lodash/entries";
import find from "lodash/find";
import get from "lodash/get";
import includes from "lodash/includes";
import memoize from "lodash/memoize";
import merge from "lodash/merge";
import omit from "lodash/omit";
// `template` kommt seit dem 18.11.2026 nicht mehr aus lodash: `src/vorlage.js`
// kann das eine, was die acht Vorlagen brauchen. Begruendung dort.
import {vorlage as template} from "./vorlage";
import truncate from "lodash/truncate";

const _ = {
  debounce,
  entries,
  find,
  get,
  includes,
  memoize,
  merge,
  omit,
  template,
  truncate,
};

export default _;
export {
  debounce, entries, find, get, includes, memoize, merge, omit, template, truncate,
};
