# Setup Guide — SmartTrust (Safey)

This guide provides exact instructions to get the **SmartTrust** link-safety ecosystem running and ready for use.

---

## 1. Prerequisites

Ensure you have the following installed:
- **Python 3.11+**
- **Node.js 18+** & **npm**
- **Docker** (optional, for full-stack deployment)
- **Ollama** (optional, for local AI verdicts)

---

## 2. Backend Setup (FastAPI)

The backend handles link scanning, heuristics, threat intelligence, and AI verdicts.

### Step 2.1: Initialize Environment
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Step 2.2: Configure Environment Variables
Create a `.env` file in the `backend/` directory or set them in your shell (prefix `ST_`):

| Variable | Default | Description |
|---|---|---|
| `ST_DATABASE_URL` | `sqlite+aiosqlite:///./smarttrust.db` | Use `postgresql+asyncpg://...` for production. |
| `ST_JWT_SECRET` | (dev default) | Secret key for JWT signing. **Change in production.** |
| `ST_GSB_API_KEY` | (unset) | Google Safe Browsing API key. (Stubs used if missing) |
| `ST_VIRUSTOTAL_API_KEY` | (unset) | VirusTotal API key. (Stubs used if missing) |
| `ST_OLLAMA_BASE_URL` | `http://localhost:11434` | URL for local Ollama instance. |
| `ST_OPENAI_API_KEY` | (unset) | OpenAI API key for cloud AI verdicts. |

### Step 2.3: Database Migrations
For local development with SQLite, the app auto-creates tables on first run. To manually migrate (especially for PostgreSQL):
```bash
alembic upgrade head
```

### Step 2.4: Run the Backend
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8321 --reload
```
- **API URL**: `http://localhost:8321`
- **Interactive Docs**: `http://localhost:8321/docs`
- **Health Check**: `curl http://localhost:8321/health`

---

## 3. Chrome Extension Setup (MV3)

The extension provides real-time scanning and visual markers in the browser.

### Step 3.1: Install Dependencies & Build
```bash
cd extension
npm install
npm run build
```

### Step 3.2: Load in Chrome
1. Open Chrome and navigate to `chrome://extensions/`.
2. Enable **Developer mode** (toggle in the top right).
3. Click **Load unpacked**.
4. Select the `extension/dist` folder (created by the build step).
   - *Note: If you are developing and want live updates, you might need a watcher, but for a single build, `dist` is the target.*

### Step 3.3: Login & Verification
- Click the SmartTrust icon in your extensions toolbar to open the popup.
- Login with the default admin credentials seeded on first run:
    - **Email**: `admin@smarttrust.local`
    - **Password**: `admin12345`

---

## 4. Local AI Setup (Ollama)

To enable **Local AI** mode for private verdicts:
1. Install [Ollama](https://ollama.ai/).
2. Pull the required model:
   ```bash
   ollama pull llama3.2
   ```
3. Ensure the Ollama server is running.

---

## 5. Usage & Verification

1. **Verify Scanning**: Navigate to any webpage with links (e.g., `https://news.ycombinator.com`).
2. **Observe Markers**: You should see icons next to links:
   - ✅ **Safe**: Verified or low-risk destination.
   - ⚠️ **Suspicious**: Potential risks detected (e.g., typosquatting like `rnicrosoft.com`).
   - ❌ **Dangerous**: Confirmed malicious destination.
3. **Tooltips**: Hover over any marker to see the detailed reason for the verdict.
4. **Interception**: Try clicking a ❌ marked link to see the safety interceptor in action.

---

## 6. Troubleshooting

- **Extension not marking links**: 
  - Ensure the backend is running at `http://localhost:8321`.
  - Check the Extension's console (Right-click extension icon -> Inspect popup, or Inspect the page for content script logs).
- **AI Verdicts Unavailable**:
  - If using Local mode, ensure Ollama is running and the model is pulled.
  - If using Cloud mode, ensure `ST_OPENAI_API_KEY` is set.
- **CORS Errors**: The backend is configured to allow `chrome-extension://*` in development. If you encounter issues, verify `ST_CORS_ORIGINS` in the backend `.env`.
