# utils.py
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
import os
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

LAST_SYNC_FILE = DATA_DIR / "last_sync.json"
LOG_FILE = Path("sync_log.txt")

def iso_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()

def save_json(filename: str, data: Any) -> None:
    """
    Save a file under data/ with a wrapper of timestamp + data.
    filename may be e.g. "products.json" or a path under data/.
    """
    if not filename.startswith(str(DATA_DIR)):
        path = DATA_DIR / filename
    else:
        path = Path(filename)
    payload = {"timestamp": iso_now(), "data": data}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

def load_json(filename: str):
    path = DATA_DIR / filename
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def save_last_sync(ts: str):
    LAST_SYNC_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LAST_SYNC_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_sync": ts}, f, indent=2)

def load_last_sync() -> str | None:
    if not LAST_SYNC_FILE.exists():
        return None
    try:
        with open(LAST_SYNC_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d.get("last_sync")
    except Exception:
        return None

def log(msg: str) -> None:
    ts = iso_now()
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

def upload_json_to_supabase(table_name: str, data: Any) -> bool:
    """
    Upload JSON data to Supabase table.
    Returns True if successful, False otherwise.
    """
    try:
        from supabase import create_client, Client
        
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        
        if not url or not key:
            log("[ERROR] SUPABASE_URL or SUPABASE_KEY missing in .env")
            return False
        
        supabase: Client = create_client(url, key)
        
        # Insert data into table
        response = supabase.table(table_name).insert(data).execute()
        log(f"[SUCCESS] Uploaded to Supabase table '{table_name}': {len(response.data) if response.data else 0} records")
        return True
        
    except Exception as e:
        log(f"[ERROR] Failed to upload to Supabase: {e}")
        return False
def ensure_shopify_json_store_table() -> bool:
    """
    Create the shopify_json_store table if it doesn't exist.
    **NOTE:** This requires manual SQL execution in Supabase.
    See instructions below.
    """
    # This is a reminder function. Manual SQL creation is recommended.
    log("[INFO] Reminder: ensure table 'shopify_json_store' exists in Supabase")
    return True

def upload_all_json_to_supabase(use_generic_table: bool = True) -> dict:
    """
    Upload all JSON files from data/ to Supabase.

    If `use_generic_table` is True (default), each JSON file is inserted as a single
    row into a generic table named `shopify_json_store` with columns:
      - file_name (text)
      - payload (jsonb)
      - inserted_at (timestamptz)

    This avoids requiring pre-created tables per endpoint. If you prefer per-endpoint
    tables, set `use_generic_table=False` and ensure the tables exist in Supabase.

    Returns dict with upload status for each file.
    """
    results = {}

    # create supabase client once
    try:
        from supabase import create_client, Client
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        if not url or not key:
            log("[ERROR] SUPABASE_URL or SUPABASE_KEY missing in .env")
            # mark all non-empty files as failed
            for json_file in DATA_DIR.glob("*.json"):
                if json_file.name == "last_sync.json":
                    continue
                data = load_json(json_file.name)
                if data is None or len(str(data)) < 10:
                    results[json_file.name] = "skipped"
                else:
                    results[json_file.name] = "failed (no credentials)"
            return results

        supabase: Client = create_client(url, key)
        
        # Ensure table exists
        if use_generic_table:
            ensure_shopify_json_store_table()
    except Exception as e:
        log(f"[ERROR] Could not create Supabase client: {e}")
        return {}

    for json_file in DATA_DIR.glob("*.json"):
        if json_file.name == "last_sync.json":
            continue

        data = load_json(json_file.name)
        if data is None or len(str(data)) < 10:  # Skip empty files
            log(f"[SKIP] {json_file.name} is empty")
            results[json_file.name] = "skipped"
            continue

        table_name = json_file.stem
        actual_data = data.get("data", data) if isinstance(data, dict) and "data" in data else data

        if use_generic_table:
            payload = {
                "file_name": table_name,
                "payload": actual_data,
                "inserted_at": iso_now(),
            }
            try:
                resp = supabase.table("shopify_json_store").insert(payload).execute()
                # check for error in response
                if getattr(resp, 'error', None):
                    log(f"[ERROR] Supabase insert error for {json_file.name}: {resp.error}")
                    results[json_file.name] = "failed"
                else:
                    log(f"[SUCCESS] Inserted {json_file.name} into shopify_json_store")
                    results[json_file.name] = "success"
            except Exception as e:
                log(f"[ERROR] Failed to insert {json_file.name}: {e}")
                results[json_file.name] = "failed"
        else:
            # per-endpoint table mode (legacy behavior): insert list items individually
            if isinstance(actual_data, list):
                failed = False
                for item in actual_data:
                    try:
                        resp = supabase.table(table_name).insert(item).execute()
                        if getattr(resp, 'error', None):
                            log(f"[ERROR] Supabase insert error for {table_name}: {resp.error}")
                            failed = True
                            break
                    except Exception as e:
                        log(f"[ERROR] Failed to insert into {table_name}: {e}")
                        failed = True
                        break
                results[json_file.name] = "failed" if failed else "success"
            else:
                try:
                    resp = supabase.table(table_name).insert(actual_data).execute()
                    if getattr(resp, 'error', None):
                        log(f"[ERROR] Supabase insert error for {table_name}: {resp.error}")
                        results[json_file.name] = "failed"
                    else:
                        results[json_file.name] = "success"
                except Exception as e:
                    log(f"[ERROR] Failed to insert into {table_name}: {e}")
                    results[json_file.name] = "failed"

    return results
