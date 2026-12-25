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

Create a `.env` file in the project root for local development:

```env
GEMINI_API_KEY=your_key_here
AUTH_DEV_BYPASS=true
```

Launch the app:

```sh
.venv/bin/streamlit run app.py
# or: just run
```

---

## ☁️ Deploying Privately on Streamlit Community Cloud (Auth0 OIDC Login)

ZubairHub runs in **fail-closed private mode** using Streamlit's native OpenID Connect (`st.login()`) with **Auth0 Free Tier** (no GCP or credit card required), a strict verified-email allowlist, and sign-in audit logging.

1. Connect `azzubair01/zubairhub` (`main` branch, entry point `app.py`) on [share.streamlit.io](https://share.streamlit.io).
2. Sign up for a free account at [auth0.com](https://auth0.com/) → **Applications → Create Application → Regular Web Application**.
3. In your Auth0 Application **Settings**, add:
   - **Allowed Callback URLs**: `https://<your-app>.streamlit.app/oauth2callback`
   - **Allowed Logout URLs**: `https://<your-app>.streamlit.app/`
   - **Allowed Web Origins**: `https://<your-app>.streamlit.app`
4. Under Streamlit Cloud **Advanced settings**, select **Python 3.14** and paste your secrets (see `.streamlit/secrets.toml.example`):
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ALLOWED_EMAILS = ["azzubairazeman@gmail.com"]

   [auth]
   redirect_uri = "https://<your-app>.streamlit.app/oauth2callback"
   cookie_secret = "replace-with-random-32-plus-byte-secret"
   client_id = "your-auth0-client-id"
   client_secret = "your-auth0-client-secret"
   server_metadata_url = "https://<your-tenant>.auth0.com/.well-known/openid-configuration"

   # Optional real-time login alerts (Discord/Slack webhook or Telegram bot):
   # AUDIT_WEBHOOK_URL = "https://discord.com/api/webhooks/..."
   # TELEGRAM_BOT_TOKEN = "123456:ABC..."
   # TELEGRAM_CHAT_ID = "123456789"
   ```
5. Every allowed or denied login attempt is visible in **Auth0 Dashboard → Monitoring → Logs**, in Streamlit Cloud **Manage app → Logs**, in the sidebar **Access Log** popover (Malaysia time, MYT), and optionally pushed in real time to Discord, Slack, or Telegram.
6. `packages.txt` automatically installs Tesseract OCR language packs, and `requirements.txt` uses lightweight CPU-only PyTorch wheels on Linux + `opencv-python-headless` for fast, reliable cloud builds.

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
