// Das Buch: Aufgabentext, Editor, Terminal, Assistent, Menue.
//
// WARUM DIESE DATEI SEIT DEM 18.11.2026 GETRENNT IST (Verschlankung Stufe 2). Bis dahin stand
// alles in `App.js`, und `App.js` entschied in seiner `render`-Methode zwischen
// Inhaltsverzeichnis und Buch. Die Entscheidung fiel also zur Laufzeit, der **Bauplan** kannte
// sie nicht: wer das Inhaltsverzeichnis aufrief -- eine Liste von zwoelf Links --, lud den
// vollstaendigen Editorkomplex mit. Gemessen am zwanzigsten Deploy: `ace-builds` 946 810 Byte
// Quelltext (36 % des Buendels), dazu `diff-match-patch` (78 052) und `fast-equals` (31 000),
// die niemand importiert hat -- sie kommen ueber `react-ace`.
//
// Jetzt haengt dieser Teil an einem `import()` in `App.js` und wird geholt, wenn eine Buchseite
// ihn braucht. Dass das Ergebnis gleich aussieht, zeigt der Bildvergleich; dass es gleich
// *funktioniert*, zeigen die elf Proben, die alle durch diese Oberflaeche gehen.
//
// Die Blaetter bleiben in `App.js`. Nicht aus Bequemlichkeit: Vite macht aus dem CSS eines
// nachgeladenen Brockens eine **zweite** Datei unter `static/css/`, und `vite.config.js` gibt
// dort jedem Blatt den Namen `main.[hash].css`. Zwei Dateien mit demselben Namensschema waeren
// nicht falsch, aber `aus_einem_guss.js` zaehlt die Blaetter der Seite, und ein Blatt, das erst
// nach dem ersten Bild erscheint, ist eine Quelle fuer Flackern. Ein Blatt, eine Entscheidung.
import React from 'react';
import Terminal from './shell/Terminal';
import {
  addSpecialMessage,
  bookSetState,
  bookState,
  closeSpecialMessage,
  currentPage,
  currentStep,
  currentStepName,
  disableLogin,
  logEvent,
  movePage,
  moveStep,
  openAssessment,
  postCodeEntry,
  setDeveloperMode,
  setEditorContent,
  signOut,
  specialHash,
  zuSchritt,
  zurAktuellenAufgabe,
} from "./book/store";
import {ModLeiste, ModSchritt, modAktiv} from "./eidl/Moderation";
import {Fenster} from "./Fenster";
// Ohne `react-ace` seit dem 19.11.2026 (Verschlankung Stufe 3, Punkt 2): `./AceFeld` bindet
// `ace-builds` direkt ein und laedt dort auch Python-Modus und Monokai.
import AceEditor from "./AceFeld";
import Collapsible from 'react-collapsible';
// Die Symbole kommen seit dem 18.11.2026 aus `./symbole` statt aus drei FontAwesome-Paketen;
// `./Symbol` zeichnet sie mit derselben Ausgabe. Begruendung und Messung in `src/Symbol.jsx`.
import {FontAwesomeIcon} from './Symbol'
import {
  faBars, faBug, faCog, faCompress, faExpand, faListOl, faPlay, faQuestionCircle,
  faSignOutAlt, faStop, faUserGraduate,
} from "./symbole";
import {HintsAssistant} from "./Hints";
import Toggle from 'react-toggle'
import {ErrorBoundary, FeedbackMenuButton} from "./Feedback";
import birdseyeIcon from "./img/birdseye_icon.png";
import languageIcon from "./img/language.png";
import {interrupt, runCode, starteRechenumgebung, terminalRef} from "./RunCode";
import firebase from "firebase/app";
import Fusszeile from "./Fusszeile";
import HeaderLoginInfo from "./components/HeaderLoginInfo";
import terms from "./terms.json"
import {vorabFuer} from "./vorab";
import _ from "lodash";
import {otherVisibleLanguages} from "./languages";


