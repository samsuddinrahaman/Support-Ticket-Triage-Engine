# Support Ticket Triage Engine 🚀

The **Support Ticket Triage Engine** is an intelligent customer support automation dashboard. It uses a **Retrieval-Augmented Generation (RAG)** pipeline to automatically categorize incoming support tickets, perform semantic vector searches against historical resolved cases, and generate grounded draft email responses using Cerebras.

---

## 🛠️ Tech Stack & Architecture

*   **Database**: Supabase (PostgreSQL) with `pgvector` for similarity search.
*   **Embeddings**: Local CPU-based embeddings using the `sentence-transformers` library (`all-MiniLM-L6-v2` model, yielding 384-dimensional vectors).
*   **Chat Generation**: Cerebras Cloud API (using `gpt-oss-120b` or other supported models) for zero-shot classification and precedent-grounded response generation.
*   **Backend**: Python 3.10+ & FastAPI.
*   **Frontend**: React (Vite) styled with premium custom Light Mode SaaS styles (Plus Jakarta Sans typography, modular grid, dynamic matching tags, accessibility-ready).

---

## 📂 Project Structure

```
Support Ticket Triage Engine/
├── backend/
│   ├── .env                 # API keys & DB connection secrets (gitignore in production)
│   ├── requirements.txt     # Python dependencies
│   ├── main.py              # FastAPI endpoints
│   ├── database.py          # Supabase connection & pgvector search logic
│   ├── embeddings.py        # Local Sentence-Transformers wrapper (runs on CPU)
│   ├── llm.py               # Cerebras assistant API client
│   ├── init_db.py           # SQL schema initialization runner
│   ├── seed_data.py         # Programmatic generation & embedding of 220 historical tickets
│   └── test_triage.py       # Command-line testing script for the RAG pipeline
└── frontend/
    ├── package.json         # Node.js configurations & dependencies
    ├── src/
    │   ├── App.jsx          # Main React Dashboard component
    │   ├── index.css        # Premium SaaS Light Mode styles, variables, media queries
    │   └── main.jsx         # App mounting point
    └── vite.config.js       # Vite build configurations
```

---

## 🚀 Setup & Installation Instructions

### Prerequisites
1.  **Node.js** (v18+) & **npm**
2.  **Python** (3.10 or 3.11)
3.  **Supabase Account** (to host the PostgreSQL DB)
4.  **Cerebras API Key** (for LLM generation)

---

### Step 1: Database Setup (Supabase)
1.  Log in to [Supabase](https://supabase.com) and create a new project. Note down the **database password**.
2.  Go to **Project Settings -> Database** and copy the **Connection string** (select the **URI** format).
3.  Your connection string should look like this:
    `postgresql://postgres.[your-project-ref]:[your-password]@aws-0-[region].pooler.supabase.com:6543/postgres`
    *(Make sure to replace `[your-password]` with your actual password).*

---

### Step 2: Backend Configuration
1.  Navigate into the `backend/` directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment and activate it:
    ```bash
    # Windows PowerShell
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    
    # macOS/Linux
    python3 -m venv .venv
    source .venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Create a `.env` file inside the `backend/` folder and paste your keys:
    ```env
    DATABASE_URL=postgresql://postgres.aywgxdahckcnggofoynz:5my4kEfv6yAdDexn@aws-0-ap-northeast-1.pooler.supabase.com:6543/postgres
    CEREBRAS_API_KEY=your_actual_cerebras_api_key
    CEREBRAS_MODEL=gpt-oss-120b
    ```

---

### Step 3: Initialize & Seed Database
We will create the database tables (enabling `pgvector` automatically) and seed **220 diverse historical resolved tickets** with their corresponding embeddings (computed locally).

1.  Initialize database tables:
    ```bash
    python init_db.py
    ```
2.  Seed the synthetic ticket dataset:
    ```bash
    python seed_data.py
    ```
    *(Note: The script will download the `all-MiniLM-L6-v2` weights to cache on the first run, embed the tickets on your CPU, and bulk load them to Supabase).*

3.  *(Optional)* Test the triage pipeline end-to-end via CLI:
    ```bash
    python test_triage.py
    ```

---

### Step 4: Frontend Setup
1.  Navigate to the `frontend/` directory:
    ```bash
    cd ../frontend
    ```
2.  Install packages:
    ```bash
    npm install
    ```

---

## 🏃 Running the Application

### 1. Start the Backend API
From the `/backend` folder (ensure the virtual environment is active):
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Start the React UI Dev Server
From the `/frontend` folder:
```bash
npm run dev
```

Open your browser and navigate to **`http://localhost:5173/`**.

---

## 💡 Key Features & Interaction

*   **Zero-Install Local Embeddings**: Computes 384-dimensional text vectors entirely on your local machine, saving API costs and resolving bulk uploads instantly.
*   **Grounded Precedent RAG**: Matches incoming tickets against historical precedents inside PostgreSQL via cosine distance (`<=>`).
*   **Cerebras Acceleration**: Drafts email responses in real-time, grounded directly in the resolution details of past precedents.
*   **Agent Triage Workspace**: Support agents can inspect the matching percentage tag (color-coded by match strength), refine the suggested category dropdown, edit the generated draft, and resolve or discard tickets.
*   **Keyboard Navigation**: Press the **Up / Down Arrow keys** to instantly cycle through the incoming tickets queue in the sidebar list.
*   **OS Accessibility Features**: Fully supports light-mode typography aesthetics, visible focus rings, and media queries respecting `prefers-reduced-motion` settings.
