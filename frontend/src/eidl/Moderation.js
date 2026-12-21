// Moderation, Stufe 1: Texte am Stück bearbeiten, ohne Server.
//
// `?mod=1` in der Adresse schaltet unter jeder Aufgabe Textareas für ihre Prosafelder frei. Die
// Änderungen liegen im localStorage dieses Browsers (nichts verlässt das Gerät), „Exportieren“ gibt
// eine JSON-Datei im Format `eidl-texte/1`. Die legt man entweder als `eidl/texte.json` ab -- dann
// überlagert sie der nächste Build -- oder schreibt sie mit `eidl/patch_korpus.py` in den Korpus.
//
// Was hier *nicht* passiert: die Seite setzt den Aufgabentext nicht neu zusammen. Das tut
// `core/eidl_steps.py::_text` beim Bauen, und zwar als einzige Stelle. Ein zweiter Zusammenbau in
// JavaScript wäre eine zweite Wahrheit, die irgendwann abweicht. Geänderte Felder sind deshalb
// markiert, aber der Text darüber bleibt der gebaute -- und die Leiste sagt das auch.
import React, {useEffect, useState} from "react";

const parameter = new URLSearchParams(window.location.search);
export const modAktiv = parameter.get("mod") === "1";

const SCHLUESSEL = "eidl_mod_texte";
const FORMAT = "eidl-texte/1";
const LISTENFELDER = ["hinweise"];

const BESCHRIFTUNG = {
  titel: "Titel",
  lernziel: "Lernziel – was man danach weiß",
  motivation: "Motivation – wozu das gut ist",
  aufgabe: "Aufgabe – ein Satz im Imperativ",
  gegeben: "Gegeben – nur nötig, wo keine Daten injiziert werden",
  skript: "Verweis ins Skript – Kapitel und Abschnitt",
  hinweise: "Hinweise – getrennt durch eine Zeile ---, vom Denkanstoß bis zum Gerüst",
};

let felder = null;        // Inhalt von eidl_felder.json
let ladefehler = null;
let aenderungen = {};     // {aufgaben-id: {feld: {alt, neu}}}
const horcher = new Set();

const melde = () => horcher.forEach((f) => f());

const gleich = (a, b) =>
  Array.isArray(a) || Array.isArray(b)
    ? JSON.stringify(a || []) === JSON.stringify(b || [])
    : (a || "") === (b || "");

// localStorage kann fehlen oder werfen (privates Fenster, gesperrte Website-Daten). Dann arbeitet
// die Moderation nur für diese Sitzung weiter, statt die Seite mitzunehmen.
const lade = () => {
  try {
    const roh = window.localStorage.getItem(SCHLUESSEL);
    const daten = roh ? JSON.parse(roh) : null;
    return daten && daten.format === FORMAT && daten.aenderungen ? daten.aenderungen : {};
  } catch (e) {
    return {};
  }
};

const sichere = () => {
  try {
    window.localStorage.setItem(SCHLUESSEL, JSON.stringify({format: FORMAT, aenderungen}));
  } catch (e) {
    // bewusst still: der Zustand im Speicher stimmt, nur das Überleben des Neuladens nicht
  }
};

// Listenfelder: die Elemente stehen durch eine eigene Zeile `---` getrennt. Bis zum 19.11.2026 war
// es „einer pro Zeile" -- seit Strang A, Runde 1 enden die Hinweisketten mit einem Codegeruest, und
// das ist mehrzeilig. Mit dem Zeilenumbruch als Trenner waere aus einem Geruest ein halbes Dutzend
// Hinweise geworden, und das Beschneiden jeder Zeile haette die Einrueckung des Codes zerstoert.
// Innerhalb eines Elements bleibt darum jede Zeile, wie sie ist; nur die Raender werden geputzt.
const TRENNER = "\n---\n";

export const alsText = (feld, wert) =>
  LISTENFELDER.includes(feld) ? (wert || []).join(TRENNER) : (wert || "");

export const ausText = (feld, text) =>
  LISTENFELDER.includes(feld)
    ? text.split(/\n-{3,}[ \t]*(?:\n|$)/).map((z) => z.replace(/^\s*\n|\s+$/g, "")).filter((z) => z.trim().length > 0)
    : text;