const EditorButtons = (
  {
    disabled,
    showBirdseye,
    showEditor,
    showPythonTutor,
    showSnoop,
    showQuestionButton,
    running,
  }) =>
  <div className={"editor-buttons " + (showEditor ? "" : "invisible")}>
    {
      running ?
        <button
          className="btn btn-danger"
          onClick={() => interrupt()}
        >
          <FontAwesomeIcon icon={faStop}/> {terms.stop}
        </button>
        :
        <button
          disabled={disabled}
          className="btn btn-primary"
          data-role="run"
          onClick={() => runCode({source: "editor"})}
        >
          <FontAwesomeIcon icon={faPlay}/> {terms.run}
        </button>
    }

    {" "}

    {showSnoop &&
      <button
        disabled={disabled || running}
        className="btn btn-success"
        onClick={() => runCode({source: "snoop"})}
      >
        <FontAwesomeIcon icon={faBug}/> <span style={{fontFamily: "monospace"}}>snoop</span>
      </button>}

    {" "}

    {showPythonTutor &&
      <button
        disabled={disabled || running}
        className="btn btn-success"
        onClick={() => {
          runCode({source: "pythontutor"});
          let code = bookState.editorContent;
          if (code.includes("assert_equal") && !code.includes("def assert_equal(")) {
            code = 'def assert_equal(actual, expected):\n' +
              '    if actual == expected:\n' +
              '        print("OK")\n' +
              '    else:\n' +
              '        print(f"Error! {repr(actual)} != {repr(expected)}")\n\n\n' + code;
          }
          window.open(
            'https://pythontutor.com/iframe-embed.html#code=' +
            encodeURIComponent(code) +
            '&codeDivHeight=600' +
            '&codeDivWidth=600' +
            '&cumulative=false' +
            '&curInstr=0' +
            '&heapPrimitives=false' +
            '&origin=opt-frontend.js' +
            '&py=3' +
            '&rawInputLstJSON=%5B%5D' +
            '&textReferences=false',
          );
        }}
      >
        <FontAwesomeIcon icon={faUserGraduate}/> Python Tutor
      </button>}

    {" "}

    {showBirdseye &&
      <button
        disabled={disabled || running}
        className="btn btn-success"
        onClick={() => runCode({source: "birdseye"})}
      >
        <img
          src={birdseyeIcon}
          width={20}
          height={20}
          alt="birdseye logo"
          style={{position: "relative", top: "-2px"}}
        />
        <span style={{fontFamily: "monospace"}}> birdseye</span>
      </button>}

    {" "}

    {showQuestionButton && !disabled &&
      <a className="btn btn-success"
         href={"#question"}>
        <FontAwesomeIcon icon={faQuestionCircle}/> {terms.ask_for_help}
      </a>}
  </div>;

const Editor = ({readOnly, value}) => {
  const editorRef = React.useRef(null);
  const containerRef = React.useRef(null);
  React.useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    // ResizeObserver calls editor.resize() whenever the container size changes
    const observer = new ResizeObserver(() => {
      if (editorRef.current) {
        editorRef.current.resize();
      }
    });
    observer.observe(container);
    return () => observer.disconnect();
  }, []);
  return (
    // Fokus auf den Editor startet Pyodide (27.11.2026). `onFocus` blubbert in React,
    // faengt also das Eingabefeld von Ace und den Rahmen, auf dem die Tastatur zuerst landet.
    <div className="editor" ref={containerRef} onFocus={starteRechenumgebung}>
      <AceEditor
        mode="python"
        theme="monokai"
        onChange={setEditorContent}
        onLoad={(editor) => {
          editorRef.current = editor;
          editor.renderer.setScrollMargin(10);
          editor.renderer.setPadding(10);
          // EiDL (18.11.2026, zweite Runde): Ace sagt seine Tastaturhinweise auf Englisch an
          // („Editor content, press Enter to start editing"), auch auf einer deutschen Seite.
          // Der vorgesehene Weg waere `config.setMessages`, aber das warnt in der Konsole fuer
          // **jeden** Schluessel, den man nicht uebersetzt -- und das sind alle anderen. Also
          // werden die zwei Beschriftungen gesetzt, die man hier tatsaechlich hoert. Dass Ace
          // sie stehen laesst, misst `eidl/e2e/barrierefreiheit.js`; ohne diese Messung waere es
          // eine Behauptung ueber fremden Code.
          editor.renderer.scroller?.setAttribute("aria-label", terms.editor_content_aria);
          editor.renderer.$gutter?.setAttribute("aria-label", terms.editor_gutter_aria);
        }}
        value={value}
        name="editor"
        height="100%"
        width="100%"
        fontSize="0.9375rem"
        setOptions={{
          fontFamily: "monospace",
          showPrintMargin: false,
          // EiDL (18.11.2026, zweite Runde): **Tastaturfalle**, gemessen an der ausgelieferten
          // Seite -- im Editor fuehrten Tab, Shift+Tab und Esc+Tab alle wieder in den Editor, und
          // in 25 Tabulatorspruengen war die Python-Konsole nicht zu erreichen. Das ist WCAG
          // 2.1.2 „Keine Tastaturfalle", Stufe A: wer die Tastatur benutzt, kam nach dem Editor
          // weder weiter noch zurueck -- auch nicht an das Terminal, dessen Eingabezeile einen
          // Tag zuvor gerade erst beschriftet worden war. Ace kennt genau dafuer diese Option
          // (hier 1.45.2): Tab verlaesst den Editor, **Enter** beginnt das Bearbeiten,
          // **Escape** beendet es, und Ace sagt beides an.
          //
          // Der zweite AceEditor dieser Datei (im `QuestionWizard`) hat dieselbe Stelle und
          // bleibt unberuehrt: die Fragefunktion ist in diesem Fork aus, weil sie Firebase
          // braucht (`showQuestionButton = false`), sie wird nicht ausgeliefert, und keine Probe
          // koennte die Aenderung dort messen. Wer sie je einschaltet, setzt die Option mit.
          enableKeyboardAccessibility: true,
          // Lange Zeilen umbrechen statt abschneiden (27.11.2026): Auf dem Telefon passen bei
          // 390 px rund 34 Zeichen in eine Zeile, und schon der erste Kommentar im Geruest von 1.1
          // endete mitten im Wort, ohne Hinweis, dass man seitlich wischen kann. Ein umbrochener
          // Rest steht eingerueckt unter seiner Zeile und traegt keine eigene Zeilennummer.
          wrap: true,
          // Das Eingabefeld selbst hiess fuer Vorlesestimmen und Agenten nur „Cursor at row 8“,
          // Aces englischer Standard (27.11.2026, drittes SEO-Audit). Ace stellt diesen Namen vor
          // seine Zeilenangabe.
          textInputAriaLabel: terms.editor_input_aria,
        }}
        readOnly={readOnly}
      />
    </div>
  );
};

