// EiDL, 18.11.2026 (Stufe B): hier stand `import Worker from "worker-loader!./Worker.js"`, die
// Inline-Schreibweise von webpack. Vites Entsprechung ist das Suffix `?worker`: es liefert
// denselben Konstruktor, also bleibt `new Worker()` unten unveraendert. Gebuendelt wird er seit
// dem 19.11.2026 als **Modul-Worker** (`worker.format: "es"` in vite.config.js): Pyodide 314
// lehnt klassische Worker ab ("Classic web workers are not supported"). Bis dahin war es genau
// andersherum begruendet, und beides war zu seiner Zeit richtig.
import Worker from "./Worker.js?worker";
import {makeChannel} from "sync-message";
import * as Comlink from 'comlink';
import {PyodideClient} from "pyodide-worker-runner";

const channel = makeChannel({serviceWorker: {scope: "/eidl/"}});

// Erst auf Anfrage (27.11.2026): Pyodide laedt erst mit dem Fokus im Code-Editor.
// Bis dahin entstand der Client beim Import, und `SyncClient` startet im Konstruktor den
// Worker, der sofort rund 40 MB laedt -- auch bei jemandem, der nur liest. `RunCode.js` ruft
// `rechenumgebung()` beim Fokus auf den Editor und vor jedem Lauf.
let client = null;
export function rechenumgebung() {
  if (!client) client = new PyodideClient(() => new Worker(), channel);
  return client;
}
export const rechenumgebungGestartet = () => client !== null;

export async function runCodeTask(entry, outputCallback, inputCallback) {
  let running = true;

  function wrappedOutputCallback(...args) {
    if (running) {
      outputCallback(...args);
    }
  }

  try {
    const taskClient = rechenumgebung();
    return await taskClient.call(
      taskClient.workerProxy.runCode,
      entry,
      Comlink.proxy(wrappedOutputCallback),
      Comlink.proxy(inputCallback),
    );
  } catch (e) {
    if (e.type === "InterruptError") {
      return {
        interrupted: true,
        error: null,
        passed: false,
        message_sections: [],
      }
    }
    throw e;
  } finally {
    running = false;
  }
}
