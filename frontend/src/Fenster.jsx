// Modale Fenster mit dem eingebauten `<dialog>` statt `reactjs-popup` (22.11.2026;
// Prüfung gegen Modern Web Guidance, Punkt 6, und AGENTS.md „Browser-Unterstützung").
//
// Was das eingebaute Element von sich aus kann und `reactjs-popup` nachbaute oder gar nicht hatte:
// `showModal()` legt das Fenster in die oberste Ebene, macht den Rest der Seite `inert` (auch fuer
// den virtuellen Cursor einer Vorlesestimme), sagt das Fenster an, faengt den Fokus darin und gibt
// ihn beim Schliessen an den Ausloeser zurueck; Esc schliesst, auf Android auch die Zurueck-Geste.
// Alles Baseline Widely available.
//
// Was hier dazukommt, ohne neue Abhaengigkeit:
// - Schliessen per Klick auf den Hintergrund. Das eingebaute `closedby="any"` waere die kurze Form,
//   ist aber nur Limited available, und ohne es fehlte das Verhalten in Safari. Ein Klick auf
//   `::backdrop` kommt am `<dialog>` selbst an; liegt er ausserhalb seines Rechtecks, war es der
//   Hintergrund.
// - Ein sichtbarer Knopf zum Schliessen (der Leitfaden verlangt ihn, `reactjs-popup` hatte keinen).
// - Ein zugaenglicher Name: `aria-labelledby` auf die Ueberschrift, sonst `aria-label`.
import React, {useEffect, useRef} from "react";
import terms from "./terms.json";

export function Fenster({offen, onClose, className = "", titelId, label, schliessen = terms.close, children}) {
  const ref = useRef(null);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (offen && !d.open) d.showModal();
    if (!offen && d.open) d.close();
  }, [offen]);

  return (
    <dialog
      ref={ref}
      className={`eidl-fenster ${className}`.trim()}
      aria-labelledby={titelId}
      aria-label={titelId ? undefined : label}
      onClose={() => onClose && onClose()}
      onClick={(e) => {
        if (e.target !== ref.current) return;
        const r = ref.current.getBoundingClientRect();
        const draussen = e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        if (draussen) ref.current.close();
      }}
    >
      {children}
      <p className="eidl-fenster-fuss">
        <button type="button" className="btn btn-primary" autoFocus onClick={() => ref.current.close()}>
          {schliessen}
        </button>
      </p>
    </dialog>
  );
}

// Ein Knopf, der ein Fenster oeffnet. `knopf` bekommt die Funktion zum Oeffnen und gibt den Knopf
// zurueck; `children` darf eine Funktion sein und bekommt dann die zum Schliessen (wie die
// Render-Prop von `reactjs-popup`, damit `FeedbackModal` und die Anmeldung unveraendert bleiben).
export function FensterKnopf({knopf, children, ...rest}) {
  const [offen, setOffen] = React.useState(false);
  const zu = () => setOffen(false);
  return <>
    {knopf(() => setOffen(true))}
    {offen && <Fenster offen onClose={zu} {...rest}>
      {typeof children === "function" ? children(zu) : children}
    </Fenster>}
  </>;
}