const Shell = () =>
  <Terminal
    onCommand={(cmd) => runCode({code: cmd, source: "shell"})}
    // EiDL (18.11.2026): Das Eingabefeld der Konsole hat keine sichtbare Beschriftung -- es ist
    // ein randloses `input` hinter einem `>>>`. Der Name kommt darum von hier; `Terminal.jsx`
    // liegt als Abschrift im Repo (shell/README.txt), also ist das keine Fremdaenderung.
    inputAriaLabel={terms.terminal_input}
    stdoutAriaLabel={terms.terminal_output}
    ladetext={terms.rechenumgebung_laedt}
    ladefehler={terms.rechenumgebung_fehler}
    ref={terminalRef}
  />

const Messages = (
  {
    messageSections,
  }) => {
  const nonEmptySections = messageSections.filter(section => section?.messages?.length);
  if (!nonEmptySections.length) {
    return <p dangerouslySetInnerHTML={{__html: terms.assessment_description}}/>;
  }
  return nonEmptySections.map((section) => {
    if (section.type === "passed_tests") {
      return <div key={section.type} className="card alert alert-success" style={{padding: 0}}>
        <div className="card-body">
          <details>
            <summary>
              {_.template(terms.assessment_passed_tests)({ num: section.messages.length })}
            </summary>
            <br/>
            <SectionMessages section={section}/>
          </details>
        </div>
      </div>
    } else if (section.type === "messages") {
      return <div key={section.type}>
        <SectionMessages section={section}/>
      </div>;
    } else {
      return <div key={section.type}>
        <div className="alert alert-warning">
          {terms.assessment_lint}
        </div>
        <SectionMessages section={section}/>
      </div>
    }
  });
}

const SectionMessages = ({section}) => {
  return section.messages.map((message, index) =>
    <div key={index}>
      <div dangerouslySetInnerHTML={{__html: message}} className={`assistant-${section.type}-message`}/>
      {index !== section.messages.length - 1 && <hr/>}
    </div>
  )
}

// Usability-Durchgang 001, Befund 7: nach bestandenem Schritt sagte nichts, dass er bestanden ist
// (gemessen am 13.11.2026: eine 3 s lange hellgelbe Blende, sonst kein Wort), und die Hinweise des
// Schritts waren danach unerreichbar -- der Assistant haengt immer am *aktuellen* Schritt.
//
// Seit dem 27.11.2026 (drittes SEO-Audit, SXO 3) springt die Seite nach dem Bestehen hierher und nicht mehr zur naechsten Aufgabe:
// auf dem Telefon standen „Geschafft“ und Auflösung sonst ganz ueber dem Sichtfeld. Weiter geht
// es mit dem Knopf am Ende, und nur am zuletzt bestandenen Schritt.
const nummerDerAufgabe = (text) => (/class="aufgabe-nr">([0-9.]+)</.exec(text || "") || [])[1];

const PassedStep = ({part, index, naechster}) =>
  <div className="step-passed" id={`bestanden-${index}`}>
    <span className="step-passed-badge">&#10003; {terms.step_passed}</span>
    {/* Die Auflösung erst nach dem Bestehen (27.11.2026, Maßstab für Aufgabentexte): was
        vorher als Motivation vor der Aufgabe stand und ihr die Pointe nahm. */}
    {part.aufloesung &&
    <div className="aufloesung markdown-body" dangerouslySetInnerHTML={{__html: part.aufloesung}}/>}
    {part.hints && part.hints.length > 0 &&
    <details className="step-passed-hints">
      <summary>{terms.earlier_hints}</summary>
      {part.hints.map((hint, i) =>
        <div className="markdown-body hint-body" key={i} dangerouslySetInnerHTML={{__html: hint}}/>
      )}
    </details>}
    {naechster &&
    <p className="eidl-weiter">
      <button type="button" className="btn btn-primary" onClick={() => zuSchritt(index + 1)}>
        {nummerDerAufgabe(naechster.text)
          ? _.template(terms.weiter_zu)({nr: nummerDerAufgabe(naechster.text)})
          : terms.weiter}
      </button>
    </p>}
  </div>

