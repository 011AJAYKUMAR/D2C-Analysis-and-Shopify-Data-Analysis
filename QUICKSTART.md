# Quick Start Guide

Get the Shopify Analytics platform running in 5 minutes!

## Prerequisites
- Python 3.8+
- Git
- Shopify store with API access
- Supabase account (free tier works)

## Step 1: Clone & Install (2 minutes)

```bash
cd Shopify_project
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

## Step 2: Get Shopify Credentials (2 minutes)

1. Go to **Shopify Admin** → **Settings** → **Apps and Integrations**
2. Click **Develop apps** → **Create an app**
3. Name: "Shopify Analytics"
4. Copy **Access Token**
5. Set **Admin API scopes:**
   - `read_products`
   - `read_customers`
   - `read_orders`
   - `read_fulfillments`

## Step 3: Setup Supabase (1 minute)

1. Create account at [supabase.com](https://supabase.com)
2. New project → Copy **Project URL** and **API Key**
3. Go to **SQL Editor** → **New Query** → Run:

```sql
CREATE TABLE IF NOT EXISTS public.shopify_json_store (
  id bigserial PRIMARY KEY,
  file_name text NOT NULL,
  payload jsonb,
  inserted_at timestamptz DEFAULT now()
);
```

## Step 4: Configure `.env` File

Create `.env` in project root:

```bash
# Shopify
SHOPIFY_STORE_URL=https://your-store.myshopify.com
SHOPIFY_ACCESS_TOKEN=shpat_your_token_here
SHOPIFY_API_VERSION=2024-10

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_anon_key_here
```

## Step 5: Run Everything!

**Terminal 1 - FastAPI Server:**
```bash
uvicorn app:app --reload
```
Server runs at `http://localhost:8000`

**Terminal 2 - Streamlit Dashboard:**
```bash
streamlit run dashboard.py
```
Dashboard runs at `http://localhost:8501`

## Done! 🎉

### Next Steps:
1. Open dashboard: http://localhost:8501
2. Trigger sync: `GET http://localhost:8000/sync/products`
3. Upload to Supabase: `POST http://localhost:8000/upload-to-supabase`
4. View analytics in dashboard Shopify tabs

## Common Commands

```bash
# Sync specific endpoint
curl http://localhost:8000/sync/products

# Sync multiple endpoints
curl -X POST http://localhost:8000/sync \
  -H "Content-Type: application/json" \
  -d '{"endpoints":["products","orders","customers"],"full_refresh":true}'

# Upload to database
curl -X POST http://localhost:8000/upload-to-supabase \
  -H "Content-Type: application/json"

# View logs
tail -f sync_log.txt
```

## Troubleshooting

**"Module not found"** → Run `pip install -r requirements.txt`

**"SUPABASE_URL missing"** → Check `.env` file exists and has all keys

**"Connection refused"** → Make sure both servers are running

**"No data in dashboard"** → Trigger `/sync/products` first, then upload

## What's Working Now?

✅ Shopify products syncing
✅ Customer data import
✅ Order history tracking
✅ Live dashboard with 7 analytics tabs
✅ Real-time Supabase storage
✅ D2C mock data analysis

## Next Improvements

- [ ] Scheduled automatic syncs (APScheduler)
- [ ] Email alerts for anomalies
- [ ] Advanced filtering & exports
- [ ] Role-based access control
- [ ] WebSocket for real-time updates

---

**Questions?** Check API_DOCS.md or README.md for detailed documentation.
