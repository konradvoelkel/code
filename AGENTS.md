# Hinweise für Agenten und Mitarbeitende

Die Projektdoku steht im [README](README.md) und unter [`eidl/`](eidl/README.md). Hier steht nur,
was beim Schreiben von Code für den Browser vorab gelten muss.

## Browser-Unterstützung

Entschieden am 22.11.2026 (nach der Prüfung gegen Modern Web Guidance):

- **Grundlage ist „Baseline Widely available“.** Was so weit unterstützt ist, wird ohne Rückfall benutzt.
- **„Newly available“ und „Limited availability“ nur als Verbesserung, deren Fehlen nichts kaputt
  macht**, und dann ohne eigenen Rückfall-Code. Beispiele: `text-wrap: balance`, `content: "·" / ""`
  mit der einfachen Zeile davor, `<meta name="text-scale">`.
- **Keine neuen Polyfill-Abhängigkeiten.** Verlangt ein Leitfaden eine (Popover, Invoker Commands,
  `closedby`), wird stattdessen eine Lösung aus Widely-Merkmalen gebaut: `<dialog>` mit
  `showModal()` per Ref, ein Menü als `<button aria-expanded>` mit `hidden`, das Schließen per
  Klick auf den Hintergrund als Klick-Handler am `<dialog>`.
- **Telefone sind Ziel der Kursseite**, also gilt das schmale Layout als Anforderung, nicht als Zugabe.
  Dasselbe Layout greift am Desktop bei 200 % Zoom (WCAG 1.4.10).

Geprüft wird gegen [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance);
zuletzt am 21.11.2026 gegen Commit `64a6d70`.