// Was eine Vorlesestimme von der Rueckmeldung mitbekommt (EiDL, 18.11.2026, zweite Runde).
//
// Gemessen am selben Tag an der ausgelieferten Seite: die Kursseite hatte **keine einzige**
// Live-Region. Wer seinen Code ausfuehrt, bekommt eine drei Sekunden lange hellgelbe Blende
// (Usability-Befund 7, siehe `PassedStep`) oder einen roten Punkt an einer **zugeklappten** Box.
// Beides ist fuer eine Vorlesestimme still: sie liest, was unter dem Cursor steht, und von einer
// Aenderung anderswo im Dokument erfaehrt sie nur ueber `aria-live`. Damit war das Herzstueck
// dieses Kurses -- die Antwort auf „habe ich es richtig gemacht?" -- nicht hoerbar.
//
// Diese Zeile steht unsichtbar im Dokument (`.eidl-nur-vorlesen`, nicht `display: none`, denn
// das waere auch fuer die Stimme weg) und wird vorgelesen, sobald sich ihr Text aendert.
// `polite` wartet, bis die Stimme gerade nichts anderes sagt; `atomic` laesst sie den ganzen
// Satz lesen und nicht nur das geaenderte Wort.
//
// Angesagt wird, was die Studierende wissen muss, und zwar in dieser Reihenfolge: ob der Schritt
// bestanden ist, und was der Grader zu sagen hat. Der Text kommt aus denselben Meldungen, die
// die Box zeigt -- das Markup faellt weg, weil eine Stimme kein `<code>` liest.
const nurText = (html) => {
  try {
    return new DOMParser().parseFromString(html, "text/html").body.textContent.trim();
  } catch (e) {
    return String(html).replace(/<[^>]*>/g, " ").trim();
  }
};

const Vorlesemeldung = ({messageSections, stepIndex}) => {
  const [text, setText] = React.useState("");
  const vorigerSchritt = React.useRef(stepIndex);
  const vorigeMeldungen = React.useRef("");

  React.useEffect(() => {
    // `passed_tests` ist die zugeklappte „immerhin N Pruefungen bestanden"-Liste; sie sagt nichts
    // darueber, was zu tun ist, und wuerde die Ansage nur lang machen.
    const meldungen = (messageSections || [])
      .filter((abschnitt) => abschnitt.type !== "passed_tests" && abschnitt.messages?.length)
      .flatMap((abschnitt) => abschnitt.messages)
      .map(nurText)
      .filter(Boolean)
      .join(" ");

    const bestanden = stepIndex > vorigerSchritt.current;
    if (bestanden) {
      setText(`${terms.step_passed_spoken} ${meldungen}`.trim());
    } else if (meldungen && meldungen !== vorigeMeldungen.current) {
      setText(meldungen);
    }
    vorigerSchritt.current = stepIndex;
    vorigeMeldungen.current = meldungen;
  }, [stepIndex, messageSections]);

  return <div className="eidl-nur-vorlesen" role="status" aria-live="polite" aria-atomic="true">{text}</div>;
};

const Assistant = (assistant) => {
  const {messageSections, step, lastSeenMessageSections} = assistant;
  if (!step.requirements) {
    return null;
  }
  const newMessages = messageSections.some((section) => {
    if (section.type === "passed_tests" || !section.messages.length) {
      return false;
    }
    const lastSeenSection = lastSeenMessageSections.find(s => s.type === section.type);
    return section.messages.some((message) => !lastSeenSection?.messages.includes(message));
  });
  return <div className="assistant accordion">
    <Collapsible classParentString="assistant-requirements card"
                 contentInnerClassName="assistant-content card-body"
                 trigger={<span className="card-header">
                   {terms.requirements}
                 </span>}
    >
      <p>
        {terms.requirements_description}
      </p>
      <ul>
        {step.requirements.map((requirement, index) =>
          <li key={index}>
            <Requirement requirement={requirement}/>
          </li>
        )}
      </ul>
    </Collapsible>
    <Collapsible onOpening={openAssessment}
                 onClosing={() => bookSetState("assessmentOpen", false)}
                 classParentString="assistant-assessment card"
                 contentInnerClassName="assistant-content card-body"
                 trigger={<span className="card-header">
                   {terms.assessment} &nbsp;
                   {newMessages && <span className="badge badge-pill badge-danger">{terms.new}</span>}
                 </span>}
    >
      <Messages {...{messageSections}}/>
    </Collapsible>
    <Collapsible classParentString="assistant-hints card"
                 contentInnerClassName="assistant-content card-body"
                 trigger={<span className="card-header">
                   {terms.hints_and_solution}
                 </span>}
    >
      <HintsAssistant {...assistant}/>
    </Collapsible>
  </div>
    ;
}

const Requirement = (
  {
    requirement,
  }) => {
  let text;
  switch (requirement.type) {
    case "verbatim":
      text = terms.verbatim;
      break;
    case "exercise":
      text = terms.exercise_requirement;
      break;
    case "program_in_text":
      text = terms.program_in_text;
      break;
    case "function_exercise":
      text = _.template(terms.function_exercise)(requirement);
      break;
    case "function_exercise_goal":
      text = _.template(terms.function_exercise_goal)(requirement);
      break;
    case "exercise_stdin":
      text = terms.exercise_stdin;
      break;
    case "non_function_exercise":
      if (!requirement.inputs.trim()) {
        text = terms.no_input_variables;
      } else {
        text = _.template(terms.non_function_exercise)(requirement);
      }
      break;
    default:
      text = requirement.message;
      break;
  }
  return <div className="assistant-requirement" dangerouslySetInnerHTML={{__html: text}}/>
}

