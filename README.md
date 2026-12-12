# Kisan Vigyaan + AgriMarket (Streamlit Edition)

Integrated Agricultural Price Discovery, Farmer-Buyer Marketplace, Reverse Auctions, Collective Selling, Net Profit Advisor, Agri-Input Inventory, and **Kisan Voice** Multilingual Voice-to-Action Platform.

## Architecture
- **Frontend UI:** Python **Streamlit** (`streamlit_app.py`, `streamlit_ui/*`) + Plotly + Pandas
- **Backend & Business Logic:** Python FastAPI (`backend/main.py`), SQLAlchemy + SQLite (`kisan_market.db`), Pydantic, PBKDF2-SHA256 Auth & RBAC
- **Voice AI ("Kisan Voice"):** Server-side Groq Whisper proxy (`GROQ_API_KEY`) + Browser Web Speech API ASR/TTS + Offline Multilingual Allowlisted Action Controller

*(Note: The original React 19 `src/` files are retained as backup until deletion is approved.)*

---

## Run Locally with Streamlit
1. Create/activate virtual environment and install dependencies:
   ```powershell
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```
2. Optional API credentials: copy `.env.example` to `.env` (or `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`).
3. Launch Streamlit:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
   ```
4. Open **http://localhost:8501/**

*(Optional: If you also want the standalone FastAPI REST server / Swagger docs, run `.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`.)*

---

## Deploy on Streamlit Community Cloud (via GitHub)
1. Push this repository to GitHub (`.env`, `.streamlit/secrets.toml`, `kisan_market.db`, `.venv/`, and `node_modules/` are excluded by `.gitignore`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your GitHub repository, branch, and set **Main file path** to:
   ```text
   streamlit_app.py
   ```
4. Open **Advanced settings → Secrets** and paste the keys from `.streamlit/secrets.toml.example` (set `AUTH_SECRET_KEY`, and optionally `GROQ_API_KEY`, `DATA_GOV_IN_API_KEY`, `ENAM_API_URL`, `ENAM_API_KEY`).
5. Click **Deploy**. On first boot, `streamlit_app.py` automatically initializes `kisan_market.db` and seeds demo accounts and sample mandi data.

---

## Demo Accounts
- **Farmer (Maharashtra):** `ramesh_patil` / `kisan123`
- **Farmer (Tamil Nadu):** `murugan_tn` / `kisan123`
- **Buyer (Maharashtra):** `suresh_buyer` / `buyer123`
- **Buyer (Tamil Nadu):** `kaveri_exports` / `buyer123`

## Automated Verification
```powershell
.\.venv\Scripts\pytest.exe -v
```
