# Setup

Contract Intelligence is an offline-first toolkit for supervised review of England and Wales contracts. It never signs, sends, terminates, waives, pays or files anything. A qualified lawyer remains responsible for every decision.

## Requirements

- Python 3.10 or later.
- Git.
- Optional: OCR tools (Tesseract and Poppler) for scanned documents.
- Optional: the Lean 4 toolchain pinned in `formal/lean-toolchain` (`v4.19.0`) for the formal layer.

## Install

```sh
python -m pip install -e .
python -m pip install -r requirements-dev.txt
```

The deterministic core uses the Python standard library. Document extras (`requirements-pdf.txt`) add PDF, image and Word helpers.

## Host adapters

The package provides adapters for ChatGPT/Codex plugin, Claude Code, Cursor, Gemini CLI and a manual projects fallback. Host manifests are read-only and list the skills, agents and references to load. Copy or install the repository, then point the host at the manifest it supports.

## Verify the installation

```sh
python -m contract_intelligence.cli validate
python tools/check_release_docs.py
PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
```

## Private data

Keep real contracts, party names, personal data and privileged advice in an approved private environment. The public repository holds synthetic data only. Do not commit credentials or matter files.