const QuestionWizard = (
  {
    messages,
    requestExpectedOutput,
    expectedOutput,
  }) =>
  <>
    <h1>{terms.question_wizard}</h1>
    <div dangerouslySetInnerHTML={{__html: terms.question_wizard_intro}}/>
    <hr/>
    {requestExpectedOutput && <>
      <div dangerouslySetInnerHTML={{__html: terms.question_wizard_expected_output}}/>
      <AceEditor
        onChange={value => bookSetState("questionWizard.expectedOutput", value)}
        theme={"monokai"}
        onLoad={(editor) => {
          editor.renderer.setScrollMargin(10);
          editor.renderer.setPadding(10);
        }}
        width="100%"
        height="15em"
        value={expectedOutput}
        name="expectedOutput"
        fontSize="0.9375rem"
        setOptions={{
          fontFamily: "monospace",
          showPrintMargin: false,
        }}
      />
      <hr/>
    </>
    }
    {messages.map((message, index) =>
      <div key={index}>
        <Markdown html={message} copyFunc={text => navigator.clipboard.writeText(text)}/>
        <hr/>
      </div>
    )}
  </>

const Markdown = (
  {
    html,
    copyFunc,
  }) =>
  <div dangerouslySetInnerHTML={{__html: html}}
       onClick={(event) => {
         // https://stackoverflow.com/questions/54109790/how-to-add-onclick-event-to-a-string-rendered-by-dangerouslysetinnerhtml-in-reac
         const button = event.target.closest("button");
         if (button && event.currentTarget.contains(button) && button.classList.contains("copy-button")) {
           const codeElement = button.closest("code");
           let codeText = codeElement.textContent;
           codeText = codeText.substring(0, codeText.length - 1 - button.textContent.length);
           copyFunc(codeText);
         }
       }}
  />

// Fokus nach dem Seitenwechsel (22.11.2026, Prüfung gegen Modern Web Guidance): „Vorige/Nächste Seite"
// verschwindet mit dem Wechsel, und der Fokus fiel auf `body` -- wer mit Tastatur oder
// Vorlesestimme unterwegs ist, stand danach nirgends. Jetzt geht er auf die Ueberschrift des neuen
// Kapitels, aber nur nach diesen beiden Knoepfen: beim ersten Laden oder ueber das
// Inhaltsverzeichnis gehoert er nicht verschoben.
let fokusAufUeberschrift = false;
const seiteWechseln = (delta) => {
  fokusAufUeberschrift = true;
  movePage(delta);
};

// Wozu das Kapitel gehoert und von wem (27.11.2026, drittes SEO-Audit, Inhalt N-1 und SXO 1):
// dieselbe Zeile wie im vorgerenderten HTML (`vorrendern.mjs`, `kopfzeile`). Bis dahin stand sie
// nur ohne JavaScript; mit JavaScript nannte keine Kapitelseite Vorlesung oder Autor, und wer
// ueber eine Suche kam, las im ersten Bildschirm nicht, dass es kostenlos und ohne Konto geht.
const Kopfzeile = ({page}) => {
  const n = (page.steps || []).filter((s) => s.text?.includes('class="aufgabe-titel"')).length;
  if (!n) return null;
  return <p className="eidl-kopf">
    {n} Aufgaben zur Vorlesung <em>Einführung in Deep Learning</em>
    {process.env.EIDL_AUTOR && <> von <a href="/ueber/#autor">{process.env.EIDL_AUTOR}</a></>},
    kostenlos und ohne Konto.
  </p>;
};

const CourseText = (
  {
    user,
    step,
    page,
    pages,
    assistant,
  }) => {
  const ueberschrift = React.useRef(null);
  React.useEffect(() => {
    if (fokusAufUeberschrift && ueberschrift.current) {
      fokusAufUeberschrift = false;
      ueberschrift.current.focus();
    }
  }, [page.slug]);
  // Ein Link auf eine spaetere Aufgabe (`#aufgabe-1-5`, aus llms.txt, einer Suche oder einem
  // Querverweis) zeigte bis zum 27.11.2026 die aktuelle Aufgabe, und die verlinkte blieb
  // unsichtbar. Jetzt steht sie lesbar da, mit dem Hinweis, wann sie freigegeben wird (drittes
  // SEO-Audit). Die Aufgaben dazwischen bleiben verborgen.
  const anker = bookState.aufgabenanker;
  const ziel = anker ? page.steps.findIndex((s) => s.text?.includes(`id="${anker}"`)) : -1;
  const vorschau = ziel > step.index && !modAktiv ? ziel : -1;
  const aktuelleNr = nummerDerAufgabe(page.steps[step.index]?.text);
  return <>
    <h1 ref={ueberschrift} tabIndex={-1} dangerouslySetInnerHTML={{__html: page.title}}/>
    <Kopfzeile page={page}/>
    {/* In der Moderation (`?mod=1`) sind alle Aufgaben der Seite sichtbar -- sonst liessen sich nur
        die schon bestandenen bearbeiten. */}
    {page.steps.map((part, index) =>
      <div
        key={index}
        id={`step-text-${index}`}
        className={index > 0 ? 'pt-3' : ''}
        style={index > step.index && !modAktiv && index !== vorschau ? {display: 'none'} : {}}
      >
        {index === vorschau &&
          <div className="eidl-vorschau" role="note">
            <p>{_.template(terms.vorschau_hinweis)({nr: aktuelleNr || ""})}</p>
            <button type="button" className="btn btn-primary" onClick={zurAktuellenAufgabe}>
              {_.template(terms.zur_aktuellen)({nr: aktuelleNr || ""})}
            </button>
          </div>}
        <Markdown html={part.text} copyFunc={text => bookSetState("editorContent", text)}/>
        {index < step.index &&
          <PassedStep part={part} index={index}
                      naechster={index === step.index - 1 ? page.steps[index + 1] : null}/>}
        <ModSchritt name={part.name}/>
        <hr style={{ margin: '0' }}/>
      </div>
    )}
      <Vorlesemeldung messageSections={assistant.messageSections} stepIndex={step.index}/>
      <Assistant {...assistant} step={step}/>
    <ModLeiste/>
    {/* pt-3 is Bootstrap's helper class. Shorthand for padding-top: 1rem. Available classes are pt-{1-5} */}
    <div className='pt-3'>
      {page.index > 0 &&
      <button className="btn btn-primary previous-button"
              onClick={() => seiteWechseln(-1)}>
        {terms.previous}
      </button>}
      {" "}
      {page.index < Object.keys(pages).length - 1 && step.index === page.steps.length - 1 &&
      <button className="btn btn-success next-button"
              onClick={() => seiteWechseln(+1)}>
        {terms.next}
      </button>}
    </div>
    <br/>
    {
      user.developerMode && <StepButtons/>
    }
  </>;
}

