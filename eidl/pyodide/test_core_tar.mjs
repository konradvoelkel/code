// Prüft das gebaute python_core-Tar in echtem Pyodide so, wie der futurecoder-Worker es lädt:
// numpy und das echte PyTorch laden (sqlite3 steckt seit Pyodide 314 in der Standardbibliothek), Tar entpacken,
// core.init_pyodide, dann check_entry für jeden Step mit der Musterlösung.
// Aufruf (aus dem Repo-Root):  node eidl/pyodide/test_core_tar.mjs [Filter-Substring ...]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const require = createRequire(path.join(root, "frontend", "noop.js"));
const { loadPyodide } = require("pyodide");

const t0 = performance.now();
// Dieselben Pakete und dasselbe PyTorch-Rad wie `frontend/src/Worker.js` (seit 20.11.2026), aus
// `frontend/public/pyodide/`, wo `scripts/fetch_pyodide_packages.sh` sie mit Hash ablegt. Der Name
// des Rads wird aus dem Worker gelesen, damit es nicht drei Stellen gibt.
const PYODIDE_DIR = path.join(root, "frontend/public/pyodide/");
const TORCH_RAD = fs.readFileSync(path.join(root, "frontend/src/Worker.js"), "utf8")
  .match(/const TORCH_RAD = "([^"]+)"/)[1];
const py = await loadPyodide({ env: { HOME: "/home/pyodide" }, packageCacheDir: PYODIDE_DIR });
const fehler = [];
const melde = { messageCallback: () => {}, errorCallback: (m) => fehler.push(m) };
// Wie in frontend/src/Worker.js: ein Aufruf fuer alle fuenf Pakete.
await py.loadPackage(["numpy", "typing-extensions", "sympy", "mpmath", PYODIDE_DIR + TORCH_RAD], melde);
if (fehler.length) {
  console.error("Pakete nicht geladen:", fehler.join("; "));
  process.exit(2);
}
const tar = new Uint8Array(fs.readFileSync(path.join(root, "frontend/src/python_core.tar.load_by_url")));
py.unpackArchive(tar, "tar", { extractDir: "/tmp/core/" });
py.pyimport("sys").path.append("/tmp/core/");
try {
  py.pyimport("core.init_pyodide").init("en");
} catch (e) {
  console.error("init fehlgeschlagen:", e.message);
  process.exit(2);
}
console.log(`Laden + init: ${((performance.now() - t0) / 1000).toFixed(1)} s`);

py.globals.set("FILTER", process.argv.slice(2));
let out;
try {
out = await py.runPythonAsync(`
import time, json
from core.text import step_test_entries
from core.checker import check_entry
res = []
for page, step, substep, entry in step_test_entries():
    if FILTER and not any(f in step.__name__ for f in FILTER):
        continue
    t = time.perf_counter()
    r = check_entry(entry, lambda *a: None)
    msgs = [m for s in r.get("message_sections", []) for m in s["messages"]]
    res.append(dict(step=step.__name__, passed=r["passed"], s=round(time.perf_counter() - t, 2),
                    info=(r.get("error") or {}).get("details") if r.get("error") else (msgs[:1] or [r.get("output", "")[-200:]])))
json.dumps(res)
`);
} catch (e) {
  console.error("Lauf fehlgeschlagen:", e.message);
  process.exit(2);
}
const res = JSON.parse(out);
let ok = 0;
for (const r of res) {
  if (r.passed) ok++;
  else console.log("FAIL", r.step, r.s, JSON.stringify(r.info).slice(0, 400));
}
const zeiten = res.map((r) => r.s).sort((a, b) => a - b);
console.log(`${ok}/${res.length} bestanden; Median ${zeiten[Math.floor(zeiten.length / 2)]} s, Summe ${zeiten.reduce((a, b) => a + b, 0).toFixed(0)} s`);
console.log("langsamste:", res.sort((a, b) => b.s - a.s).slice(0, 5).map((r) => `${r.step} ${r.s}s`).join(", "));
process.exit(ok === res.length ? 0 : 1);
