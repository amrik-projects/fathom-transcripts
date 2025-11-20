#!/usr/bin/env bash
set -e

# Simple venv setup for the Fathom transcript exporter

# Use python3 by default; adjust if your system uses a different name.
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="venv-fathom"

echo "Creating virtual environment in ${VENV_DIR}/ ..."
${PYTHON_BIN} -m venv "${VENV_DIR}"

# Activate venv
# shellcheck source=/dev/null
source "${VENV_DIR}/bin/activate"

echo "Upgrading pip..."
pip install --upgrade pip

echo "Installing dependencies (requests, keyring)..."
pip install requests keyring

echo
echo "Done."
echo "To use the exporter, run:"
echo "  source ${VENV_DIR}/bin/activate"
echo "  python fathom_transcript_exporter.py"