// Der Rahmen, den `App.js` nachlaedt. Er ist wortgleich das, was dort bis zum 18.11.2026 im
// `else`-Zweig von `AppComponent.render` stand.
export default function Buch(props) {
  return <div className="book-container">
    <NavBar user={props.user}/>
    <ErrorBoundary canGiveFeedback>
      <AppMain {...props}/>
    </ErrorBoundary>
  </div>
}

function NavBar({user}) {
  // Mit Namen (27.11.2026, drittes SEO-Audit): ohne ihn standen zwei Navigationen im Baum, eine
  // davon namenlos; die andere ist „Weitere Seiten“ (`Fusszeile.js`).
  return <nav className="navbar navbar-expand-lg navbar-light bg-light" aria-label="Kurs">
        <span className="nav-item">
          <MenuPopup user={user}/>
        </span>
    <span className="nav-item navbar-text">
          <HeaderLoginInfo email={user.email}/>
        </span>
    <a className="nav-item nav-link" href="#toc">
      <FontAwesomeIcon icon={faListOl}/> {terms.table_of_contents}
    </a>
  </nav>;
}

function AppMain(
  {
    editorContent,
    assistant,
    specialMessages,
    questionWizard,
    pages,
    user,
    route,
    previousRoute,
    running,
  }) {
  const isQuestionWizard = route === "question";
  const fullIde = route === "ide";

  const page = currentPage();
  const step = currentStep();

  // EiDL: Editor immer an. snoop/birdseye instrumentieren den Code tief (für Tensor-Code ungeeignet),
  // Python Tutor schickt den Code an einen externen Dienst und kennt torch nicht, die Fragefunktion
  // braucht Firebase – alles aus.
  let showEditor = false, showSnoop = false, showPythonTutor = false, showBirdseye = false, showQuestionButton = false;
  if (fullIde || isQuestionWizard || step.text.length) {
    showEditor = true;
  }

  // EiDL (18.11.2026): Solange `pages.json` nicht geladen ist, liefert `currentPage()` den
  // Platzhalter aus `book/store.js` -- Titel „Wird geladen …", ein Schritt mit `text: ""`. Damit
  // malte die App den ganzen Buchrahmen mit leeren Kaesten und sprang danach. Gemessen an der
  // ausgelieferten Seite bei 412 px Breite: **ein** Sprung, CLS 0,3876, bei etwa 620 ms, und er
  // hat zwei Ursachen auf einmal:
  //
  //   * Der Platzhaltertitel ist in der schmalen Spalte zweizeilig (91 px), der echte Titel
  //     einzeilig (51 px) -- alles darunter rutscht um 40 px nach oben.
  //   * `step.text` ist leer, also ist `showEditor` falsch, das Terminal bekommt `height: 100%`
  //     und faellt danach auf die 49 % aus `main.scss` zurueck: 432 px nach unten.
  //
  // Platz reservieren hilft nicht, weil die Hoehe des Aufgabentexts je Seite anders ist (hier
  // 1 444 px). Also wird der Rahmen gar nicht gemalt: diese Ansicht wird *ersetzt*. Entfernte
  // Elemente sind kein Sprung, die danach gemalten sind neu, und die Leiste darueber steht
  // `fixed` und hat sich auch vorher nicht bewegt. Gemessen bleibt davon CLS 0.
  //
  // Die Bedingung fragt den Platzhalter selbst ab, weil `isLoaded()` in `book/store.js` nicht
  // ausgefuehrt wird -- und sie fragt ihn am Namen ab, nicht an `step.text.length`: ein echter
  // Schritt mit leerem Text waere sonst dasselbe wie „noch nichts da".
  const laedtNoch = page.slug === "loading_placeholder";
  if (laedtNoch) {
    // Seit dem Vorrendern (Stufe 3, Punkt 4) steht hier der fertige Text, wenn die Seite einen
    // traegt und er fuer das verlangte Kapitel gilt (`vorab.js`). Auch das ist ein Ersetzen und
    // kein Verschieben; `display: contents` laesst die Huelle aus dem Layout heraus, sodass
    // `.book-text` wie in `index.html` direkt im Buchrahmen steht.
    const v = vorabFuer(user.pageSlug);
    if (v) {
      return <div style={{display: "contents"}} dangerouslySetInnerHTML={{__html: v.html}}/>;
    }
    return <div className="eidl-laden"><p>{terms.loading_wait}</p></div>;
  }

  return <>
    {/* `<main>` seit dem 22.11.2026 (Prüfung gegen Modern Web Guidance): die Kursseite hatte kein
        Hauptlandmark, eine Vorlesestimme konnte nicht zum Text springen. Dieselbe Form steht in
        `vorrendern.mjs`, sonst waere das Ersetzen des vorgerenderten Texts ein Sprung. */}
    {!fullIde &&
      <main className="book-text markdown-body">
        {isQuestionWizard ?
          <QuestionWizard {...questionWizard}/>
          :
          <div onCopy={checkCopy}>
            <CourseText
              {...{
                assistant,
                user,
                step,
                page,
                pages,
              }}/>
          </div>
        }
        {/* EiDL (18.11.2026): die Fusszeile steht am Ende der Textspalte und nicht am Ende des
            Dokuments -- das Dokument ist hier genau fensterhoch und scrollt nicht, eine Zeile
            darunter waere also entweder unerreichbar oder sie naehme dem Editor Hoehe weg. Die
            Textspalte scrollt, und ihr Ende ist die Stelle, an der ein Lesender ohnehin ankommt.
            Bis hierher fuehrte von der Kursseite ueberhaupt nur ein Weg fort, naemlich zum
            Inhaltsverzeichnis; Impressum und Datenschutz waren erst von dort aus erreichbar. */}
        <Fusszeile aktuell="/eidl/" ort="breit" stand={page.stand}/>
      </main>

    }

    <EditorButtons {...{
      showBirdseye,
      showEditor,
      showSnoop,
      showPythonTutor,
      showQuestionButton,
      disabled: false,   // war `cantUseEditor` -- die Vorhersage-Auswahl ist weg (18.11.2026)
      running,
    }}/>

    <div className={`ide ide-${fullIde ? 'full' : 'half'}`}>
      <div className="editor-and-terminal">
        {showEditor &&
          <Editor value={editorContent} readOnly={false}/> 
        }
        <div className="terminal" style={{height: showEditor ? undefined : "100%"}}>
          <Shell/>
        </div>
      </div>
    </div>

    {/* EiDL (18.11.2026): wie beim Menueknopf ein Name, und er haengt an der Richtung --
        der Link schaltet in beide Richtungen, das Symbol tut es auch. */}
    <a className="btn btn-primary full-ide-button"
       aria-label={fullIde ? terms.editor_normal : terms.editor_fullscreen}
       href={"#" + (!fullIde ? "ide" : (specialHash(previousRoute) ? previousRoute : page.slug))}>
      <FontAwesomeIcon icon={fullIde ? faCompress : faExpand}/>
    </a>

    {/* Auf dem Telefon (unter 48em) steht die Fusszeile hier, unter Editor und Konsole, und nicht
        am Ende der Textspalte: dort lag sie zwischen Aufgabe und Editor, und der Ausfuehren-Knopf
        kam erst rund 1 250 px tiefer (erstes SEO-Audit, Befund 13, 23.11.2026). `main.scss` zeigt
        je nach Breite genau eine der beiden. */}
    {!fullIde && <Fusszeile aktuell="/eidl/" ort="schmal" stand={page.stand}/>}

    {specialMessages.map((message, index) =>
      <Fenster
        key={index}
        offen
        onClose={() => closeSpecialMessage(index)}
        className="special-message-modal"
        label={terms.copy_warning_title}
        schliessen={terms.understood}
      >
        <SpecialMessageModal message={message}/>
      </Fenster>
    )}
  </>;
}

