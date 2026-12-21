import {
  bookSetState,
  bookState,
  currentStep,
  currentStepName,
  loadedPromise,
  logEvent,
  moveStep,
  postCodeEntry,
  ranCode
} from "./book/store";
import _ from "lodash";
import {animateScroll} from "react-scroll";
import React from "react";
import * as Sentry from "@sentry/react";
import {wrapAsync} from "./frontendlib/sentry";
import {rechenumgebung, rechenumgebungGestartet, runCodeTask} from "./TaskClient";

export const terminalRef = React.createRef();

let pendingOutput = [];


function inputCallback() {
  bookSetState("processing", false);
  terminalRef.current?.focusTerminal();
}

export function interrupt() {
  if (rechenumgebungGestartet()) rechenumgebung().interrupt();
}

// Startet Pyodide, falls es noch nicht laeuft, und haelt `bookState.rechenumgebung` auf dem
// Laufenden: "aus" -> "laedt" -> "bereit" (oder "fehler"). Die Ladeanzeige im Terminal und
// `aria-busy` lesen diesen Zustand (27.11.2026, drittes SEO-Audit: 10 bis 28 s leeres Terminal).
export function starteRechenumgebung() {
  if (bookState.rechenumgebung !== "aus") return;
  bookSetState("rechenumgebung", "laedt");
  rechenumgebung().workerProxy.bereit().then(
    () => bookSetState("rechenumgebung", "bereit"),
    () => bookSetState("rechenumgebung", "fehler"),
  );
}

let finishedLastRun = Promise.resolve();
let finishedLastRunResolve = () => {};

export async function runCode(entry) {
  try {
    await _runCode(entry)
  } catch (e) {
    showInternalErrorOutput(`${e.name}: ${e.message}`);
    const {name, message, stack} = e;
    bookSetState("error", {name, message, stack});
    Sentry.captureException(e);
  }
}

export const _runCode = wrapAsync(async function runCode({code, source}) {
  const shell = source === "shell";
  starteRechenumgebung();
  const taskClient = rechenumgebung();
  if (shell) {
    if (taskClient.state === "awaitingMessage") {
      bookSetState("processing", true);
      try {
        await taskClient.writeMessage(code);
      } catch (e) {
        console.warn(e);
      }
      return;
    }
  } else {
    if (bookState.running) {
      interrupt();
      await finishedLastRun;
    }
    finishedLastRun = new Promise(r => finishedLastRunResolve = r);

    terminalRef.current.clearStdout();
  }

  pendingOutput = [];

  bookSetState("processing", true);
  bookSetState("running", true);

  await loadedPromise;

  const {route, user, questionWizard, editorContent, assistant: {numHints, requestingSolution}} = bookState;
  if (!shell && !code) {
    code = editorContent;
  }

  const entry = {
    input: code,
    source,
    page_slug: user.pageSlug,
    step_name: currentStepName(),
    question_wizard: route === "question",
    expected_output: questionWizard.expectedOutput,
  };

  function outputCallback(output_parts) {
    for (const part of output_parts) {
      part.codeSource = source;
    }
    if (!terminalRef.current) {
      pendingOutput.push(...output_parts);
    } else {
      showOutputParts(output_parts);
    }
  }

  let data;
  try {
    data = await runCodeTask(
      entry,
      outputCallback,
      inputCallback,
    );
  } finally {
    bookSetState("processing", false);
    bookSetState("running", false);
  }

  const {error} = data;

  const event = {
    code_source: entry.source,
    page_slug: entry.page_slug,
    step_name: entry.step_name,
    entry_passed: data.passed,
    has_error: Boolean(error),
    page_route: route,
    num_hints: numHints,
    requesting_solution: requestingSolution,
  };
  for (const section of data.message_sections || []) {
    event[`num_messages_${section.type}`] = section.messages.length;
  }
  logEvent('run_code', event);

  if (error) {
    bookSetState("error", {...error});
    showInternalErrorOutput(error.title);
    return;
  }

  // Hier stand der birdseye-Zweig: er schrieb das Objektarchiv in einen eigenen localforage-
  // Speicher und oeffnete `/eidl/birdseye/?call_id=…`. Beides ist tot, seit Stufe O die
  // birdseye-Oberflaeche aus dem Baum geworfen hat (2,03 MB) -- `showBirdseye` steht in `App.js`
  // fest auf `false`, und der Pfad antwortet mit 404. Am 18.11.2026 entfernt, zusammen mit der
  // Vorhersage-Auswahl, deren Zustand er als letzter noch las.

  ranCode(data);
  // Hier stand `if (!bookState.prediction.choices || !data.passed)`. `choices` war auf jedem
  // Schritt null, die Bedingung also immer wahr (18.11.2026).
  showCodeResult(data);
  terminalRef.current?.focusTerminal();

  finishedLastRunResolve();

  postCodeEntry({
    // entry,
    // result: {
    //   passed: data.passed,
    //   messageSections: data.message_sections?.map(section => ({
    //     type: section.type,
    //     messages: section.messages?.map(m => _.truncate(m, {length: 1000})),
    //   })),
    //   output: _.truncate(data.output, {length: 1000}),
    // },
  });
});

document.addEventListener('keydown', function (e) {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    runCode({source: "editor"});
  }
});

function showOutputParts(output_parts) {
  const terminal = terminalRef.current;
  if (!terminal) {
    setTimeout(() => showOutputParts(output_parts), 500);
    return;
  }
  terminal.pushToStdout(output_parts);
  animateScroll.scrollToBottom({duration: 0, container: terminal.terminalRoot.current});
}

// `birdseyeUrl` kam aus dem birdseye-Zweig, der am 18.11.2026 entfernt ist; damit kann das Feld
// nicht mehr gesetzt werden, und das Oeffnen des Fensters faellt mit weg.
export const showCodeResult = ({passed, message_sections}) => {
  // Der Grund fuer „nicht bestanden“ auch hier, unter der Ausgabe (27.11.2026, drittes SEO-Audit,
  // SXO 4): er stand nur in der zugeklappten Karte „Rückmeldung“, auf dem
  // Telefon ueber dem Editor und damit ausser Sicht -- man schaut nach dem Ausfuehren hierher.
  // Nur die Meldungen der Pruefung (`messages`); Stilhinweise bleiben in der Karte.
  const meldungen = (message_sections || [])
    .filter((s) => s.type === "messages")
    .flatMap((s) => s.messages || []);
  if (!passed && meldungen.length) {
    pendingOutput.push({type: 'rueckmeldung', meldungen});
  }
  pendingOutput.push({text: '>>> ', type: 'shell_prompt'});
  showOutputParts(pendingOutput);
  pendingOutput = [];
  // Auf dem Telefon steht das Terminal unter dem Editor und damit unter dem Bildschirmrand: den
  // Grund sah man erst nach dem Scrollen (gemessen am 27.11.2026, 390 × 844). `nearest` tut am
  // Desktop nichts, dort steht das Terminal neben dem Text und ist schon im Bild.
  if (!passed && meldungen.length) {
    setTimeout(() => document.querySelector(".eidl-terminal-rueckmeldung")
      ?.scrollIntoView({block: "nearest"}), 0);
  }

  if (passed) {
    moveStep(1);
  }
}

function showInternalErrorOutput(message) {
  showOutputParts([
    {text: `\n${message.trim()}\n\n`, type: 'internal_error'},
    {text: '', type: 'internal_error_explanation'},
    {text: '>>> ', type: 'shell_prompt'},
  ]);
}
