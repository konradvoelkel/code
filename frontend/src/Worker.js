/* eslint-disable */
// Otherwise webpack fails silently
// https://github.com/facebook/create-react-app/issues/8014

import * as Comlink from 'comlink';
import pythonCoreUrl from "./python_core.tar.load_by_url"
import {loadPyodide} from "pyodide";
import {
  loadPyodideAndPackage,
  makeRunnerCallback,
  pyodideExpose,
  PyodideFatalErrorReloader
} from "pyodide-worker-runner";

// EiDL: Pyodide und Pakete kommen aus dem eigenen Bundle (eidl/pyodide/), nicht vom CDN.
// Gerechnet wird mit PyTorch: dem WebAssembly-Rad von mmtftr/pyodide-pytorch, festgenagelt in
// `scripts/fetch_pyodide_packages.sh` (dort steht der Name ein zweites Mal, mit dem Hash;
// `eidl/pyodide/test_core_tar.mjs` liest ihn von hier).
const PYODIDE_URL = `${process.env.PUBLIC_URL}/pyodide/`;
const TORCH_RAD = "torch-2.13.0+pyodide314.0.2.r7-cp314-cp314-pyemscripten_2026_0_wasm32.whl";

// EiDL, Audit-Befund „Precache-Vergiftung" (13.11.2026, behoben 15.11.2026): Studierendencode laeuft
// in diesem Worker und erreicht ueber `js.eval` den vollen JS-Namensraum. Mit `caches` darin kann er
// Eintraege im Cache der Seite ersetzen -- gemessen am 15.11.2026: das HTML-Dokument durch eine
// eigene Antwort ohne CSP-Kopfzeile, und (schlimmer) `static/js/main.*.js` durch eigenen Code, der
// dann im Hauptdokument laeuft, ohne dass es dafuer eine CSP-Luecke braucht. Beides ueberlebt
// Reloads.
//
// Also wird der Zugriff hier entzogen, bevor irgendetwas anderes laeuft. Drei Feinheiten, alle
// gemessen und keine davon offensichtlich:
//   * `caches` liegt als Getter auf der Prototypkette von `self` (WorkerGlobalScope), nicht als
//     eigene Eigenschaft. `delete self.caches` allein nimmt ihn nicht weg; der Getter muss von dem
//     Objekt verschwinden, das ihn wirklich haelt.
//   * Eine eigene Eigenschaft mit `value: undefined` ist besser als ein werfender Getter: `typeof
//     caches` bleibt dann `"undefined"`, und Merkmalspruefungen in Pyodide/Emscripten sehen
//     schlicht nichts, statt eine Ausnahme zu bekommen.
//   * `Worker` geht mit. Sonst startet der Code einen verschachtelten Worker mit frischem
//     Namensraum -- und hat `caches` wieder. Die CSP deckt das inzwischen auch ab
//     (`worker-src 'self'` ohne `blob:`), aber zwei Linien sind hier billig.
// Was das *nicht* ist: eine Sandbox. Wer eigenen Code in diesem Worker ausfuehrt, hat weiter `fetch`
// auf die eigene Herkunft und die Verbindung zum Hauptfenster. Die Trennung waere eine eigene
// Origin fuer den Worker.
for (const name of ["caches", "indexedDB", "Worker", "SharedWorker"]) {
  for (let o = self; o; o = Object.getPrototypeOf(o)) {
    if (Object.prototype.hasOwnProperty.call(o, name)) {
      try {
        delete o[name];
      } catch (e) {
        console.warn(`[EiDL] ${name} liess sich nicht entfernen:`, e);
      }
    }
  }
  try {
    Object.defineProperty(self, name, {
      value: undefined,
      writable: false,
      configurable: false,
      enumerable: false,
    });
  } catch (e) {
    console.warn(`[EiDL] ${name} liess sich nicht ueberschreiben:`, e);
  }
}

async function eidlPyodideLoader() {
  const pyodide = await loadPyodide({
    indexURL: PYODIDE_URL,
    env: {HOME: "/home/pyodide"},
  });
  // `sqlite3` war bis Pyodide 0.26 ein eigenes Paket und ist seit 314 in der
  // Standardbibliothek (`python_stdlib.zip`). `loadPackage("sqlite3")` wirft dort
  // "No known package with name 'sqlite3'"; `import sqlite3` liefert SQLite 3.39.0.
  // Zu numpy kommen die drei Pakete, die PyTorch zum Training braucht (typing-extensions beim
  // Import, sympy mit mpmath beim ersten Optimierer), dann das Rad selbst. Laedt eines davon
  // nicht, soll der Start scheitern und nicht die erste Aufgabe: `errorCallback` sammelt, was
  // Pyodide sonst nur in die Konsole schreibt.
  //
  // Ein Aufruf und nicht zwei (22.11.2026, Prüfung gegen Modern Web Guidance, Punkt 10): Bis dahin kam das
  // Rad in einem zweiten `loadPackage` -- es wartete also, bis die vier anderen geladen waren,
  // obwohl es mit 27 MB das groesste Stueck ist und von ihnen nichts braucht, um geholt zu
  // werden. Ein Grund fuer die Reihenfolge stand nirgends. In einem Aufruf holt Pyodide alle fuenf
  // nebeneinander und laedt die Bibliotheken erst danach.
  const fehler = [];
  const melde = {messageCallback: () => {}, errorCallback: (m) => fehler.push(m)};
  await pyodide.loadPackage(["numpy", "typing-extensions", "sympy", "mpmath", PYODIDE_URL + TORCH_RAD], melde);
  if (fehler.length) {
    throw new Error(`[EiDL] Pakete nicht geladen: ${fehler.join("; ")}`);
  }
  return pyodide;
}

const reloader = new PyodideFatalErrorReloader(async () => {
  const pyodide = await loadPyodideAndPackage({url: pythonCoreUrl, format: "tar"}, eidlPyodideLoader);
  pyodide.pyimport("core.init_pyodide").init(process.env.REACT_APP_LANGUAGE);
  return pyodide;
});

let programCount = 1;

const runCode = pyodideExpose(
  async function (extras, entry, outputCallback, inputCallback) {
    let outputPromise;
    const callback = makeRunnerCallback(extras, {
      input: () => inputCallback(),
      output: (parts) => {
        outputPromise = outputCallback(parts);
      },
    });

    return await reloader.withPyodide(async (pyodide) => {
      const pyodide_worker_runner = pyodide.pyimport("pyodide_worker_runner");
      try {
        await pyodide_worker_runner.install_imports(entry.input);
      } catch (e) {
        console.error(e);
      }

      const checkerModule = pyodide.pyimport("core.checker");
      checkerModule.default_runner.set_filename(`/my_program_${programCount++}.py`)
      const result = checkerModule.check_entry(entry, callback);
      await outputPromise;
      return result.toJs({dict_converter: Object.fromEntries});
    });
  },
);

// Fuer die Ladeanzeige (27.11.2026): wartet, bis Pyodide samt Paketen geladen ist, und meldet,
// ob das gelang. Kein `pyodideExpose`, also kein Aufruf ueber den Kanal -- er darf neben einem
// laufenden `runCode` stehen und aendert den Zustand des Clients nicht.
async function bereit() {
  await reloader.pyodidePromise;
  return true;
}

Comlink.expose({runCode, bereit});
