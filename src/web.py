"""Flask web UI for the Lab 06 FET bias and Q-point analyzer.

The app is server-rendered HTML with inline SVG charts and schematics. It uses
no client-side JavaScript and never hard-codes analysis results: every page is
built from ``bias_cases.analyze`` using the submitted input values.
"""

from pathlib import Path

from flask import Flask, jsonify, render_template, request

from src.bias_cases import CASE_ORDER, CASES, INPUT_SPECS, analyze
from src.charts import render_load_line_svg, render_transfer_bias_svg
from src.errors import InputError
from src.schematics import render_schematic

_ROOT = Path(__file__).resolve().parent.parent


def _results_context(case_id, result, form_values):
    return {
        "cases": [CASES[case_id] for case_id in CASE_ORDER],
        "case": CASES[case_id],
        "input_specs": INPUT_SPECS,
        "result": result,
        "form_values": form_values,
        "transfer_svg": render_transfer_bias_svg(result),
        "load_svg": render_load_line_svg(result),
        "schematic_svg": render_schematic(result),
        "error": None,
    }


def _error_context(message, case_id=None):
    return {
        "cases": [CASES[case_id] for case_id in CASE_ORDER],
        "case": CASES.get(case_id) if case_id in CASES else None,
        "input_specs": INPUT_SPECS,
        "result": None,
        "form_values": {},
        "transfer_svg": None,
        "load_svg": None,
        "schematic_svg": None,
        "error": message,
    }


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(_ROOT / "templates"),
        static_folder=str(_ROOT / "static"),
    )

    @app.template_filter("fmt")
    def fmt(value, digits=3):
        """Format a number with fixed decimals while keeping markup simple."""
        try:
            return "{:.{d}f}".format(float(value), d=int(digits))
        except (TypeError, ValueError):
            return str(value)

    def render_error(message, case_id=None, status=400):
        return (
            render_template("error.html", **_error_context(message, case_id)),
            status,
        )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/")
    def index():
        requested = request.args.get("case") or "EE02"
        if requested not in CASES:
            return render_error(
                "Unknown case {!r}; expected one of {}.".format(
                    requested, ", ".join(CASE_ORDER)
                )
            )
        result = analyze(requested, CASES[requested]["defaults"])
        form_values = {key: result["inputs"][key] for key in CASES[requested]["inputs"]}
        return render_template(
            "index.html", **_results_context(requested, result, form_values)
        )

    @app.post("/analyze")
    def analyze_case():
        case_id = request.form.get("case", "")
        if case_id not in CASES:
            return render_error(
                "Unknown case {!r}; expected one of {}.".format(
                    case_id, ", ".join(CASE_ORDER)
                )
            )
        raw_inputs = {
            key: request.form.get(key) for key in CASES[case_id]["inputs"]
        }
        try:
            result = analyze(case_id, raw_inputs)
        except InputError as error:
            return render_error(str(error), case_id=case_id, status=400)
        form_values = {
            key: result["inputs"][key] for key in CASES[case_id]["inputs"]
        }
        return render_template(
            "index.html", **_results_context(case_id, result, form_values)
        )

    return app
