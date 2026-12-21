# Mitarbeiten

Dieses Repo ist **nicht** futurecoder, auch wenn es seine Historie trägt. Es ist die EiDL-Fassung:
eigener Aufgabenkorpus, eigener Build, eigene Auslieferung, Firebase aus. Der
[Beitragsleitfaden des Upstream](https://github.com/alexmojaki/futurecoder/blob/main/how_to_contribute.md)
beschreibt futurecoder.io — Discord, Issues, `poetry`, Firebase-Emulatoren. Davon gilt hier nichts.
Diese Datei stand bis zum 15.11.2026 in jener Fassung auch hier; wer sie braucht, findet sie in der
Historie oder beim Upstream.

## Lesereihenfolge

1. [`README.md`](README.md) — was das Projekt ist, was von wo kommt, welche Lizenz gilt.
2. [`eidl/README.md`](eidl/README.md) — der Korpus und seine Werkzeuge, mit dem Aufbau einer Aufgabe.

Die Arbeitsnotizen (Umbau, Regeln für Aufgabentexte, Audits, Änderungsprotokoll) sind nicht Teil des
Repositorys; Kommentare nennen den Durchgang, aus dem eine Regel stammt, und sagen den Grund selbst.

## Der Arbeitsablauf

```bash
scripts/eidl_build.sh                      # ~15 min, macht alles: generieren, pytest, Frontend, Pyodide
SKIP_TESTS=1 scripts/eidl_build.sh         # schneller, aber dann prueft nichts die Aufgaben
```

Drei Stufen von Prüfungen, von schnell nach langsam:

| Stufe | Aufruf | Was sie sieht |
|---|---|---|
| Lint und Schritte | `.venv/bin/python -m pytest -q tests/test_linting.py tests/test_lint_meldungen.py tests/test_markdown_rendern.py tests/test_steps.py` | jede Aufgabe mit ihrer Musterlösung, in CPython; dazu die sieben Lint-Meldungsarten (§K) und die verschachtelten Hervorhebungen (§D). 46 Prüfungen am 17.11.2026 — `scripts/eidl_build.sh` zählt diese Dateien namentlich auf, eine neue läuft im Build erst, wenn sie dort steht |
| Echtes Pyodide | `node eidl/pyodide/test_core_tar.mjs` | dieselben Aufgaben in WebAssembly — findet, was nur dort bricht |
| Browser | `eidl/e2e/*.js` gegen `dist/` (siehe unten) | die fertige Seite: Bedienung, Kopfzeilen, Sicherheit |

Die Proben unter [`eidl/grader_proben/`](eidl/grader_proben/README.md) messen die Aufgabenprüfung
selbst (lässt eine hingeschriebene Konstante die Aufgabe bestehen?) und die Sicherungen im Build.
Die Browser-Proben brauchen Playwright über `NODE_PATH` und eine gebaute Seite:

```bash
EIDL_CSP="$(cat deploy/csp.txt)" python3 eidl/e2e/serve.py 8765 dist &
node eidl/e2e/e2e_browser.js http://127.0.0.1:8765 /tmp
```

## Regeln, die hier gelten

Jede davon hat einen Grund, der einmal gemessen wurde — und jede hat eine Prüfung, die fehlschlägt,
wenn man sie bricht. Das ist die eigentliche Regel des Projekts: **keine Zusage ohne Probe, die
fehlschlagen kann.** Eine Prüfung, die nicht fehlschlagen kann, ist schlimmer als keine, weil sie im
Log steht und „geprüft" sagt.

- **Aufgabeninhalte nicht stillschweigend ändern.** Texte, Musterlösungen und Prüfungen hängen am
  Skript der Vorlesung. Änderungen gehören berichtet, nicht nur committet.
- **Firebase bleibt aus.** `REACT_APP_DISABLE_FIREBASE=1`; der Build bricht sonst ab
  (`scripts/pruefe_firebase.py`). Die Datenschutzerklärung sagt, dass keine Daten das Gerät
  verlassen — das ist eine Zusage, keine Vorliebe.
- **Keine Zugriffsprotokolle.** Im Caddy-Block steht bewusst kein `log`-Block, weil die
  Datenschutzerklärung sagt, dass keine Protokolle geführt werden. Wer das ändert, ändert am selben
  Tag den Satz.
- **`'unsafe-eval'` bleibt in der CSP.** Das futurecoder-Bundle wertet Strings als JS aus; ohne
  startet die App nicht. Das ist der Preis für Python im Browser, keine Nachlässigkeit.
- **`Cross-Origin-Opener-Policy: same-origin` und `Cross-Origin-Embedder-Policy: require-corp`
  bleiben.** Ohne sie gibt es kein `SharedArrayBuffer`, und ohne das kein `input()` und keinen
  Stop-Knopf.
- **Der Server wird ausschließlich über ein eigenes Ansible-Repository verwaltet**, nie von Hand;
  dieses Repository liefert nur Dateien.
- **`DRY_RUN` wirkt, sobald es gesetzt ist**, auch `DRY_RUN=0`. Echte Läufe brauchen
  `env -u DRY_RUN`.
- **Studierendencode ist nicht eingesperrt.** Er läuft in Pyodide im Worker und erreicht über
  `js.eval` JavaScript. Was ihm entzogen ist (`caches`, `indexedDB`, `Worker`), ist einzeln
  entzogen und einzeln gemessen (`eidl/e2e/precache.js`) — keine Sandbox. Wer dort etwas hinzufügt,
  fügt die Probe dazu.

Commits sind deutsch und sagen, was jetzt wahr ist, nicht was getan wurde.

## Was nach oben gehen könnte

Der größte Teil dieses Repos taugt nicht für den Upstream: der Korpus ist EiDL-spezifisch, das
PyTorch-Rad im Worker ist ein Sonderweg, die deutsche Oberfläche gehört in dessen
Übersetzungssystem, und „Firebase aus, kein CDN, eigener Build" wären für futurecoder.io falsche
Entscheidungen. **Zwei Befunde sind aber nicht unsere, sondern seine** — sie betreffen
futurecoder.io und jeden anderen Fork genauso:

1. **Der stille Rückfall auf die Firebase-Konfiguration des ersten Eintrags**
   (`frontend/src/languages.js`). Jede Sprache ohne eigene `firebaseConfig` erbt die von
   futurecoder.io. Ein Fork, der mit eingeschaltetem Firebase baut, schreibt damit ohne Zutun in
   *dessen* Datenbank, mit anonymen Konten. Das ist auch für den Upstream ein Problem, nicht nur
   für uns. Unsere Fassung wirft stattdessen beim Laden, wenn Firebase an ist und die Konfiguration
   fehlt.
2. **Der Precache lässt sich aus Studierendencode überschreiben.** Code im Pyodide-Worker erreicht
   über `js.eval` `caches` und kann den Eintrag für `index.html` *und* den für
   `static/js/main.*.js` ersetzen. Letzteres braucht gar keine CSP-Lücke: eigener Code von eigener
   Herkunft ist erlaubt. Das überlebt Reloads, bis die Website-Daten gelöscht werden. Gemessen am
   15.11.2026 in der Sicherheitsprüfung; `eidl/e2e/precache.js` prüft die Sperre. Die Architektur
   ist bei futurecoder.io dieselbe.

Beides ist kein Pull Request zum Mitnehmen: Punkt 1 müsste im Upstream anders aussehen (er *will*
Firebase), und Punkt 2 gehört nicht als Vorlage-zum-Nachmachen in ein öffentliches Issue. Der Weg
wäre eine Meldung an Alex Hall per E-Mail, mit dem Angebot, danach einen Pull Request zu schreiben.
Entschieden ist das nicht — es steht hier, damit es nicht vergessen wird.

## Zu futurecoder selbst beitragen

Dafür ist dieses Repo der falsche Ort: Issues, Discord und Pull Requests liegen beim
[Upstream](https://github.com/alexmojaki/futurecoder). Sein Beitragsleitfaden erklärt den Aufbau
(Pyodide im Worker, `checker.py`, React/Redux, Firebase) — der gilt für den gemeinsamen Teil des
Codes weiterhin und ist die beste Einführung in das, was hier *nicht* von uns stammt.
