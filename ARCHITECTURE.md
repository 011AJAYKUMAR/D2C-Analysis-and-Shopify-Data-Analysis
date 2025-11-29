# Architecture & Design

## System Architecture

```
┌─────────────────────┐
│   Shopify Store     │
│  (REST API v2024)   │
└──────────┬──────────┘
           │ (httpx async)
           ▼
┌─────────────────────────────┐
│  shopify_client.py          │
│  - Authentication           │
│  - Pagination handling      │
│  - ISO 8601 normalization   │
│  - Nested endpoint fetching │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  app.py (FastAPI)           │
│  - POST /sync               │
│  - GET /sync/{endpoint}     │
│  - GET /data/{endpoint}     │
│  - POST /upload-to-supabase │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  data/ (JSON cache)         │
│  - products.json            │
│  - orders.json              │
│  - customers.json           │
│  - [other endpoints]        │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  utils.py                   │
│  - Supabase client          │
│  - JSON serialization       │
│  - Logging & error handling │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  Supabase PostgreSQL        │
│  ┌───────────────────────┐  │
│  │ shopify_json_store    │  │
│  ├───────────────────────┤  │
│  │ id (PK)               │  │
│  │ file_name (text)      │  │
│  │ payload (JSONB)       │  │
│  │ inserted_at (tz)      │  │
│  └───────────────────────┘  │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  dashboard.py (Streamlit)   │
│  ┌─────────────────────────┐│
│  │ 7 Analytics Tabs        ││
│  │ - Marketing & CAC       ││
│  │ - Product Performance   ││
│  │ - Founder Insights      ││
│  │ - Shopify Orders (NEW)  ││
│  │ - Shopify Products (NEW)││
│  │ - Shopify Customers     ││
│  │ - Shopify Overview      ││
│  └─────────────────────────┘│
└─────────────────────────────┘
```

## Data Flow

### Sync Flow
```
User Request (GET /sync/products)
    ↓
shopify_client.fetch_all()
    ↓
HTTPX async request to Shopify
    ↓
Parse & flatten response
    ↓
Save to data/products.json
    ↓
Return count to user
```

### Upload Flow
```
User Request (POST /upload-to-supabase)
    ↓
Iterate through data/*.json files
    ↓
For each file:
    - Load JSON
    - Create Supabase client
    - Insert into shopify_json_store
    ↓
Return status for each file
```

### Dashboard Flow
```
User opens http://localhost:8501
    ↓
Streamlit loads CSV mock data
    ↓
Streamlit loads Shopify data from Supabase
    ↓
User selects date range, filters
    ↓
Dashboard renders charts & tables
    ↓
User clicks refresh
    ↓
Cache cleared, data reloaded
```

## Component Details

### 1. shopify_client.py

**Purpose:** Interface with Shopify REST API

**Key Functions:**
- `build_url(path)` - Construct API endpoint URL
- `fetch_paginated(url)` - Handle pagination (250 items/page)
- `fetch_all(endpoints, full_refresh)` - Fetch specified endpoints
- `fetch_nested_endpoints(order_id)` - Get transactions per order

**Error Handling:**
- Retry on rate limit (429 status)
- Log errors with timestamps
- Return empty list on failure (graceful degradation)

**Example:**
```python
from shopify_client import fetch_all

# Fetch products and orders
results = fetch_all(
    endpoints=['products', 'orders'],
    full_refresh=True
)
# Returns: {'products': [30 items], 'orders': [21 items]}
```

### 2. app.py (FastAPI)

**Purpose:** REST API server for data operations

**Endpoints:**
- `GET /` - Health check
- `POST /sync` - Full sync with options
- `GET /sync/{endpoint}` - Single endpoint sync
- `GET /data/{endpoint}` - Retrieve cached data
- `POST /upload-to-supabase` - Upload to database

**Request Validation:**
```python
class SyncRequest(BaseModel):
    endpoints: Optional[List[str]] = None
    full_refresh: Optional[bool] = False
```

**Async Handling:**
- Uses FastAPI's async support
- Concurrent API calls with httpx
- Non-blocking I/O operations

### 3. utils.py

**Purpose:** Helper functions & database operations

**Key Functions:**
- `load_json(filename)` - Read JSON from file
- `save_json(filename, data)` - Write JSON to file
- `load_shopify_json_from_supabase(file_name)` - Query Supabase
- `upload_all_json_to_supabase()` - Batch insert to database
- `log(msg)` - Centralized logging to file & stdout

**Error Handling:**
```python
try:
    # Database operation
except Exception as e:
    log(f"[ERROR] Operation failed: {e}")
    return False
```

### 4. dashboard.py (Streamlit)

**Purpose:** Interactive analytics dashboard

**Architecture:**
- **Caching:** `@st.cache_data`, `@st.cache_resource`
- **Dual Data Sources:** CSV mock data + Supabase real data
- **Responsive Design:** 7 tabs with responsive layouts
- **Real-time Filtering:** Date ranges, products, vendors, status