export const setzeFeld = (id, feld, basis, neu) => {
  const vorher = aenderungen[id] && aenderungen[id][feld];
  if (gleich(neu, basis) && !(vorher && !gleich(vorher.alt, basis))) {
    verwerfeFeld(id, feld);
    return;
  }
  // `alt` bleibt der Text, von dem aus bearbeitet wurde. Hat sich der Korpus seither geändert, soll
  // genau das auffallen -- in der Leiste und später in patch_korpus.py -- statt überschrieben zu werden.
  const alt = vorher ? vorher.alt : basis;
  aenderungen = {...aenderungen, [id]: {...(aenderungen[id] || {}), [feld]: {alt, neu}}};
  sichere();
  melde();
};

export const verwerfeFeld = (id, feld) => {
  if (!aenderungen[id] || !(feld in aenderungen[id])) return;
  const aufgabe = {...aenderungen[id]};
  delete aufgabe[feld];
  aenderungen = {...aenderungen};
  if (Object.keys(aufgabe).length) {
    aenderungen[id] = aufgabe;
  } else {
    delete aenderungen[id];
  }
  sichere();
  melde();
};

export const verwerfeAlles = () => {
  aenderungen = {};
  sichere();
  melde();
};

export const zahl = () =>
  Object.values(aenderungen).reduce((n, felderDerAufgabe) => n + Object.keys(felderDerAufgabe).length, 0);

export const alsDatei = () => ({
  format: FORMAT,
  erzeugt: new Date().toISOString(),
  woher: window.location.href,
  aenderungen: Object.entries(aenderungen).flatMap(([id, felderDerAufgabe]) =>
    Object.entries(felderDerAufgabe).map(([feld, {alt, neu}]) => ({id, feld, alt, neu}))
  ),
});

export const exportiere = () => {
  const text = JSON.stringify(alsDatei(), null, 1) + "\n";
  const name = `eidl_texte_${new Date().toISOString().slice(0, 10)}.json`;
  try {
    const url = URL.createObjectURL(new Blob([text], {type: "application/json"}));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  } catch (e) {
    // Der Download kann an der Content-Security-Policy oder an den Einstellungen scheitern. Deshalb
    // steht der Text immer auch zum Kopieren da -- ein Export, der nur manchmal geht, ist keiner.
  }
  return {text, name};
};

const ladeFelder = () => {
  if (!modAktiv || felder || ladefehler) return;
  fetch(`${process.env.PUBLIC_URL}/eidl_felder.json`, {cache: "no-store"})
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then((daten) => {
      if (daten.format !== "eidl-felder/1") throw new Error(`Format ${daten.format}`);
      felder = daten;
      melde();
    })
    .catch((e) => {
      ladefehler = String((e && e.message) || e);
      melde();
    });
};

if (modAktiv) {
  aenderungen = lade();
  ladeFelder();
}

const useMod = () => {
  const [, setZaehler] = useState(0);
  useEffect(() => {
    const f = () => setZaehler((n) => n + 1);
    horcher.add(f);
    // UND EINMAL SELBST NACHSEHEN, falls `eidl_felder.json` schon da war, bevor dieser Horcher
    // stand. `melde()` ruft nur die Horcher, die es in dem Augenblick gibt -- kommt die Datei
    // zwischen dem ersten Malen und diesem Effekt an, ruft es ins Leere, und die Leiste bleibt
    // auf „laedt …" stehen, obwohl `felder` gesetzt ist.
    //
    // Gefunden am 18.11.2026 von `eidl/e2e/moderation.js`, und zwar erst, als das Code-Splitting
    // die Reihenfolge umdrehte: vorher lag `Moderation.js` im ersten Brocken, lud die Felder
    // also lange vor den Aufgabentexten (415 kB), und die Kaesten wurden gemalt, als `felder`
    // schon stand. Seit der Buchteil nachgeladen wird, starten beide Ladevorgaenge zusammen --
    // und die kleine Datei gewinnt. Das Rennen lag die ganze Zeit hier; die Reihenfolge hat es
    // nur verdeckt. Kein Bildvergleich haette das gefunden: `?mod=1` steht auf keinem Bild.
    if (felder || ladefehler) {
      f();
    }
    return () => {
      horcher.delete(f);
    };
  }, []);
};

