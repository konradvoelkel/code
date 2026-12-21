// Der Editor, ohne `react-ace` (Verschlankung Stufe 3, Punkt 2).
//
// `react-ace` ist eine Huelle um `ace-builds` und zog zwei Pakete mit, die ausser ihr niemand
// braucht: `diff-match-patch` (fuer seinen Diff-Editor, den dieses Projekt nie benutzt hat) und
// `fast-equals` (fuer Tiefenvergleiche der Props). Was die Huelle hier tatsaechlich tat, steht
// unten, nachgelesen in `node_modules/react-ace/lib/ace.js` (Fassung im Lockfile) -- und zwar mit
// ihren STANDARDWERTEN, denn die hat niemand in `Buch.js` hingeschrieben, und ohne sie verhielte
// sich der Editor anders:
//
//   * `highlightActiveLine: true`, `tabSize: 4`, Randleiste an, kein Zeilenumbruch, Rand 0;
//   * nach dem ersten Wert der Cursor ans Ende (`navigateToFileEnd`);
//   * kommt ein neuer Wert VON AUSSEN (Kopierknopf, Schrittwechsel), wird er gesetzt, ohne
//     `onChange` auszuloesen, und die Auswahl bleibt, wo sie war (`silent`, `selection.toJSON`);
//   * das Element bekommt `id={name}` -- `#editor` lesen die Proben und `ui_befunde.js`
//     (`document.querySelector("#editor").env.editor`; `env` setzt `ace.edit` selbst).
//
// Nicht nachgebaut, weil niemand es benutzt: Platzhalter, Marker, Annotationen, Befehle,
// Tastaturbelegungen, Entprellen, Schatten-DOM. Kommt eines davon dazu, gehoert es hierher und
// nicht zurueck in eine Abhaengigkeit.
import React from "react";
import ace from "ace-builds/src-noconflict/ace";
import "ace-builds/src-noconflict/mode-python";
import "ace-builds/src-noconflict/theme-monokai";

export default function AceFeld(
  {
    name = "ace-editor",
    mode,
    theme,
    value,
    onChange,
    onLoad,
    readOnly = false,
    fontSize = 12,
    height = "500px",
    width = "500px",
    setOptions = {},
  }) {
  const element = React.useRef(null);
  const editor = React.useRef(null);
  const still = React.useRef(false);
  // Was der Editor zuletzt selbst gemeldet hat. Kommt genau das als `value` zurueck, ist es das
  // Echo des eigenen Tippens und wird nie zurueckgeschrieben (siehe unten, Preact).
  const gemeldet = React.useRef(null);
  // Die juengste `onChange`, ohne den Editor neu anzulegen, wenn sich die Funktion aendert.
  const meldung = React.useRef(onChange);
  meldung.current = onChange;

  React.useEffect(() => {
    const e = ace.edit(element.current);
    editor.current = e;
    e.renderer.setScrollMargin(0, 0, 0, 0);
    e.getSession().setMode(`ace/mode/${mode}`);
    e.setTheme(`ace/theme/${theme}`);
    e.setFontSize(typeof fontSize === "number" ? `${fontSize}px` : fontSize);
    e.getSession().setValue(value || "");
    e.navigateFileEnd();
    e.renderer.setShowGutter(true);
    e.getSession().setUseWrapMode(false);
    e.setShowPrintMargin(true);
    e.on("change", (ereignis) => {
      if (!still.current && meldung.current) {
        gemeldet.current = e.getValue();
        meldung.current(gemeldet.current, ereignis);
      }
    });
    e.setOptions({minLines: null, maxLines: null, readOnly, highlightActiveLine: true, tabSize: 4});
    e.setOptions(setOptions);
    // `textInputAriaLabel` setzt Ace nur als Wert; ins Eingabefeld kommt er erst mit der naechsten
    // Cursorbewegung. Bis dahin hiess das Feld weiter nur „Cursor at row 8“ (27.11.2026, gemessen).
    e.textInput?.setAriaLabel?.();
    if (onLoad) onLoad(e);
    e.resize();
    return () => {
      e.destroy();
      editor.current = null;
    };
    // Angelegt wird einmal; was sich danach aendert, stellen die beiden Effekte unten nach.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // `useLayoutEffect`, nicht `useEffect`, und das Echo wird uebergangen -- beides seit Preact
  // (Stufe 3, Punkt 1, 19.11.2026). Preact fuehrt `useEffect` erst nach dem Malen aus, im naechsten
  // Frame; React leert dieselben Effekte, bevor das naechste Tastenereignis verarbeitet wird. Beim
  // schnellen Tippen war der Editor also schon weiter, wenn hier der Wert des vorigen Tastendrucks
  // ankam, und `setValue` schrieb den alten Stand zurueck: aus „x = 41\nprint(x + 1)" wurde
  // „x =4pit()  )". Gemessen von `eidl/e2e/editor.js`, Punkt 1 -- unter React war er gruen.
  React.useLayoutEffect(() => {
    const e = editor.current;
    if (e && value != null && value !== gemeldet.current && e.getValue() !== value) {
      still.current = true;
      const auswahl = e.session.selection.toJSON();
      e.setValue(value, 1);
      e.session.selection.fromJSON(auswahl);
      still.current = false;
      // Nach einem Wert von aussen ist das alte Echo keines mehr: kaeme spaeter derselbe Text
      // noch einmal von aussen, wuerde er sonst uebergangen.
      gemeldet.current = null;
    }
  }, [value]);

  React.useEffect(() => {
    if (editor.current) editor.current.setReadOnly(!!readOnly);
  }, [readOnly]);

  return <div ref={element} id={name} style={{width, height}}/>;
}
