# MediaGuard3

> **Status: Prototype / Hackathon MVP (not actively deployed).**  
> A Streamlit multi-modal media analysis prototype combining local scikit-learn `.pkl` models with optional Microsoft Azure AI Content Safety calls, SHA-256/perceptual hashing, and **mock/placeholder** blockchain and face-hash layers for demonstration.
>
> *Deployment note:* The previously linked Azure App Service preview URL (`mediaguard-app-sea-dxcfhchsb9c5g4ar.southeastasia-01.azurewebsites.net`, which also lacked `https://` in the old README) returned **HTTP 403 Site Disabled** during the 2026-12-28 audit. Treat this repository as a local prototype, not a live service.  
> *Lineage:* Supersedes the earlier partial snapshots [`MediaGuard`](https://github.com/Bot-Manav/MediaGuard) and [`MediaGuard2`](https://github.com/Bot-Manav/MediaGuard2).

---

## Problem Statement

People and small moderation workflows often need to evaluate an image and its accompanying text (headline or caption) separately — a real photo can be paired with misleading text, and a manipulated image can be paired with benign text. MediaGuard3 explores a modular Streamlit workflow for:

1. Analyzing image manipulation risk and text misinformation signals independently.
2. Combining those signals into a single weighted risk view.
3. Generating file/perceptual hashes to check whether the same or visually similar image has been flagged within the current session.

---

## What It Really Does

### Implemented Features

- **Streamlit web UI (`streamlit_app.py`)** with three sidebar personas (`General User`, `Victim / Concerned User`, `Platform / Authority`) and three tabs: **Upload & Analyze**, **Verify Content**, and **Dashboard**.
- **Hybrid AI image analysis (`modules/ai_analysis.py`, `modules/deepfake_analyzer.py`)**:
  - Runs the local `DeepfakeAnalyzer` using pickled scikit-learn artifacts in `models/` (prefers the highest-version `deepfake_model_sklearn_*.pkl`, verified against `models/sha256_manifest.json` before loading).
  - Optionally calls an Azure Content Safety endpoint via `requests.post` when `AZURE_CONTENT_SAFETY_ENDPOINT` and `AZURE_CONTENT_SAFETY_KEY` are configured.
- **Fake news text detection (`modules/fake_news_detection.py`)**:
  - Independent TF-IDF vectorizer (`models/fake_news_vectorizer.pkl`) and linear classifier (`models/fake_news_model.pkl`), both integrity-verified before loading.
  - Produces `fake_news_likelihood`, `credibility_score`, uncertainty, and coefficient-based word contribution signals.
- **Optional Azure Content Safety text check (`modules/content_safety_engine.py`)**:
  - Uses the `azure-ai-contentsafety` SDK (`ContentSafetyClient.analyze_text`) when credentials are set; skipped silently if unconfigured or unavailable.
- **Weighted trust & risk aggregation (`modules/trust_aggregator.py`)**:
  - Combines available module results with fixed weights: image analysis (`0.4`), fake news (`0.4`), and sensitive content (`0.2`).
- **Validated media intake (`modules/media_upload.py`)**:
  - Enforces an extension allowlist (`.jpg`, `.jpeg`, `.png`, `.webp`), a 10 MB size cap, and `PIL.Image.verify()` before writing a temporary file, then cleans up temporary files after processing.
- **Cryptographic & perceptual fingerprinting (`modules/fingerprint_generator.py`, `modules/verification.py`)**:
  - Real **SHA-256** exact file hashing and **perceptual average hashing** (`imagehash.average_hash`) with Hamming-style comparison.
  - When `imagehash` is unavailable, falls back to a non-cryptographic MD5 checksum (`usedforsecurity=False`) of RGB channel mean and standard deviation.

### Mock / Placeholder Components (Explicitly Disclosed)

| Module | What It Actually Does | What It Is **Not** |
| --- | --- | --- |
| `modules/blockchain_layer.py` (`BlockchainTraceability`) | Appends JSON blocks to an in-memory Python list (`self.mock_chain`) labeled `blockchain_type: "mock_in_memory"`. Setting `use_testnet=False` raises `NotImplementedError`. | Not connected to any testnet or mainnet blockchain; no distributed consensus; all state is lost when the process restarts. |
| `modules/fingerprint_generator.py` (`_generate_face_embedding_hash`) | Computes `hashlib.md5(f"{width}x{height}", usedforsecurity=False)[:32]` from the image dimensions. | Not face detection or biometric embedding generation. Two completely different images with the same resolution produce the exact same value. |
| `modules/verification.py` (`_check_face_similarity`) | Performs positional hex-character equality matching between two dimension-based MD5 strings. | Not biometric or facial similarity recognition. |
| `streamlit_app.py` (`st.session_state.protected_fingerprints`) | Stores protected fingerprints in Streamlit per-session memory only. | Not a persistent database or multi-user registry. |

---

## Screenshots

No UI screenshots were captured for this README because `streamlit` is not installed on the verification host and the app UI could not be rendered locally. No placeholder or broken image links are included.

---

## Tech Stack

Verified from `requirements.txt` and repository imports:

- **App / UI:** Python, Streamlit (`>=1.28.0`)
- **Image & ML:** Pillow (`>=10.0.0`), NumPy (`>=1.24.0`), `imagehash` (`>=4.3.1`), `opencv-python-headless` (`>=4.8.0`), scikit-learn (`>=1.3.0`), pandas (`>=2.1.0`), `joblib` (`>=1.3.0`)
- **HTTP / Utilities:** `requests` (`>=2.32.0`), `beautifulsoup4` (`>=4.12.0`), `PyYAML` (`>=6.0`)
- **Optional Cloud SDKs:** `azure-ai-contentsafety`, `azure-ai-textanalytics`, `azure-core`
- **Testing & CI/CD:** `pytest` (unit/regression tests in `tests/`), `smoke_test.py`, GitHub Actions (`.github/workflows/main_mediaguard-app-sea.yml` targeting Azure App Service via OIDC)

*Note:* `tensorflow`, `torch`, and `face-recognition` appear only as commented-out optional lines in `requirements.txt` and are not imported anywhere in the repo.

---

## Repository Structure

```text
MediaGuard3/
├── streamlit_app.py                        # Main Streamlit app (3 personas, 3 tabs)
├── smoke_test.py                           # Headless DeepfakeAnalyzer load + inference check
├── requirements.txt                        # Python dependencies
├── .env.example                            # Optional environment variable template
├── .gitignore
├── models/
│   ├── deepfake_model.pkl                  # Tracked scikit-learn deepfake model
│   ├── deepfake_model_sklearn_1_8_0.pkl    # Repickled model (preferred by version sort)
│   ├── fake_news_model.pkl                 # Tracked fake news classifier
│   ├── fake_news_vectorizer.pkl            # Tracked TF-IDF vectorizer
│   └── sha256_manifest.json                # SHA-256 digests verified before joblib.load()
├── modules/
│   ├── ai_analysis.py                      # Hybrid local DeepfakeAnalyzer + optional Azure API
│   ├── blockchain_layer.py                 # [MOCK] In-memory chain ledger
│   ├── content_safety_engine.py            # Optional Azure Content Safety text client
│   ├── dashboard.py                        # Streamlit results dashboard renderer
│   ├── deepfake_analyzer.py                # Verified loader + inference wrapper for .pkl model
│   ├── download_datasets.py                # Opt-in FakeNewsNet CSV downloader
│   ├── fake_news_detection.py              # Local TF-IDF + linear model + explanations
│   ├── fingerprint_generator.py            # SHA-256, perceptual hash, [MOCK] dimension MD5
│   ├── media_upload.py                     # Extension/size/PIL-verify intake & temp cleanup
│   ├── model_integrity.py                  # Path containment + SHA-256 safe_joblib_load()
│   ├── trust_aggregator.py                 # Weighted multi-modal risk aggregator
│   └── verification.py                     # Exact/perceptual check + [MOCK] hex comparison
├── tests/
│   └── test_model_integrity.py             # Regression tests (integrity checks + mock guard)
├── tools/
│   ├── build_ready_package.py              # Packaging helper + OIDC deploy workflow template
│   └── repickle_deepfake_model.py          # Verified helper to re-dump deepfake model
└── .github/workflows/
    └── main_mediaguard-app-sea.yml         # Azure Web App OIDC workflow
```

---

## Local Setup & Verification

### 1. Clone and install dependencies

```bash
git clone https://github.com/Bot-Manav/MediaGuard3.git
cd MediaGuard3
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Optional environment configuration

Copy `.env.example` to `.env` (never commit `.env`) or export variables in your shell. See [Environment Variables](#environment-variables) below.

### 3. Run the Streamlit app locally

```bash
streamlit run streamlit_app.py
```

> **Not tested on the verification host:** `streamlit`, `requests`, `imagehash`, `beautifulsoup4`, `pyyaml`, and the `azure-*` SDK packages were not installed in the audit/verification environment (`Python 3.15.2`), so the Streamlit UI was not launched live there.

### 4. Checks Actually Verified Locally

Run on the verification host (`Python 3.15.2`, `pytest 9.2.0`, `scikit-learn 1.9.1`, `joblib 1.6.0`, `Pillow 13.0.0`, `NumPy 2.5.5`):

```bash
# Syntax check across all 18 Python files — PASS (exit 0)
python -m py_compile streamlit_app.py smoke_test.py modules/*.py tools/*.py tests/*.py

# Unit & regression tests — 6 passed in 0.56s
python -m pytest tests -v

# Deepfake model load + deterministic 64x64 inference — EXIT 0
python smoke_test.py
```

Observed `smoke_test.py` output:
- `deepfake model verified and loaded from deepfake_model_sklearn_1_8_0.pkl`
- `label: real`, `confidence: 0.32755051421383197`, `risk: 0.32755051421383197`, `analysis_failed: False`
- Emits `InconsistentVersionWarning`: `LogisticRegression` pickled with scikit-learn `1.8.0` and loaded with `1.9.1`.

*(Note: On Windows PowerShell, pass the file list explicitly rather than relying on shell glob expansion for `*.py`.)*

---

## Security Notes

### Hardening Completed (Phase 2 Remediation)

- **Model integrity verification (`modules/model_integrity.py`, `models/sha256_manifest.json`)**: All model loads in `modules/deepfake_analyzer.py`, `modules/fake_news_detection.py`, and `tools/repickle_deepfake_model.py` go through `safe_joblib_load()`, which resolves symlinks, enforces `allowed_dir` containment under `models/`, and verifies SHA-256 digests with `hmac.compare_digest` before calling `joblib.load()`. All 4 tracked `.pkl` files match `models/sha256_manifest.json`.
- **CI/CD & packaging hardening (`.github/workflows/main_mediaguard-app-sea.yml`, `tools/build_ready_package.py`)**:
  - Main workflow sets top-level `permissions: contents: read` (and `id-token: write` only on the deploy job) and excludes `.git/`, `.env`, `.env.*`, and `__pycache__/` from uploaded artifacts.
  - `tools/build_ready_package.py` workflow template updated to OIDC (`azure/login@v2` with least-privilege permissions) and no longer masks smoke-test failures with `|| true`.
  - *Pending online step:* Both workflow definitions still use mutable version tags (`@v4`, `@v5`, `@v2`, `@v3`) because upstream commit SHAs could not be verified offline. Pin them to full 40-char commit SHAs before relying on automated deployments.
- **Traceback & error-leak suppression**: Removed `traceback.format_exc()` output from user-facing Streamlit errors (`streamlit_app.py`) and analyzer failure dicts (`modules/deepfake_analyzer.py`); details are logged server-side and generic messages are returned to users.
- **Upload intake validation (`modules/media_upload.py`)**: Validates file extensions against `{'.jpg', '.jpeg', '.png', '.webp'}`, rejects files over 10 MB, runs `PIL.Image.verify()` before writing a temporary file, and deletes temp files on error and after processing.
- **Opt-in dataset downloads (`modules/download_datasets.py`, `modules/ai_analysis.py`, `modules/fake_news_detection.py`)**: Automatic download on module import is now gated behind `AUTO_DOWNLOAD_DATASETS=1` (defaults to `0`). Added an `EXPECTED_SHA256` verification hook (currently `None` placeholders; populate before unattended downloads).
- **Prototype guard (`modules/blockchain_layer.py`)**: Passing `use_testnet=False` raises `NotImplementedError` instead of silently tagging the in-memory mock chain as `'production'`.
- **Repository hygiene**: Added `.gitignore` (ignoring `.env`, secrets, caches, `datasets/`, temp/DB/packaging outputs) and `.env.example`.

### Safe-Use Disclaimer

- `pickle` / `joblib` artifacts can execute arbitrary code when deserialized. SHA-256 manifest verification guards against accidental corruption or tampering only when the manifest itself is trusted. Do not drop untrusted `.pkl` files into `models/`.
- Because this is a hackathon prototype without persistent encrypted storage or real blockchain backing, run it locally with sample/non-sensitive media rather than sensitive personal content.

### Environment Variables

All variables are optional for basic local module checks (see `.env.example`):

| Variable | Purpose | Default |
| --- | --- | --- |
| `AZURE_CONTENT_SAFETY_ENDPOINT` | Azure AI Content Safety endpoint URL (used by `content_safety_engine.py` and `ai_analysis.py`) | Unset |
| `AZURE_CONTENT_SAFETY_KEY` | Azure AI Content Safety API key | Unset |
| `AZURE_LANGUAGE_ENDPOINT` | Azure AI Language endpoint URL (read/printed by `ai_analysis.py`) | Unset |
| `AZURE_LANGUAGE_KEY` | Azure AI Language API key | Unset |
| `DEEPFAKE_MODEL_PATH` | Optional override for the deepfake model path (must stay inside `models/` and match `models/sha256_manifest.json`) | Highest-version `deepfake_model_sklearn_*.pkl` or `models/deepfake_model.pkl` |
| `DEEPFAKE_TELEMETRY` | Set to `1` to log JSON inference telemetry lines | `0` |
| `AUTO_DOWNLOAD_DATASETS` | Set to `1` to download FakeNewsNet CSVs on module import | `0` |

Never commit real credentials or `.env` files.

---

## Known Limitations

- **Prototype / mock layers:** Blockchain traceability is strictly in-memory (`mock_chain`), face-embedding hashing is a dimension-based MD5 placeholder, face similarity is positional hex comparison, and protected fingerprints persist only inside Streamlit session state.
- **Misleading UI copy in `modules/dashboard.py`:** Rendered labels still read `"Blockchain Record"` and `"Face Embedding Hash: Numerical representation of detected faces"` without surfacing the mock/placeholder caveats inside the dashboard UI.
- **Inactive preview deployment:** The Azure Web App URL previously listed in this repo returned **HTTP 403 Site Disabled** during the 2026-12-28 audit.
- **Tracked `.pkl` models:** The four runtime `.pkl` files remain tracked in git (verified by `models/sha256_manifest.json`). Migrating them to Git LFS or external artifact storage — and longer-term to non-executable formats such as `skops` or `ONNX` — is recommended.
- **Scikit-learn version skew:** `models/deepfake_model_sklearn_1_8_0.pkl` triggers `InconsistentVersionWarning` when loaded with scikit-learn `1.9.1`.
- **Boolean readability quirk (`modules/fake_news_detection.py:70`):** `if not self.model or not self.vectorizer or not self.feature_names is not None:` parses as `not (self.feature_names is not None)` due to Python operator precedence (so it behaves like `is None`), but is easy to misread and should be simplified to `self.feature_names is None`.
- **Azure Content Safety coupling (`modules/ai_analysis.py`):** When `check_sensitive=True` and Azure credentials are absent, `foundry_error` is populated and `_classify_results()` returns `("unknown", 0.0, ...)` rather than returning the local deepfake result alone. The module also prints configured Azure endpoint URLs (not keys) to stdout in `__init__`, and sends raw `requests.post` expecting `deepfake_score`/`sensitive_score` JSON keys — verify response-schema compatibility with your Azure endpoint before enabling it.
- **Pending offline items:** GitHub Actions commit-SHA pinning (`.github/workflows/main_mediaguard-app-sea.yml` and `tools/build_ready_package.py`) and SHA-256 checksums in `modules/download_datasets.py` (`EXPECTED_SHA256` entries are currently `None`).
- **Legacy paths in `tools/build_ready_package.py`:** References optional paths (`mg3/DEPLOYMENT_CHECKLIST.md`, `../mediaguard_datasets/...`) from an earlier workspace layout that do not exist in this repo.
- **Partial local runtime testing:** `streamlit` and several runtime packages were not installed on the verification host, so end-to-end UI rendering was not verified there.

---

## My Role & Team

Solo repository by **Dedakiya Manavkumar Divyeshbhai** ([Bot-Manav](https://github.com/Bot-Manav)).

---

## License

Provided under the [MIT License](LICENSE).