const StepButton = ({delta, label}) =>
  <button className={`btn btn-danger btn-sm button-${label.replace(" ", "-").toLowerCase()}`}
          onClick={() => {
            const entry = {skip_step: delta, page_slug: bookState.user.pageSlug, step_name: currentStepName()};
            postCodeEntry(entry);
            logEvent('skip_step', entry);
            moveStep(delta);
          }}>
    {label}
  </button>

const StepButtons = () =>
  <div style={{position: "fixed", bottom: 0}}>
    <StepButton delta={-1} label={terms.reverse_step}/>
    {" "}
    <StepButton delta={+1} label={terms.skip_step}/>
  </div>


// Das Menue (22.11.2026, statt `reactjs-popup`; Prüfung gegen Modern Web Guidance). Ein Knopf mit
// `aria-expanded` und eine Liste mit `hidden` -- das Muster „Aufklappen" aus Widely-Merkmalen.
// `popover` waere die kurze Form, ist aber nur Newly available und braeuchte einen Polyfill, den
// AGENTS.md ausschliesst. Vorher war der Inhalt `role="tooltip"`, der Ausloeser trug dauerhaft ein
// `aria-describedby` ins Leere, Esc gab den Fokus nicht zurueck, und weil die Liste am Ende von
// `body` hing, fuehrte Shift+Tab vom ersten Eintrag nicht zum Knopf. Jetzt steht sie direkt hinter
// ihm im Dokument. Zu geht sie mit Esc (Fokus zurueck auf den Knopf), mit einem Klick daneben und
// wenn der Fokus sie verlaesst.
const MenuPopup = ({user}) => {
  const [offen, setOffen] = React.useState(false);
  const [einstellungen, setEinstellungen] = React.useState(false);
  const huelle = React.useRef(null);
  const knopf = React.useRef(null);
  React.useEffect(() => {
    if (!offen) return undefined;
    const daneben = (e) => {
      if (huelle.current && !huelle.current.contains(e.target)) setOffen(false);
    };
    document.addEventListener("pointerdown", daneben);
    return () => document.removeEventListener("pointerdown", daneben);
  }, [offen]);
  return <span
    className="eidl-menue"
    ref={huelle}
    onKeyDown={(e) => {
      // Esc in einem offenen Fenster (Einstellungen) schliesst nur das Fenster; der Browser gibt
      // den Fokus dann an „Einstellungen" zurueck, und das Menue bleibt offen.
      if (e.key === "Escape" && offen && !e.target.closest("dialog")) {
        setOffen(false);
        knopf.current && knopf.current.focus();
      }
    }}
    onFocusOut={(e) => {
      if (offen && huelle.current && e.relatedTarget && !huelle.current.contains(e.relatedTarget)) setOffen(false);
    }}
  >
    {/* EiDL (18.11.2026): Der Knopf traegt nur ein Symbol, also braucht er einen Namen --
        ohne ihn liest eine Vorlesestimme „Schaltflaeche" und sonst nichts. */}
    <button ref={knopf} type="button" className="btn btn-sm btn-outline-secondary" aria-label={terms.menu}
            aria-expanded={offen} aria-controls="eidl-menue-liste" onClick={() => setOffen(!offen)}>
      <FontAwesomeIcon icon={faBars} size="lg"/>
    </button>
    <div id="eidl-menue-liste" className="menu-popup" hidden={!offen}>
      {!disableLogin &&
        <p>
          <button
            type="button"
            className="btn btn-danger"
            onClick={() => {
              setOffen(false);
              signOut();
              firebase.auth().signOut();
            }}
          >
            <FontAwesomeIcon icon={faSignOutAlt}/> {terms.sign_out}
          </button>
        </p>
      }
      <p>
        <button type="button" className="btn btn-primary" onClick={() => setEinstellungen(true)}>
          <FontAwesomeIcon icon={faCog}/> {terms.settings}
        </button>
      </p>
      <FeedbackMenuButton/>
      <p>
        <a href="/impressum/" className="btn btn-link">Impressum</a>
        <a href="/datenschutz/" className="btn btn-link">Datenschutz</a>
      </p>
      {
        otherVisibleLanguages.map(lang =>
          <p key={lang.code}>
            <a href={lang.url + "eidl/"} className="btn btn-link"
               style={{borderColor: "grey"}}>
              <img
                alt="language icon"
                src={languageIcon}
                width={24}
                height={24}
                style={{
                  display: "inline",
                  position: "relative",
                  top: "-2px",
                  left: "-2px",
                }}
              /> {lang.name}
            </a>
          </p>
        )
      }
    </div>
    {einstellungen &&
      <Fenster offen onClose={() => setEinstellungen(false)} className="settings-modal" titelId="eidl-einstellungen-titel"
               schliessen={terms.close}>
        <SettingsModal user={user}/>
      </Fenster>}
  </span>;
};


// Seit dem 22.11.2026 der Inhalt eines `<Fenster className="settings-modal">`; die Klasse sitzt am
// `<dialog>`, damit die Regeln in `main.scss` weiter greifen.
const SettingsModal = ({user}) => (
  <div>
    <h1 id="eidl-einstellungen-titel">{terms.settings}</h1>
    <br/>
    <label>
      <Toggle
        defaultChecked={user.developerMode}
        onChange={(e) => setDeveloperMode(e.target.checked)}
      />
      <b>{terms.developer_mode}</b>
    </label>

    <p>{terms.developer_mode_description}</p>
  </div>
)

const SpecialMessageModal = ({message}) => (
  <div>
    <div dangerouslySetInnerHTML={{__html: message}}/>
  </div>
);

const checkCopy = () => {
  const selection = document.getSelection();
  const codeElement = (node) => node.parentElement.closest("code");
  if (
    [...document.querySelectorAll(".book-text code")]
      .filter(node => selection.containsNode(node))
      .concat([
        codeElement(selection.anchorNode),
        codeElement(selection.focusNode),
      ])
      .some((node) => node && !node.classList.contains("copyable"))
  ) {
    addSpecialMessage(terms.copy_warning);
  }
}
