# 🧭 ZubairHub

> **Azzubair's personal data, computer vision, and AI web toolkit** — one modern Streamlit workspace to explore live analytics, open data, and multimodal AI tools right in your browser.

---

## ✨ Features

| Section | Tool | Highlights |
|---|---|---|
| **Overview** | **Introduction** | Quick-launch toolbox cards, background overview, animated skill bars, and career timeline. |
| **AI & Vision** | **Generative AI Studio** | Multimodal Google Gemini chat with conversation history + structured RACE prompt builder. |
| **AI & Vision** | **Bank Statement Parser** | Upload PDF/image statements or try the built-in masked sample for AI JSON extraction, KPI metrics, cashflow charts, and CSV export. |
| **AI & Vision** | **Object Detection** | `facebook/detr-resnet-50` with adjustable confidence slider, side-by-side view, detection table, and PNG/JSON export. |
| **AI & Vision** | **Text Extraction (OCR)** | Tesseract OCR (`eng`, `msa`, `ara`) with OpenCV Otsu thresholding, configurable PSM modes, and `.txt` export. |
| **AI & Vision** | **Document Parsing** | Interactive PDF preview (`streamlit-pdf-viewer`) with per-page text and multi-table extraction via PyMuPDF. |
| **Malaysia Open Data** | **Fuel Price Trends** | Live weekly RON95, RON97, and Diesel prices from `data.gov.my` with quick-range pills and historical policy/oil shock overlays. |
| **Malaysia Open Data** | **Weather Forecast** | Live 7-day forecasts for 160+ Malaysian districts with weather banners, KPI cards, and temperature range charts. |
| **Tools & Graph** | **Family Graph Explorer** | Interactive NetworkX + Plotly family graph with layout switcher, member highlighting, and live data editor. |
| **Tools & Graph** | **SAP Data Transformer** | Cleans and reshapes SAP notification Excel exports, plots volume by site, and bundles per-hospital `.xlsx` + `.zip` downloads. |

---

## 🚀 Quick Start (Local)

### Prerequisites

| Requirement | Purpose |
|---|---|
| **Python 3.14+** | Runtime (`runtime.txt` & `pyproject.toml`) |
| **Gemini API Key** | Generative AI Studio & Bank Statement Parser ([Google AI Studio](https://aistudio.google.com/)) |
| **Tesseract OCR** | Text Extraction only ([install guide](https://github.com/tesseract-ocr/tesseract)) |

### Install & Run

```sh
git clone https://github.com/azzubair01/zubairhub.git
cd zubairhub

# Fast setup with uv (recommended)
uv venv --python 3.14 .venv
uv pip install -r requirements.txt --python .venv/bin/python

# Or with pip
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_key_here
```

Launch the app:

```sh
.venv/bin/streamlit run app.py
# or: just run
```

---

## ☁️ Deploying on Streamlit Community Cloud

1. Connect `azzubair01/zubairhub` (`main` branch, entry point `app.py`) on [share.streamlit.io](https://share.streamlit.io).
2. Under **Advanced settings**, select **Python 3.14** and add your secret:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
3. `packages.txt` automatically installs Tesseract OCR language packs, and `requirements.txt` uses lightweight CPU-only PyTorch wheels on Linux + `opencv-python-headless` for fast, reliable cloud builds.

---

## 🏦 Optional: Regenerate Sample Bank Statement PDF

```sh
.venv/bin/python generate_masked_pdf.py
```

Outputs a synthetic, privacy-safe statement to `modules/bank_data/bank_statement_example.pdf`.

---

## 🛠️ Tech Stack

Built with **Python 3.14** and **Streamlit 1.69** (native `st.navigation`, `st.card`, and Light/Dark theming in `.streamlit/config.toml`).

| Category | Libraries |
|---|---|
| **AI** | `google-genai` (Gemini 2.5 Flash / 2.5 Flash Lite / 2.0 Flash) |
| **Computer Vision & OCR** | `torch`, `torchvision`, `transformers`, `timm`, `opencv-python-headless`, `pytesseract` |
| **Documents & Spreadsheets** | `pymupdf`, `streamlit-pdf-viewer`, `reportlab`, `pandas`, `openpyxl`, `xlsxwriter` |
| **Visualization & Graphs** | `plotly`, `networkx`, `matplotlib` |

---

## 📬 Contact

**Azzubair Azeman**
- Email: [azzubairazeman@gmail.com](mailto:azzubairazeman@gmail.com)
- LinkedIn: [linkedin.com/in/azzubair-azeman-b96222142](https://www.linkedin.com/in/azzubair-azeman-b96222142/)
- GitHub: [github.com/azzubair01](https://github.com/azzubair01)
