import traceback

from python_runner import PyodideRunner

import core.translation as t


class EnhancedRunner(PyodideRunner):
    def execute(self, code_obj, mode=None, snoop_config=None):
        if mode == "birdseye":
            from core.runner.birdseye import exec_birdseye

            exec_birdseye(self)
        else:
            if mode == "snoop":
                import core.runner.snoop  # noqa # set up internal_directories
            super().execute(code_obj, mode=mode, snoop_config={"color": True})

    def pre_run(self, source_code, mode="exec", top_level_await=False):
        self.console.abbruch = None
        return super().pre_run(source_code, mode=mode, top_level_await=top_level_await)

    def serialize_traceback(self, exc):
        if isinstance(exc, KeyboardInterrupt):
            raise

        # Fuer den Grader: das Programm ist abgebrochen, und wo. Ohne das meldete er danach
        # „Variable `h` fehlt" mit dem Tipp zur Gross- und Kleinschreibung -- in Strang A, Runde 2
        # (19.11.2026) dreimal unabhaengig, jedes Mal nach einem Absturz weiter oben.
        zeile = None
        tb = exc.__traceback__
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == self.filename:
                zeile = tb.tb_lineno
            tb = tb.tb_next
        self.console.abbruch = (type(exc).__name__, zeile)

        from .stack_data import format_traceback_stack_data, serializer

        serializer.filename = self.filename

        return {
            "text": format_traceback_stack_data(exc),
            "data": serializer.format_exception(exc),
        }

    def serialize_syntax_error(self, e):
        from core.runner.friendly_traceback import friendly_message

        lines = iter(traceback.format_exception(type(e), e, e.__traceback__))
        for line in lines:
            if line.strip().startswith(f'File "{self.filename}"'):
                break
        text = f"""\
{''.join(lines).rstrip()}
{t.Terms.syntax_error_at_line} {e.lineno}
"""

        return {
            "text": text,
            "friendly": friendly_message(e, double_newline=False)
        }
