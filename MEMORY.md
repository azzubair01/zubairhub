# Project Memory & Handoffs

## Overview
- **Repository:** zubairhub
- **Initialized:** 2026-10-09
- **Runtime:** Python 3.14 (`runtime.txt`, `pyproject.toml`, `justfile`, `.devcontainer/devcontainer.json`)

## Completed Sprints & Changes
- **Codebase Cleanup & Features (`ZH-101`–`ZH-114`)**:
  - Fixed `runtime.txt` encoding, added `reportlab`, safe-guarded Gemini client init, resolved fuel price bugs, added lazy page loading & `@st.cache_resource` for DETR, added `try...finally` temp file cleanup and `PDFExtractor` context manager, added historical events overlay (`events.json`), and migrated deprecated `use_container_width=True` to `width='stretch'`.
- **Python 3.14 Upgrade, Dependency Modernization & UI/UX Overhaul (2026-12-25)**:
  - Upgraded runtime to **Python 3.14** across `runtime.txt`, `pyproject.toml`, `justfile`, and `.devcontainer/devcontainer.json`.
  - Upgraded all dependencies in `requirements.txt` for Python 3.14 & Streamlit Community Cloud: `streamlit>=1.69.0`, `google-genai>=3.12.0`, `pandas>=3.1.0`, `numpy>=2.5.0`, `plotly>=7.3.0`, `transformers>=5.27.0`, `torch==2.16.0+cpu` + `torchvision==0.29.2+cpu` on Linux via `--find-links` (avoids ~2.5GB CUDA downloads on CPU-only Streamlit Cloud while keeping standard PyPI resolution on macOS/Windows and remaining compatible with both `uv` and `pip`), `opencv-python-headless>=5.1.0`, `pymupdf>=2.3`, `streamlit-pdf-viewer>=0.0.30`, `networkx>=3.7`, `pillow>=13.0.0`, `reportlab>=5.2.0`. Removed unused `pyautogui`, `seaborn`, and `tqdm`; cleaned up `packages.txt`.
  - Updated `modules/utils/generative_ai.py` to support both `os.getenv("GEMINI_API_KEY")` and `st.secrets` (Streamlit Cloud), modern `types.Part.from_bytes` API, and active Gemini 2.5 Flash / 2.5 Flash Lite / 2.0 Flash models.
  - Fixed `id2label` indexing bug in `modules/utils/object_detection.py` and added dynamic runtime confidence thresholds + structured JSON detections.
  - Upgraded `app.py` to native `st.navigation()` + `st.Page()` grouped sections with Material icons and deep-linkable URL routes while preserving lazy module imports.
  - Configured dual Light & Dark themes (`[theme.light]`, `[theme.dark]`, sidebar overrides, Google Fonts `Inter` / `Plus Jakarta Sans` / `JetBrains Mono`, radii, and chart categorical colors) in `.streamlit/config.toml`.
  - Added centralized `modules/styles.py` design system with `st.context.theme`-aware `--zh-*` tokens, smooth `cubic-bezier(0.22, 1, 0.36, 1)` page entrance animations (`zhFadeUp`), animated skill bars, hover micro-interactions, `prefers-reduced-motion` support, and unified Plotly theming.
  - Modernized all 9 feature modules with `st.card`, `st.segmented_control`, `st.pills`, `st.status`, `st.toast`, KPI strips, and responsive tabbed workflows.
- **Security & Stability Hardening (`ZH-117`)**:
  - Added `modules/utils/security.py` (`safe_load_image` with `Image.MAX_IMAGE_PIXELS` bomb guard + resolution capping, `sanitize_spreadsheet_df` formula-injection neutralization, `sanitize_filename`, `validate_hex_color`).
  - Hardened `.streamlit/config.toml` (`maxUploadSize = 20`, `enableXsrfProtection = true`, `enableCORS = true`, `showErrorDetails = "type"`).
  - Made `DetrObjectDetection` stateless and thread-safe (`Figure` + `FigureCanvasAgg` OO rendering + `_infer_lock`, eliminating cross-user image/state races).
  - Replaced plaintext shared disk caching (`modules/cache`) in `modules/utils/generative_ai.py` with a bounded in-memory TTL cache, enforced process-wide RPM/RPD rate limiting + per-session caps, added optional session-only BYOK API key support in the sidebar, and sanitized API errors.
  - Isolated `modules/social_graph.py` edits to `st.session_state` (read-only base Excel load + Reset & sanitized Excel download) to prevent unauthenticated global file mutation and ZIP corruption.
  - Hardened `bank_parser.py` (15-page PDF cap, disabled caching for user uploads, strict JSON schema validation, safe regex search, CSV formula neutralization), `natural_language.py` (empty-PDF guard + sanitized exports), `fuel_price.py` / `weather_forecast.py` (defensive API schema/numeric coercion + hex color validation), and `personal.py` (resilient date/time parsing + sanitized filenames & Excel exports).
- **Private Owner Authentication & Access Auditing (`ZH-118`)**:
  - Added `Authlib>=1.10.0,<2` to `requirements.txt` and `pyproject.toml`, added `.streamlit/secrets.toml` to `.gitignore`, and created `.streamlit/secrets.toml.example`.
  - Implemented `modules/auth.py` with fail-closed Google OIDC login (`st.login` / `st.user` / `st.logout`), strict `email_verified` + `ALLOWED_EMAILS` allowlist enforcement before `st.navigation()` in `app.py`, sidebar Access Log viewer (MYT timestamps, allowed/denied status, email, IP), server logging, optional async Discord/Slack/Telegram webhook alerts, and explicit `AUTH_DEV_BYPASS=true` opt-in for local dev.

## Architectural Decisions & Notes
- **Streamlit Cloud + PyTorch CPU**: Always use `--find-links https://download.pytorch.org/whl/cpu/torch/` (and `torchvision`) rather than `--extra-index-url https://download.pytorch.org/whl/cpu`, because PyTorch's index mirrors older versions of common packages like `requests` which breaks `uv`'s default `first-index` resolution strategy.
- **Streamlit 1.69 CSS Variables**: Streamlit 1.69 does not expose `--primary-color` / `--text-color` on `:root` (Emotion CSS-in-JS). Define explicit `--zh-*` custom properties in `modules/styles.py` driven by `st.context.theme.type` so custom HTML/CSS components adapt cleanly across Light and Dark modes.
- **Streamlit Page Routing**: Keep lazy callable wrappers (`st.Page(render_xxx, ...)`) in `app.py` so heavy ML/CV packages (`torch`, `transformers`, `cv2`) are never imported during app boot (~1.35s startup).
- **Fuel Price Plotly Annotations**: Place the horizontal legend below the chart (`y=-0.16`) and cycle event badges across 3 vertical `yshift` tiers (`[2, 24, 46]`) with ISO string dates to avoid badge-to-badge or badge-to-legend collisions.
