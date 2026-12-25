# zubairhub justfile

set shell := ["bash", "-uc"]

# List available recipes
default:
    @just --list

# Set up virtual environment (Python 3.14) and install dependencies via pip
setup:
    @if [ ! -d ".venv" ]; then \
        echo "Creating Python 3.14 virtual environment (.venv)..."; \
        python3.14 -m venv .venv; \
    fi
    @echo "Installing dependencies via pip..."
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt

# Fast setup using uv with Python 3.14
setup-uv:
    @if [ ! -d ".venv" ]; then \
        echo "Creating Python 3.14 virtual environment (.venv)..."; \
        uv venv --python 3.14 .venv; \
    fi
    @echo "Installing dependencies via uv..."
    uv pip install -r requirements.txt --python .venv/bin/python

# Run the Streamlit application
run *args:
    @if [ ! -d ".venv" ]; then \
        echo "Error: Virtual environment (.venv) not found. Please run 'just setup-uv' or 'just setup' first."; \
        exit 1; \
    fi
    .venv/bin/streamlit run app.py {{args}}
