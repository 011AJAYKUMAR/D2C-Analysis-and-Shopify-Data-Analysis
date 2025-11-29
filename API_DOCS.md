# API Documentation

## Overview
FastAPI server providing REST endpoints for Shopify data synchronization and retrieval.

## Base URL
```
http://localhost:8000
```

## Authentication
No authentication required for local development. For production, add API key validation.

---

## Endpoints

### 1. Health Check
**Endpoint:** `GET /`

**Description:** Check if API is running

**Response:**
```json
{
  "message": "Shopify Sync API running"
}
```

**Example:**
```bash
curl http://localhost:8000/
```

---

### 2. Sync All Endpoints
**Endpoint:** `POST /sync`

**Description:** Trigger a full synchronization of specified Shopify endpoints

**Request Body:**
```json
{
  "endpoints": ["products", "orders", "customers"],
  "full_refresh": true
}
```

**Parameters:**
- `endpoints` (optional): List of endpoints to sync. If omitted, all endpoints are synced
- `full_refresh` (optional): Boolean flag for full refresh (default: false)

**Response:**
```json
{
  "status": "ok",
  "counts": {
    "products": 30,
    "orders": 21,
    "customers": 12
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/sync \
  -H "Content-Type: application/json" \
  -d '{
    "endpoints": ["products", "orders"],
    "full_refresh": true
  }'
```

**Status Codes:**
- `200 OK` - Sync completed successfully
- `500 Internal Server Error` - Sync failed (check logs)

---

### 3. Sync Single Endpoint
**Endpoint:** `GET /sync/{endpoint}`

**Description:** Sync a single Shopify endpoint (convenience GET route)

**URL Parameters:**
- `endpoint` (required): Endpoint name (products, orders, customers, etc.)

**Response:**
```json
{
  "status": "ok",
  "endpoint": "products",
  "count": 30
}
```

**Example:**
```bash
# Sync only products
curl http://localhost:8000/sync/products

# Sync only customers
curl http://localhost:8000/sync/customers
```

**Status Codes:**
- `200 OK` - Sync completed
- `500 Internal Server Error` - Sync failed

---

### 4. Get Stored Data
**Endpoint:** `GET /data/{endpoint}`

**Description:** Retrieve previously synced data from local storage

**URL Parameters:**
- `endpoint` (required): Endpoint name (without .json extension)

**Response:**
```json
{
  "timestamp": "2025-11-28T20:33:29+05:30",
  "data": [
    {
      "id": 9466684408038,
      "title": "Product Name",
      "price": 70.00,
      "inventory_quantity": 30
    }
  ]
}
```

**Example:**
```bash
curl http://localhost:8000/data/products
```

**Status Codes:**
- `200 OK` - Data found and returned
- `404 Not Found` - No data stored for endpoint

---

### 5. Upload to Supabase
**Endpoint:** `POST /upload-to-supabase`

**Description:** Upload all JSON files from local storage to Supabase

**Request Body:** None (empty POST)

**Response:**
```json
{
  "status": "ok",
  "results": {
    "collects.json": "skipped",
    "customers.json": "success",
    "orders.json": "success",
    "products.json": "success",
    "fulfillments.json": "skipped",
    "inventory_items.json": "skipped",
    "locations.json": "skipped",
    "price_rules.json": "skipped",
    "refunds.json": "skipped",
    "shipping_zones.json": "skipped",
    "themes.json": "skipped",
    "transactions.json": "skipped"
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/upload-to-supabase \
  -H "Content-Type: application/json"
```

**Status Codes:**
- `200 OK` - Upload completed (check results for individual status)
- `500 Internal Server Error` - Upload failed

**Notes:**
- Empty files are skipped
- Results show "success", "failed", or "skipped" for each file
- Requires SUPABASE_URL and SUPABASE_KEY in .env

---

## Request/Response Examples

### Example 1: Full Workflow
```bash
# Step 1: Sync products
curl http://localhost:8000/sync/products

# Step 2: Retrieve synced data
curl http://localhost:8000/data/products

# Step 3: Upload to Supabase
curl -X POST http://localhost:8000/upload-to-supabase
```

### Example 2: Multi-Endpoint Sync
```bash
curl -X POST http://localhost:8000/sync \
  -H "Content-Type: application/json" \
  -d '{
    "endpoints": ["products", "customers", "orders", "fulfillments"],
    "full_refresh": false
  }'
```

---

## Error Handling

### Common Errors

**Missing Shopify Credentials:**
```json
{
  "detail": "ERROR: SHOPIFY_STORE_URL missing in .env"
}
```

**Missing Supabase Credentials:**
```json
{
  "detail": "SUPABASE_URL or SUPABASE_KEY missing in .env"
}
```

**API Rate Limiting:**
- Shopify has rate limits (2 requests/sec per app)
- The API will automatically retry with exponential backoff

**Database Connection Failed:**
```json
{
  "detail": "Could not create Supabase client"
}
```

---

## Rate Limiting

- **Shopify API Limits:** 2 requests/second per app
- **Recommended Sync Interval:** Every 5-10 minutes
- **Max Records per Sync:** No hard limit, but typically 30+ products synced in 3-4 seconds

---

## Supported Endpoints

| Endpoint | Description | Status |
|----------|-------------|--------|
| `products` | Store products & variants | ✅ Supported |
| `customers` | Customer profiles & addresses | ✅ Supported |
| `orders` | Order history & details | ✅ Supported |
| `locations` | Warehouse locations | ✅ Supported |
| `price_rules` | Discount rules | ✅ Supported |
| `collects` | Product collections | ✅ Supported |
| `themes` | Store themes | ✅ Supported |
| `shipping_zones` | Shipping configuration | ✅ Supported |
| `transactions` | Order transactions | ✅ Supported |
| `refunds` | Refund records | ✅ Supported |
| `fulfillments` | Order fulfillments | ✅ Supported |
| `inventory_items` | Inventory tracking | ✅ Supported |

---

## Response Time Benchmarks

| Operation | Time |
|-----------|------|
| Single endpoint sync | < 1 second |
| Full sync (all endpoints) | 3-4 seconds |
| Data retrieval | < 100ms |
| Supabase upload | 1-2 seconds per file |

---

## Best Practices

1. **Use `/sync/{endpoint}` for frequent updates** (faster than full sync)
2. **Batch uploads** - Call `/upload-to-supabase` after syncing multiple endpoints
3. **Schedule syncs** - Use cron jobs or APScheduler for periodic syncs
4. **Monitor logs** - Check `sync_log.txt` for errors and performance metrics
5. **Handle retries** - Implement exponential backoff for failed requests

---

## Debugging

### Check API Status
```bash
curl -v http://localhost:8000/
```

### View Sync Logs
```bash
tail -f sync_log.txt
```

### Test Shopify Connection
```bash
curl http://localhost:8000/sync/products
```

### Verify Supabase Upload
```bash
curl -X POST http://localhost:8000/upload-to-supabase
```