**Data Transformation Pipeline:**
```python
# Load raw Shopify JSON
products_data = load_shopify_json_from_supabase("products")

# Flatten nested structure
def flatten_product(p):
    variants = p.get("variants", [])
    return {
        "id": p.get("id"),
        "title": p.get("title"),
        "price": float(variants[0].get("price", 0)) if variants else 0,
        ...
    }

# Convert to DataFrame
products_df = pd.DataFrame([flatten_product(p) for p in products_data])

# Apply filters & visualize
filtered = filter_shopify_products(products_df)
st.dataframe(filtered)
```

## Database Schema

### shopify_json_store Table

```sql
CREATE TABLE public.shopify_json_store (
  id bigserial PRIMARY KEY,              -- Auto-increment ID
  file_name text NOT NULL,               -- 'products', 'orders', 'customers'
  payload jsonb NOT NULL,                -- Full API response as JSONB
  inserted_at timestamptz DEFAULT now()  -- Insertion timestamp
);

-- Indexes for performance
CREATE INDEX idx_file_name ON public.shopify_json_store(file_name);
CREATE INDEX idx_inserted_at ON public.shopify_json_store(inserted_at);
```

### Sample JSONB Structure

```json
{
  "file_name": "products",
  "payload": [
    {
      "id": 9466684408038,
      "title": "ADIDAS | CLASSIC BACKPACK",
      "vendor": "ADIDAS",
      "product_type": "ACCESSORIES",
      "created_at": "2025-11-07T17:30:15+05:30",
      "price": 70.00,
      "variants": [
        {
          "id": 46844381659366,
          "inventory_quantity": 30,
          "sku": "AD-03-OS-black"
        }
      ]
    }
  ]
}
```

## Data Processing Patterns

### Pattern 1: Flatten Nested JSON
```python
def flatten_product(p):
    """Extract key fields from nested product structure"""
    variants = p.get("variants", [])
    return {
        "id": p.get("id"),
        "title": p.get("title"),
        "price": float(variants[0].get("price", 0)) if variants else 0
    }
```

### Pattern 2: Aggregate Line Items
```python
def flatten_order(o):
    """Sum line item quantities"""
    line_items = o.get("line_items", [])
    qty_total = sum(li.get("quantity", 0) for li in line_items)
    return {
        "id": o.get("id"),
        "quantity": qty_total,
        "total_price": float(o.get("total_price", 0))
    }
```

### Pattern 3: Filter & Aggregate
```python
# Daily revenue
revenue_daily = df.groupby(df["created_at"].dt.date)["total_price"].sum()

# Top products
top_products = df.nlargest(10, "quantity")

# Status breakdown
status_counts = df["financial_status"].value_counts()
```

## Performance Considerations

### 1. Pagination
- Shopify limit: 250 items per request
- For 30 products: 1 request
- For 21 orders: 1 request
- Total: ~3-4 seconds for full sync

### 2. Caching Strategy
```python
@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_shopify_json_from_supabase(file_name):
    # Expensive operation
    pass

@st.cache_resource  # Cache for session
def get_supabase_client():
    return create_client(url, key)
```

### 3. Database Indexing
```sql
-- Fast lookups by file_name
CREATE INDEX idx_file_name ON shopify_json_store(file_name);

-- Time-series queries
CREATE INDEX idx_inserted_at ON shopify_json_store(inserted_at);
```

## Error Handling Strategy

### Level 1: Request Validation (FastAPI)
```python
class SyncRequest(BaseModel):
    endpoints: Optional[List[str]] = None
    # Pydantic validates before function execution
```

### Level 2: API Error Handling
```python
try:
    response = httpx.get(url, headers=HEADERS)
    response.raise_for_status()
except httpx.HTTPError as e:
    log(f"[ERROR] API call failed: {e}")
    return []
```

### Level 3: Database Error Handling
```python
try:
    supabase.table("shopify_json_store").insert(data).execute()
except Exception as e:
    log(f"[ERROR] Database insert failed: {e}")
    return False
```

### Level 4: Logging
```python
# All errors logged to sync_log.txt with timestamps
log(f"[ERROR] Failed to sync: {e}")
# Output: [2025-11-28T20:33:29+05:30] [ERROR] Failed to sync: ...
```

## Deployment Considerations

### Development
- Run on localhost
- Use `.env` for secrets
- SQLite or local Postgres optional

### Production
- Use environment variables (not .env)
- Add API authentication
- Implement rate limiting
- Add request logging middleware
- Use connection pooling
- Add monitoring & alerting
- Schedule periodic syncs with APScheduler

### Docker Deployment
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0"]
```

## Future Enhancements

1. **Scheduled Syncs** - Use APScheduler for periodic updates
2. **Real-time Updates** - WebSocket support for live dashboard
3. **Advanced Analytics** - SQL window functions, forecasting
4. **Alerting** - Email/Slack notifications on anomalies
5. **Multi-Store** - Support multiple Shopify stores
6. **API Versioning** - Support multiple Shopify API versions
