#(CS50 final project policy).
# Replace this note with a description of what YOU changed or wrote.
"""Poltergeist web app.  Run:  flask --app app run   (then open http://127.0.0.1:5000)"""
import math
import os

from flask import Flask, abort, redirect, render_template, request, url_for
from markupsafe import Markup

from poltergeist import db, mutators
from poltergeist.engine import BADNESS, VERDICTS, haunt
from poltergeist.sandbox import PipelineLoadError

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO_DIR = os.path.join(HERE, "demos")
DEMOS = {"demo_flawed.py": "A pipeline that passes its own tests",
         "demo_hardened.py": "The same pipeline, hardened"}
VERDICT_LABELS = {"absorbed": "Absorbed", "quarantined": "Quarantined", "caught_loudly": "Caught loudly",
                  "crashed": "Crashed", "silent_wrong": "Silently wrong"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1_000_000  # 1 MB uploads

# Public mode (set POLTERGEIST_PUBLIC=1 when hosting online): only the bundled demos can run.
# The sandbox is not a security boundary, so strangers must never be able to upload code to a server.
PUBLIC = os.environ.get("POLTERGEIST_PUBLIC", "").lower() in ("1", "true", "yes")
REPO_URL = "https://github.com/DarkWaterReflection949/Poltergeist-1"


GHOST_SVG = ('<svg class="{cls}" viewBox="0 0 120 140" aria-hidden="true"><path fill="currentColor" '
             'd="M60 8C32 8 14 30 14 58v68l14-12 16 14 16-14 16 14 16-14 14 12V58C106 30 88 8 60 8z"/>'
             '<ellipse cx="45" cy="58" rx="7" ry="9" fill="#0d1517"/><ellipse cx="75" cy="58" rx="7" ry="9" fill="#0d1517"/>'
             '<ellipse cx="60" cy="86" rx="6" ry="8" fill="#0d1517"/></svg>')


def ghost(cls=""):
    """The Poltergeist logo as inline SVG, usable from any template."""
    return Markup(GHOST_SVG.format(cls=cls))


@app.context_processor
def helpers():
    return {"labels": VERDICT_LABELS, "verdicts": VERDICTS, "registry": mutators.REGISTRY, "ghost": ghost,
            "public": PUBLIC, "repo_url": REPO_URL}


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


@app.get("/")
def index():
    return render_template("index.html", demos=DEMOS, error=None)


@app.post("/run")
def run():
    try:
        seed = int(request.form.get("seed", 1))
        rate = float(request.form.get("rate", 0.3))
        if not math.isfinite(rate):
            raise ValueError("Mutation rate must be a number between 0.05 and 0.6.")
        rate = min(max(rate, 0.05), 0.6)
        choice = request.form.get("pipeline", "demo_flawed.py")
        if choice in DEMOS:
            src, name = _read(os.path.join(DEMO_DIR, choice)), choice
        elif PUBLIC:
            raise ValueError("Uploading code is turned off in the online demo. "
                             "Download the project from GitHub to test your own pipeline.")
        else:
            upload = request.files.get("pipeline_file")
            if not upload or not upload.filename.endswith(".py"):
                raise ValueError("Choose a .py file that defines clean(rows).")
            src, name = upload.read().decode("utf-8-sig"), os.path.basename(upload.filename)
        data = None if PUBLIC else request.files.get("csv_file")
        if data and data.filename:
            text, csv_name = data.read().decode("utf-8-sig"), os.path.basename(data.filename)
        else:
            text, csv_name = _read(os.path.join(DEMO_DIR, "orders.csv")), "orders.csv"
        summary = haunt(src, text, pipeline_name=name, csv_name=csv_name, seed=seed, rate=rate)
    except (ValueError, UnicodeDecodeError, PipelineLoadError) as e:
        return render_template("index.html", demos=DEMOS, error=str(e)), 400
    return redirect(url_for("show_run", run_id=db.save_run(summary)))


@app.get("/run/<int:run_id>")
def show_run(run_id):
    run, results = db.get_run(run_id)
    if run is None:
        abort(404)
    counts = {v: sum(1 for r in results if r["verdict"] == v) for v in VERDICTS}
    results = sorted(results, key=lambda r: -BADNESS[r["verdict"]])  # worst problems first
    return render_template("run.html", run=run, results=results, counts=counts)


@app.get("/history")
def history():
    return render_template("history.html", runs=db.list_runs())


@app.get("/compare")
def compare():
    try:
        a, b = int(request.args["a"]), int(request.args["b"])
    except (KeyError, ValueError):
        return redirect(url_for("history"))
    (run_a, res_a), (run_b, res_b) = db.get_run(a), db.get_run(b)
    if run_a is None or run_b is None:
        abort(404)
    before = {r["mutator"]: r for r in res_a}
    after = {r["mutator"]: r for r in res_b}
    rows = []
    for name in list(before) + [n for n in after if n not in before]:
        va = before[name]["verdict"] if name in before else None
        vb = after[name]["verdict"] if name in after else None
        if va and vb:
            change = "fixed" if BADNESS[vb] < BADNESS[va] else "regressed" if BADNESS[vb] > BADNESS[va] else "same"
        else:
            change = "n/a"
        rows.append({"mutator": name, "a": va, "b": vb, "change": change})
    return render_template("compare.html", run_a=run_a, run_b=run_b, rows=rows)


@app.errorhandler(404)
def not_found(_):
    return render_template("index.html", demos=DEMOS, error="That page or run does not exist."), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
