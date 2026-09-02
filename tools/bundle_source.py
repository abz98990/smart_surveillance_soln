#!/usr/bin/env python3
"""Concatenate the artefact source into the single .txt the brief asks for.

    python tools/bundle_source.py

Order is deliberate: configuration and entry point first, then the package in
pipeline order, then the tests, then the evaluation tools. Every file is
preceded by a banner giving its path and line count so a marker can navigate.
"""

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Smart Surveillance System - artefact source.txt"

FILES = [
    ("Configuration and entry point", [
        "run.py",
        "config.yaml",
        "requirements.txt",
        ".env.example",
    ]),
    ("Package: configuration and detection", [
        "surveillance/__init__.py",
        "surveillance/config.py",
        "surveillance/detectors.py",
        "surveillance/capture.py",
    ]),
    ("Package: behavioural analytics and alerting", [
        "surveillance/analytics.py",
        "surveillance/alerts.py",
        "surveillance/channels/__init__.py",
        "surveillance/channels/desktop.py",
        "surveillance/channels/email.py",
    ]),
    ("Package: persistence, rendering and the capture pipeline", [
        "surveillance/storage.py",
        "surveillance/geometry.py",
        "surveillance/render.py",
        "surveillance/pipeline.py",
    ]),
    ("Package: web dashboard", [
        "surveillance/web/__init__.py",
        "surveillance/web/app.py",
        "surveillance/web/templates/base.html",
        "surveillance/web/templates/dashboard.html",
        "surveillance/web/templates/events.html",
        "surveillance/web/templates/settings.html",
        "surveillance/web/static/dashboard.css",
    ]),
    ("Tests", [
        "tests/__init__.py",
        "tests/test_analytics.py",
        "tests/test_alerts.py",
        "tests/test_detectors.py",
        "tests/test_storage.py",
        "tests/test_config.py",
        "tests/test_web.py",
    ]),
    ("Evaluation and provenance tools", [
        "tools/evaluate.py",
        "tools/inspect_models.py",
        "tools/summarise_runs.py",
        "tools/tune_threshold.py",
    ]),
]

RULE = "=" * 78


def main():
    parts = []
    missing = []
    total_lines = 0
    manifest = []

    for section, paths in FILES:
        manifest.append("")
        manifest.append("  " + section)
        for relative in paths:
            path = ROOT / relative
            if not path.exists():
                missing.append(relative)
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            lines = text.count("\n") + 1
            total_lines += lines
            manifest.append("    {:<44} {:>5} lines".format(relative, lines))
            parts.append("\n".join([
                RULE,
                "FILE: {}".format(relative),
                "{} lines".format(lines),
                RULE,
                "",
                text.rstrip(),
                "",
                "",
            ]))

    header = "\n".join([
        RULE,
        "SMART SURVEILLANCE SYSTEM - ARTEFACT SOURCE CODE",
        RULE,
        "",
        "MSc Computer Science Project (7COM1040)",
        "Ahmed Raza, student 24178662",
        "Supervisor: Mr Imran Khan",
        "Generated: {}".format(date.today().isoformat()),
        "",
        "This file is the complete source of the developed artefact, submitted as",
        "a single .txt as the assignment requires. Model weight files (.pt) and",
        "the training run artefacts are binary and are supplied separately.",
        "",
        "To run the system: install requirements.txt, then 'python run.py --check'",
        "to validate the configuration, then 'python run.py' for the dashboard.",
        "To run the tests: python -m unittest discover -s tests -t .",
        "",
        RULE,
        "CONTENTS",
        RULE,
        "\n".join(manifest),
        "",
        "  {} files, {} lines total".format(
            sum(len(p) for _, p in FILES) - len(missing), total_lines),
        "",
        "",
    ])

    OUT.write_text(header + "\n".join(parts), encoding="utf-8")

    print("wrote {}".format(OUT.name))
    print("  {:,} lines from {} files, {:,} KB".format(
        total_lines, sum(len(p) for _, p in FILES) - len(missing),
        OUT.stat().st_size // 1024))
    if missing:
        print("  MISSING:", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
