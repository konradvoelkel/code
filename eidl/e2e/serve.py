#!/usr/bin/env python3
"""Lokaler Testserver wie die Caddy-Konfiguration: COOP/COEP-Header, App unter /eidl/, 404-Seite.

    python eidl/e2e/serve.py [PORT] [DIST]   # DIST = Ordner mit eidl/ (Standard: frontend)
"""
import functools
import http.server
import os
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
DIST = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "../../frontend"))


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm",
                      ".mjs": "text/javascript", ".js": "text/javascript"}

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        if os.environ.get("EIDL_CSP"):
            self.send_header("Content-Security-Policy", os.environ["EIDL_CSP"])
        super().end_headers()

    def send_head(self):
        # Der Umzug /course/ -> /eidl/ (18.11.2026) steht in Caddy und nicht im Baum. Damit die
        # Proben gegen `dist/` dasselbe messen wie gegen den Server, steht er auch hier -- 301
        # wie dort, Query erhalten. `eidl/e2e/wegweiser.js` Punkt 4 prueft ihn; ohne diese Zeilen
        # waere dieser Punkt lokal gruen und live aussagelos, also gerade andersherum als gewollt.
        pfad, _, abfrage = self.path.partition("?")
        if pfad == "/course" or pfad.startswith("/course/"):
            ziel = "/eidl" + pfad[len("/course"):]
            if ziel == "/eidl":
                ziel = "/eidl/"
            self.send_response(301)
            self.send_header("Location", ziel + (("?" + abfrage) if abfrage else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        # Seit dem 22.11.2026 (Server-Repo B46) leitet Caddy `…/index.html` mit 308 auf das
        # Verzeichnis um, Query erhalten. Hier dasselbe, sonst waere `eidl/e2e/precache.js` lokal
        # gruen und live rot -- genau so ist es an dem Tag aufgefallen.
        if pfad.endswith("/index.html"):
            self.send_response(308)
            self.send_header("Location", pfad[: -len("index.html")] + (("?" + abfrage) if abfrage else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        # Seit dem 23.11.2026 hat Caddy unter /eidl/ keinen Rueckfall auf die Huelle mehr
        # (erstes SEO-Audit, Befund 3): was keine Datei ist, ist ein 404 mit /404.html. Hier
        # dasselbe -- mit dem alten Rueckfall waere jede Probe, die einen fehlenden Pfad erwartet,
        # lokal rot und live gruen.
        #
        # Und die vorkomprimierten Nachbarn unter /eidl/static/ (`precompressed zstd gzip` in
        # Caddy): liegt `<datei>.zst` oder `.gz` daneben und nimmt der Browser die Kodierung an,
        # kommt die. Python kann zstd nicht selbst; es liefert nur die fertige Datei aus.
        # Ein Verzeichnis ohne Schraegstrich: Caddys `file_server` leitet mit 308 um, Pythons
        # Server mit 301. Hier wie Caddy, sonst misst `wegweiser.js` Punkt 6 lokal etwas anderes.
        if not pfad.endswith("/") and os.path.isdir(self.translate_path(pfad)):
            self.send_response(308)
            self.send_header("Location", pfad + "/" + (("?" + abfrage) if abfrage else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        if pfad.startswith("/eidl/static/"):
            datei = self.translate_path(pfad)
            angenommen = self.headers.get("Accept-Encoding", "")
            for kodierung, endung in (("zstd", ".zst"), ("gzip", ".gz")):
                if kodierung in angenommen and os.path.isfile(datei) and os.path.isfile(datei + endung):
                    f = open(datei + endung, "rb")
                    self.send_response(200)
                    self.send_header("Content-Type", self.guess_type(datei))
                    self.send_header("Content-Encoding", kodierung)
                    self.send_header("Vary", "Accept-Encoding")
                    self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
                    self.end_headers()
                    return f
        return super().send_head()

    def send_error(self, code, message=None, explain=None):
        seite = os.path.join(DIST, "404.html")
        if code != 404 or not os.path.isfile(seite):
            return super().send_error(code, message, explain)
        with open(seite, "rb") as f:
            inhalt = f.read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(inhalt)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(inhalt)

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=DIST)).serve_forever()
