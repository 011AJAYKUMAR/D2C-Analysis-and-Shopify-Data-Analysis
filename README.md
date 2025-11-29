# Shopify Analytics & Sync Platform

A real-time **Shopify data synchronization and D2C analytics platform** built with FastAPI, Streamlit, and Supabase.

## 📋 Table of Contents
- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Architecture](#architecture)
- [Performance](#performance)

## 🎯 Overview

This platform provides:
- **Real-time data sync** from Shopify Store (products, customers, orders, etc.)
- **Centralized database** storage using Supabase
- **Interactive analytics dashboard** with dual data sources (mock CSV + live Shopify)
- **RESTful API** for programmatic access to Shopify data

Built during internship at **TryData**.

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend | FastAPI | REST API for data syncing |
| Frontend | Streamlit | Interactive analytics dashboard |
| Database | Supabase (PostgreSQL) | JSONB storage for flexibility |
| API Client | Python + httpx | Shopify REST API integration |
| Data Processing | Pandas + NumPy | DataFrame manipulation & analysis |
| Visualization | Matplotlib | Charts and graphs |

## ✨ Features

### Core Functionality
- ✅ One-click sync of Shopify store data
- ✅ Automatic upload to Supabase database
- ✅ Support for multiple endpoints: products, customers, orders, fulfillments, etc.
- ✅ Historical data tracking with timestamps
- ✅ Error handling & detailed logging

### Analytics Dashboard (7 Tabs)
1. **📣 Marketing & CAC** - Ad spend, ROAS, customer acquisition cost (mock data)
2. **📦 Product Performance** - Top products, margins, inventory (mock data)
3. **🤖 Founder Insights** - Q&A interface for business questions (mock data)
4. **🛍️ Shopify Orders** - Real-time orders, fulfillment status, revenue
5. **📦 Shopify Products** - Inventory levels, pricing, vendor breakdown
6. **👥 Shopify Customers** - Customer LTV, repeat purchase analysis
7. **📊 Shopify Overview** - Store KPIs, revenue/order trends

### Metrics Tracked
- Total Revenue & Average Order Value
- Customer Lifetime Value (LTV)
- Order fulfillment status
- Inventory levels & stock risk
- Campaign performance & ROAS
- Product margins & best-sellers

## 🚀 Installation

### Prerequisites
- Python 3.8+
- Shopify store with API access
- Supabase account

### Step 1: Clone & Setup
```bash
cd Shopify_project
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Install Dependencies
```bash
pip install fastapi uvicorn httpx python-dotenv streamlit supabase requests pandas numpy matplotlib
```

## ⚙️ Configuration

### 1. Create `.env` file
```bash
# Shopify Credentials
SHOPIFY_STORE_URL=https://your-store.myshopify.com
SHOPIFY_ACCESS_TOKEN=shpat_xxxxxxxxxxxxxxxx
SHOPIFY_API_VERSION=2024-10

# Supabase Credentials
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 2. Get Shopify Credentials
1. Go to Shopify Admin → Settings → Apps and Integrations
2. Create a custom app
3. Enable required scopes: `read_products`, `read_customers`, `read_orders`
4. Copy Access Token

### 3. Setup Supabase Database
Run this SQL in Supabase SQL Editor:
```sql
CREATE TABLE IF NOT EXISTS public.shopify_json_store (
  id bigserial PRIMARY KEY,
  file_name text NOT NULL,
  payload jsonb,
  inserted_at timestamptz DEFAULT now()
);

CREATE INDEX idx_file_name ON public.shopify_json_store(file_name);
CREATE INDEX idx_inserted_at ON public.shopify_json_store(inserted_at);
```

## 📖 Usage

### Option 1: Run FastAPI Server
```bash
uvicorn app:app --reload
```
Server runs on `http://localhost:8000`

### Option 2: Run Streamlit Dashboard
```bash
streamlit run dashboard.py
```
Dashboard runs on `http://localhost:8501`

### Option 3: Manual Data Sync (Python)
```python
from utils import upload_all_json_to_supabase
results = upload_all_json_to_supabase()
print(results)  # {'products.json': 'success', 'orders.json': 'success', ...}
```

## 🔌 API Endpoints

### Base URL
```
http://localhost:8000
```

### 1. Health Check
```bash
GET /
Response: {"message": "Shopify Sync API running"}
```

### 2. Sync All Endpoints
```bash
POST /sync
Body: {
  "endpoints": ["products", "orders", "customers"],
  "full_refresh": true
}
Response: {"status": "ok", "counts": {"products": 30, "orders": 21, "customers": 12}}
```

### 3. Sync Single Endpoint
```bash
GET /sync/products
Response: {"status": "ok", "endpoint": "products", "count": 30}
```

### 4. Get Stored Data
```bash
GET /data/products
Response: {
  "timestamp": "2025-11-28T20:33:29+05:30",
  "data": [...]
}
```

### 5. Upload to Supabase
```bash
POST /upload-to-supabase
Response: {
  "status": "ok",
  "results": {
    "products.json": "success",
    "orders.json": "success",
    "customers.json": "success"
  }
}
```

### Example cURL Commands
```bash
# Sync products only
curl -X GET http://localhost:8000/sync/products

# Full refresh all endpoints
curl -X POST http://localhost:8000/sync \
  -H "Content-Type: application/json" \
  -d '{"endpoints":["products","orders","customers"],"full_refresh":true}'

# Upload to Supabase
curl -X POST http://localhost:8000/upload-to-supabase \
  -H "Content-Type: application/json"
```

## 📁 Project Structure

```
Shopify_project/
├── app.py                 # FastAPI server & endpoints
├── shopify_client.py      # Shopify REST API integration
├── dashboard.py           # Streamlit analytics dashboard
├── utils.py               # Helper functions & Supabase operations
├── create_data.py         # Mock data generator (D2C)
├── mock_api.py            # Mock API for testing
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not in git)
├── .gitignore            # Git ignore file
├── data/                 # Local JSON storage
│   ├── products.json
│   ├── orders.json
│   ├── customers.json
│   └── ... (other endpoints)
├── sync_log.txt          # Detailed sync logs
└── __pycache__/
```

## 🏗️ Architecture

### Data Flow
```
Shopify Store
    ↓
shopify_client.py (REST API calls)
    ↓
app.py (FastAPI endpoints)
    ↓
data/ (Local JSON cache)
    ↓
utils.py (Supabase upload)
    ↓
Supabase (shopify_json_store table)
    ↓
dashboard.py (Streamlit visualization)
```

### Component Responsibilities

**shopify_client.py:**
- Authenticates with Shopify API
- Handles pagination (250 items/page)
- Manages nested endpoints (transactions, fulfillments)
- Normalizes ISO 8601 timestamps

**app.py:**
- REST endpoints for manual/automated syncs
- Request validation with Pydantic
- Error handling & HTTP status codes
- Data aggregation across endpoints

**utils.py:**
- Supabase client initialization
- JSON file I/O operations
- Database insert/upsert logic
- Error logging to file

**dashboard.py:**
- Loads CSV mock data
- Fetches Shopify data from Supabase
- Dual data source analysis
- Interactive filtering & visualization

## ⚡ Performance

| Metric | Value |
|--------|-------|
| API Response Time | < 1 second |
| Full Sync Time | 3-4 seconds |
| Dashboard Load | < 2 seconds (cached) |
| DB Query Time | < 100ms |
| Max Records Synced | 30+ products, 12+ customers, 21+ orders |
| Concurrent Requests | Supported via async httpx |

## 🔍 Troubleshooting

### Issue: "SUPABASE_URL or SUPABASE_KEY missing"
**Solution:** Verify `.env` file has both keys

### Issue: "Could not find table 'public.shopify_json_store'"
**Solution:** Run the SQL table creation script in Supabase

### Issue: Shopify API returns 401 Unauthorized
**Solution:** Check access token in `.env` and verify scopes enabled

### Issue: Dashboard shows no Shopify data
**Solution:** 
1. Ensure API is running (`uvicorn app:app --reload`)
2. Trigger sync: `GET http://localhost:8000/sync/products`
3. Upload to Supabase: `POST http://localhost:8000/upload-to-supabase`

## 📊 Sample Dashboard Features

- **Real-time KPIs:** Revenue, Orders, AOV, Customer Count
- **Time-series Charts:** Daily orders & revenue trends
- **Distribution Analysis:** Customer order frequency, spending patterns
- **Status Breakdowns:** Fulfillment status, financial status pie charts
- **Inventory Tracking:** Low stock alerts, vendor breakdown
- **Top-N Analysis:** Best-selling products, top customers

## 🎓 Learning Outcomes

- REST API design with FastAPI
- Async programming with httpx
- Database schema design (JSONB columns)
- Type-safe Python with Pydantic
- Full-stack integration (backend → database → frontend)
- Error handling & logging best practices
- Data transformation & pipeline architecture

## 📝 License

This project was built during internship at TryData.

## 👤 Author

**Ajay Kumar Thakur**
- Internship at TryData
- GitHub: [your-github]
- LinkedIn: [your-linkedin]

## 🤝 Support

For issues or questions:
1. Check logs: `tail -f sync_log.txt`
2. Verify `.env` configuration
3. Ensure Supabase table exists
4. Check API status: `GET http://localhost:8000/`

---

## 🔒 Secrets & Publishing to GitHub

Follow these steps to keep API keys and secrets out of source control and push this project to a GitHub repository safely.

- **Never commit** a `.env` file. Use `.env.example` as a template (already included) and add `.env` to `.gitignore`.
- **Use GitHub Secrets** to store production/staging keys (e.g., `SUPABASE_KEY`, `SHOPIFY_ACCESS_TOKEN`).
- **Use the `gh` CLI or GitHub web UI** to add repository secrets used by Actions workflows.

### Recommended secret names

- `SHOPIFY_STORE_URL`
- `SHOPIFY_ACCESS_TOKEN`
- `SHOPIFY_API_VERSION`
- `SUPABASE_URL`
- `SUPABASE_KEY`

### Quick PowerShell commands to initialize git and push

Run these from the project root (PowerShell):
```powershell
git init
git add .
git commit -m "chore: initial commit"
# Create remote and push (option A: use GitHub web + copy remote URL)
# git remote add origin https://github.com/<your-username>/<repo>.git
# git branch -M main
# git push -u origin main

# Option B: create repo with GitHub CLI and push (if you have `gh` installed)
gh repo create <your-username>/<repo> --public --source=. --remote=origin --push
```

### Add GitHub Actions secrets (web UI)

1. Go to your repository on GitHub → `Settings` → `Secrets and variables` → `Actions` → `New repository secret`.
2. Add each secret name above with its value (e.g., paste `SUPABASE_KEY`).

### Add secrets using `gh` CLI (PowerShell)

Set a secret from an environment variable in PowerShell:
```powershell
$env:SUPABASE_KEY = "<paste-your-key-here>"
gh secret set SUPABASE_KEY --body $env:SUPABASE_KEY
gh secret set SHOPIFY_ACCESS_TOKEN --body "<your-shopify-token>"
```

### Notes on CI and Actions

- The included workflow `.github/workflows/ci.yml` runs a minimal smoke check and does NOT print secrets to logs. Actions can access repository secrets as environment variables in workflows, for example:

```yaml
env:
  SUPABASE_KEY: ${{ secrets.SUPABASE_KEY }}
```

- For jobs that need the Supabase key (e.g., deployment), reference the secret and ensure the job does not echo its value.

### Local development

1. Copy `.env.example` to `.env` and fill in values.
2. Run services locally (FastAPI + Streamlit) as described in Usage.

---

**Last Updated:** November 29, 2025