const ModFeld = ({id, feld, basis}) => {
  // Der getippte Text bleibt roh im Zustand: bei den Listenfeldern würde ein sofortiges
  // Hin-und-zurück-Wandeln die leere Zeile wegnehmen, die man gerade angefangen hat.
  const [rohtext, setRohtext] = useState(null);
  const eintrag = aenderungen[id] && aenderungen[id][feld];
  const veraltet = !!eintrag && !gleich(eintrag.alt, basis);
  const text = rohtext !== null ? rohtext : alsText(feld, eintrag ? eintrag.neu : basis);
  const zeilen = Math.min(16, Math.max(2, text.split("\n").length + Math.floor(text.length / 100)));
  return (
    <div className={`mod-feld${eintrag ? " mod-geaendert" : ""}`}>
      <div className="mod-name">
        <label htmlFor={`mod-${id}-${feld}`}>{BESCHRIFTUNG[feld] || feld}</label>
        {eintrag && (
          <button type="button" className="mod-zurueck" onClick={() => {
            setRohtext(null);
            verwerfeFeld(id, feld);
          }}>
            zurücksetzen
          </button>
        )}
        {veraltet && <span className="mod-warnung">Grundlage hat sich seit der Bearbeitung geändert</span>}
      </div>
      <textarea
        id={`mod-${id}-${feld}`}
        data-mod-feld={`${id}/${feld}`}
        rows={zeilen}
        spellCheck={true}
        value={text}
        onChange={(e) => {
          setRohtext(e.target.value);
          setzeFeld(id, feld, basis, ausText(feld, e.target.value));
        }}
      />
    </div>
  );
};

export const ModSchritt = ({name}) => {
  useMod();
  if (!modAktiv || !felder) return null;
  const aufgabe = felder.aufgaben[name];
  if (!aufgabe) return null;  // Einführungsseiten und Abschlusstexte kommen nicht aus dem Korpus
  return (
    <div className="mod-kasten" data-mod-aufgabe={aufgabe.id}>
      <div className="mod-kopf">
        Moderation · Aufgabe {aufgabe.id}
        <span className="mod-quelle">{aufgabe.quelle}</span>
      </div>
      {felder.felder.map((feld) => (
        <ModFeld key={feld} id={aufgabe.id} feld={feld} basis={aufgabe.felder[feld]}/>
      ))}
    </div>
  );
};

export const ModLeiste = () => {
  useMod();
  const [ausgabe, setAusgabe] = useState(null);
  if (!modAktiv) return null;
  const n = zahl();
  return (
    <div className="mod-leiste">
      <div className="mod-leiste-kopf">
        <strong>Moderation</strong>
        {ladefehler ? (
          <span className="mod-warnung">eidl_felder.json nicht geladen ({ladefehler}) – neu bauen</span>
        ) : !felder ? (
          <span>lädt …</span>
        ) : (
          <>
            <span data-mod-zahl={n}>{n === 1 ? "1 geändertes Feld" : `${n} geänderte Felder`}</span>
            <button type="button" className="btn btn-sm btn-primary" disabled={!n}
                    onClick={() => setAusgabe(exportiere())}>
              Exportieren
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" disabled={!n}
                    onClick={() => {
                      if (window.confirm(`${n === 1 ? "Die Änderung" : `Alle ${n} Änderungen`} verwerfen?`)) {
                        verwerfeAlles();
                        setAusgabe(null);
                      }
                    }}>
              Verwerfen
            </button>
          </>
        )}
      </div>
      {ausgabe && (
        <details className="mod-json" open>
          <summary>{ausgabe.name}</summary>
          <textarea readOnly rows={8} value={ausgabe.text} data-mod-export/>
          <button type="button" className="btn btn-sm btn-outline-secondary"
                  onClick={() => navigator.clipboard && navigator.clipboard.writeText(ausgabe.text)}>
            Kopieren
          </button>
          <p>
            Als <code>eidl/texte.json</code> ablegen und neu bauen, oder dauerhaft:{" "}
            <code>eidl/patch_korpus.py {ausgabe.name}</code>
          </p>
        </details>
      )}
      <p className="mod-hinweis">
        Der Text über den Feldern bleibt der gebaute – zusammengesetzt wird er beim Bauen, nicht hier.
        Sichtbar wird eine Änderung also erst im nächsten Build.
      </p>
    </div>
  );
};
