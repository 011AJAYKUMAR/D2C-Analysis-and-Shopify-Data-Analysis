# dashboard.py - Enhanced with Shopify real data tabs
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta, date
import numpy as np
from pathlib import Path
import json
import os
from dotenv import load_dotenv

load_dotenv()

# ---------- CONFIG ----------
DATA_DIR = Path("data")
st.set_page_config(page_title="D2C Analytics Dashboard", layout="wide")

# ---------- LOAD CSV DATA (OLD MOCK) ----------
@st.cache_data
def load_csv(name: str):
    path = DATA_DIR / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)

orders_csv = load_csv("orders.csv")            
products_csv = load_csv("products.csv")        
ads = load_csv("ads.csv")                  
inventory = load_csv("inventory.csv")      
customers_csv = load_csv("customers.csv")      
cohort = load_csv("cohort.csv")            

# Parse CSV dates
if not orders_csv.empty:
    try:
        orders_csv["order_date"] = pd.to_datetime(orders_csv["order_date"], format="%y-%m-%d", errors="coerce")
    except:
        orders_csv["order_date"] = pd.to_datetime(orders_csv["order_date"], errors="coerce")
if not ads.empty:
    ads["date"] = pd.to_datetime(ads["date"], errors="coerce")
if not customers_csv.empty:
    customers_csv["acquisition_date"] = pd.to_datetime(customers_csv["acquisition_date"], errors="coerce")
if not cohort.empty:
    if "total_spend" in cohort.columns:
        cohort["total_spend"] = pd.to_numeric(cohort["total_spend"], errors="coerce").round(3)

# ---------- SUPABASE HELPERS ----------
@st.cache_resource
def get_supabase_client():
    """Create and return a Supabase client."""
    try:
        from supabase import create_client, Client
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        if not url or not key:
            return None
        return create_client(url, key)
    except Exception as e:
        return None

@st.cache_data
def load_shopify_json_from_supabase(file_name: str):
    """Load JSON data from shopify_json_store table."""
    try:
        supabase = get_supabase_client()
        if not supabase:
            return []
        response = supabase.table("shopify_json_store").select("payload").eq("file_name", file_name).execute()
        if response.data and len(response.data) > 0:
            payload = response.data[0].get("payload")
            if isinstance(payload, list):
                return payload
            return []
        return []
    except Exception:
        return []

# ---------- LOAD SHOPIFY DATA ----------
products_data = load_shopify_json_from_supabase("products")
customers_data = load_shopify_json_from_supabase("customers")
orders_data = load_shopify_json_from_supabase("orders")

def flatten_product(p):
    variants = p.get("variants", [])
    base_price = float(variants[0].get("price", 0)) if variants else 0
    return {
        "id": p.get("id"),
        "title": p.get("title"),
        "vendor": p.get("vendor"),
        "product_type": p.get("product_type"),
        "status": p.get("status"),
        "created_at": p.get("created_at"),
        "price": base_price,
        "inventory_quantity": variants[0].get("inventory_quantity", 0) if variants else 0,
    }

def flatten_customer(c):
    return {
        "id": c.get("id"),
        "email": c.get("email"),
        "first_name": c.get("first_name"),
        "last_name": c.get("last_name"),
        "orders_count": c.get("orders_count", 0),
        "total_spent": float(c.get("total_spent", 0)),
        "created_at": c.get("created_at"),
        "state": c.get("state"),
    }

def flatten_order(o):
    line_items = o.get("line_items", [])
    qty_total = sum(li.get("quantity", 0) for li in line_items)
    return {
        "id": o.get("id"),
        "order_number": o.get("order_number"),
        "customer_id": o.get("customer").get("id") if o.get("customer") else None,
        "created_at": o.get("created_at"),
        "total_price": float(o.get("total_price", 0)),
        "subtotal_price": float(o.get("subtotal_price", 0)),
        "total_tax": float(o.get("total_tax", 0)),
        "total_discounts": float(o.get("total_discounts", 0)),
        "fulfillment_status": o.get("fulfillment_status"),
        "financial_status": o.get("financial_status"),
        "currency": o.get("currency"),
        "line_items_count": len(line_items),
        "quantity": qty_total,
    }

shopify_products = pd.DataFrame([flatten_product(p) for p in products_data]) if products_data else pd.DataFrame()
shopify_customers = pd.DataFrame([flatten_customer(c) for c in customers_data]) if customers_data else pd.DataFrame()
shopify_orders = pd.DataFrame([flatten_order(o) for o in orders_data]) if orders_data else pd.DataFrame()

# Parse Shopify dates
for df, date_col in [(shopify_products, "created_at"), (shopify_customers, "created_at"), (shopify_orders, "created_at")]:
    if not df.empty and date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

# ---------- SIDEBAR FILTERS ----------
st.sidebar.title("Filters")

# For CSV tabs
min_date_csv = orders_csv["order_date"].min() if not orders_csv.empty else (datetime.now() - timedelta(days=89))
max_date_csv = orders_csv["order_date"].max() if not orders_csv.empty else datetime.now()
start_date_csv = st.sidebar.date_input("Start date", min_value=min_date_csv.date(), value=min_date_csv.date())
end_date_csv = st.sidebar.date_input("End date", min_value=min_date_csv.date(), value=max_date_csv.date())

product_list = ["All"]
if not products_csv.empty:
    product_list += list(products_csv["product_name"].astype(str) + " | " + products_csv["product_id"].astype(str))
product_filter_csv = st.sidebar.selectbox("Product (CSV)", product_list, key="prod_csv")

customer_list = ["All"]
if not customers_csv.empty:
    customer_list += list(customers_csv["name"].astype(str) + " | " + customers_csv["customer_id"].astype(str))
customer_filter_csv = st.sidebar.selectbox("Customer (CSV)", customer_list, key="cust_csv")

campaigns = ["All"]
if not ads.empty:
    campaigns += list(sorted(ads["campaign_name"].unique()))
campaign_filter = st.sidebar.selectbox("Campaign", campaigns)

st.sidebar.markdown("---")

# For Shopify tabs
min_date_shopify = shopify_orders["created_at"].min() if not shopify_orders.empty else (datetime.now() - timedelta(days=30))
max_date_shopify = shopify_orders["created_at"].max() if not shopify_orders.empty else datetime.now()
start_date_shopify = st.sidebar.date_input("Start date (Shopify)", value=min_date_shopify.date() if pd.notna(min_date_shopify) else datetime.now().date(), key="shopify_start")
end_date_shopify = st.sidebar.date_input("End date (Shopify)", value=max_date_shopify.date() if pd.notna(max_date_shopify) else datetime.now().date(), key="shopify_end")

product_filter_shopify = st.sidebar.selectbox("Product (Shopify)", 
    ["All"] + (list(shopify_products["title"].unique()) if not shopify_products.empty else []), key="prod_shopify")

vendor_filter = st.sidebar.selectbox("Vendor", 
    ["All"] + (list(shopify_products["vendor"].dropna().unique()) if not shopify_products.empty else []))

status_filter = st.sidebar.selectbox("Financial Status", 
    ["All"] + (list(shopify_orders["financial_status"].dropna().unique()) if not shopify_orders.empty else []))

# Helper functions for CSV
def filter_orders_csv(df):
    if df.empty:
        return df
    mask = (df["order_date"].dt.date >= start_date_csv) & (df["order_date"].dt.date <= end_date_csv)
    df = df.loc[mask].copy()
    if product_filter_csv != "All":
        pid = product_filter_csv.split("|")[-1].strip()
        df = df[df["product_id"].astype(str) == pid]
    if customer_filter_csv != "All":
        cid = customer_filter_csv.split("|")[-1].strip()
        df = df[df["customer_id"].astype(str) == cid]
    return df

def filter_ads(df):
    if df.empty:
        return df
    mask = (df["date"].dt.date >= start_date_csv) & (df["date"].dt.date <= end_date_csv)
    df = df.loc[mask].copy()
    if campaign_filter != "All":
        df = df[df["campaign_name"] == campaign_filter]
    return df

# Helper functions for Shopify
def filter_shopify_orders(df):
    if df.empty:
        return df
    df = df.copy()
    df = df[(df["created_at"].dt.date >= start_date_shopify) & (df["created_at"].dt.date <= end_date_shopify)]
    if status_filter != "All":
        df = df[df["financial_status"] == status_filter]
    return df

def filter_shopify_products(df):
    if df.empty:
        return df
    df = df.copy()
    if product_filter_shopify != "All":
        df = df[df["title"] == product_filter_shopify]
    if vendor_filter != "All":
        df = df[df["vendor"] == vendor_filter]
    return df

# ---------- TABS ----------
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📣 Marketing & CAC (CSV)", 
    "📦 Product Performance (CSV)", 
    "🤖 Founder Insights (CSV)",
    "🛍️ Shopify Orders 🆕",
    "📦 Shopify Products 🆕",
    "👥 Shopify Customers 🆕",
    "📊 Shopify Overview 🆕"
])

# ============ OLD CSV TABS ============

with tab1:
    st.header("Marketing & CAC Dashboard")
    f_ads = filter_ads(ads)
    f_orders = filter_orders_csv(orders_csv)

    total_spend = float(f_ads["spend"].sum()) if not f_ads.empty else 0.0
    total_revenue = float(f_orders["net_revenue"].sum()) if not f_orders.empty else 0.0
    roas = (total_revenue / total_spend) if total_spend > 0 else np.nan

    customers_in_range = customers_csv[
        (customers_csv["acquisition_date"].dt.date >= start_date_csv) &
        (customers_csv["acquisition_date"].dt.date <= end_date_csv)
    ] if not customers_csv.empty else pd.DataFrame()
    customers_acquired = len(customers_in_range)
    cac = (total_spend / customers_acquired) if customers_acquired > 0 else np.nan

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Spend", f"₹ {total_spend:,.2f}")
    col2.metric("Total Revenue", f"₹ {total_revenue:,.2f}")
    col3.metric("ROAS", f"{roas:.2f}" if not np.isnan(roas) else "N/A")
    col4.metric("CAC", f"₹ {cac:,.2f}" if not np.isnan(cac) else "N/A")

    st.markdown("---")

    if not f_ads.empty or not f_orders.empty:
        spend_daily = f_ads.groupby(f_ads["date"].dt.date)["spend"].sum().rename("spend")
        revenue_daily = f_orders.groupby(f_orders["order_date"].dt.date)["net_revenue"].sum().rename("revenue")
        daily = pd.concat([spend_daily, revenue_daily], axis=1).fillna(0)
        daily.index = pd.to_datetime(daily.index)
        fig, ax = plt.subplots(figsize=(10,4))
        ax.plot(daily.index, daily["spend"], label="Spend")
        ax.plot(daily.index, daily["revenue"], label="Revenue")
        ax.set_ylabel("Amount (₹)")
        ax.legend()
        ax.set_title("Daily Spend vs Revenue")
        st.pyplot(fig)

with tab2:
    st.header("Product Performance Dashboard")
    f_orders = filter_orders_csv(orders_csv)

    if f_orders.empty:
        st.warning("No orders for selected filters/dates.")
    else:
        best = f_orders.groupby("product_id").agg(
            total_qty=("quantity","sum"),
            total_revenue=("net_revenue","sum")
        ).reset_index().sort_values("total_qty", ascending=False).head(15)
        st.subheader("Top Products by Units Sold")
        st.dataframe(best)

        orders_by_day = f_orders.groupby(f_orders["order_date"].dt.date)["order_id"].count()
        orders_by_day.index = pd.to_datetime(orders_by_day.index)
        fig, ax = plt.subplots(figsize=(10,4))
        ax.bar(orders_by_day.index, orders_by_day.values)
        ax.set_title("Orders per Day")
        st.pyplot(fig)

with tab3:
    st.header("Founder Insights")
    question = st.text_input("Ask about the business")
    if question:
        if "revenue" in question.lower():
            total = float(filter_orders_csv(orders_csv)["net_revenue"].sum())
            st.write(f"**Total Revenue:** ₹{total:,.2f}")
        else:
            st.info("Try asking: 'What's my total revenue?'")

# ============ NEW SHOPIFY TABS ============

with tab4:
    st.header("🛍️ Shopify Orders")
    
    f_orders = filter_shopify_orders(shopify_orders)
    
    if f_orders.empty:
        st.warning("No Shopify orders found. Data might not be synced yet.")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Orders", len(f_orders))
        col2.metric("Avg Items/Order", f"{f_orders['quantity'].mean():.1f}")
        col3.metric("Total Revenue", f"₹{f_orders['total_price'].sum():,.0f}")
        col4.metric("Avg Order Value", f"₹{f_orders['total_price'].mean():,.0f}")
        
        st.markdown("---")
        st.subheader("Recent Orders")
        display = f_orders.sort_values("created_at", ascending=False)[
            ["order_number", "created_at", "total_price", "quantity", "financial_status", "fulfillment_status"]
        ].head(20).copy()
        display["created_at"] = display["created_at"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(display, use_container_width=True, hide_index=True)
        
        st.subheader("Fulfillment Status")
        fulfill = f_orders["fulfillment_status"].fillna("unfulfilled").value_counts()
        fig, ax = plt.subplots(figsize=(8, 4))
        fulfill.plot(kind="bar", ax=ax, color="skyblue")
        ax.set_title("Orders by Fulfillment Status")
        ax.set_ylabel("Count")
        st.pyplot(fig, use_container_width=True)

with tab5:
    st.header("📦 Shopify Products")
    
    f_products = filter_shopify_products(shopify_products)
    
    if f_products.empty:
        st.warning("No Shopify products found.")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Products", len(f_products))
        col2.metric("Total Inventory", int(f_products["inventory_quantity"].sum()))
        col3.metric("Avg Product Price", f"₹{f_products['price'].mean():,.0f}")
        
        st.markdown("---")
        st.subheader("Top Products by Price")
        top = f_products.nlargest(12, "price")[["title", "vendor", "price", "inventory_quantity"]]
        st.dataframe(top, use_container_width=True, hide_index=True)
        
        st.subheader("Products by Vendor")
        vendor_counts = f_products["vendor"].value_counts().head(10)
        fig, ax = plt.subplots(figsize=(10, 4))
        vendor_counts.plot(kind="barh", ax=ax, color="coral")
        ax.set_title("Product Count by Vendor")
        st.pyplot(fig, use_container_width=True)
        
        st.subheader("Stock Levels")
        f_products_copy = f_products.copy()
        f_products_copy["Stock Status"] = f_products_copy["inventory_quantity"].apply(
            lambda x: "🔴 Low" if x < 10 else "🟡 Medium" if x < 50 else "🟢 High"
        )
        stock_summary = f_products_copy["Stock Status"].value_counts()
        st.write(stock_summary)

with tab6:
    st.header("👥 Shopify Customers")
    
    if shopify_customers.empty:
        st.warning("No Shopify customers found.")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Customers", len(shopify_customers))
        col2.metric("Avg Lifetime Value", f"₹{shopify_customers['total_spent'].mean():,.0f}")
        active = len(shopify_customers[shopify_customers["orders_count"] > 0])
        col3.metric("Active Customers", active)
        
        st.markdown("---")
        st.subheader("Top Customers by Total Spent")
        top_cust = shopify_customers.nlargest(15, "total_spent")[["email", "first_name", "orders_count", "total_spent"]]
        st.dataframe(top_cust, use_container_width=True, hide_index=True)
        
        st.subheader("Customer Orders Distribution")
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.hist(shopify_customers["orders_count"], bins=15, color="purple", edgecolor="black")
        ax.set_title("Distribution of Orders per Customer")
        ax.set_xlabel("Number of Orders")
        ax.set_ylabel("Number of Customers")
        st.pyplot(fig, use_container_width=True)

with tab7:
    st.header("📊 Shopify Store Overview")
    
    f_orders = filter_shopify_orders(shopify_orders)
    
    if f_orders.empty:
        st.warning("No Shopify data loaded. Make sure data is synced to Supabase.")
    else:
        total_revenue = float(f_orders["total_price"].sum())
        total_customers = len(shopify_customers)
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Revenue", f"₹{total_revenue:,.0f}")
        col2.metric("Total Orders", len(f_orders))
        col3.metric("Avg Order Value", f"₹{(total_revenue/len(f_orders)):,.0f}")
        col4.metric("Total Customers", total_customers)
        
        st.markdown("---")
        
        col_a, col_b = st.columns(2)
        
        with col_a:
            st.subheader("Orders Over Time")
            orders_daily = f_orders.groupby(f_orders["created_at"].dt.date).size()
            orders_daily.index = pd.to_datetime(orders_daily.index)
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.bar(orders_daily.index, orders_daily.values, color="steelblue")
            ax.set_title("Daily Orders")
            ax.set_ylabel("Count")
            st.pyplot(fig, use_container_width=True)
        
        with col_b:
            st.subheader("Revenue Over Time")
            revenue_daily = f_orders.groupby(f_orders["created_at"].dt.date)["total_price"].sum()
            revenue_daily.index = pd.to_datetime(revenue_daily.index)
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.plot(revenue_daily.index, revenue_daily.values, marker="o", color="green", linewidth=2)
            ax.fill_between(revenue_daily.index, revenue_daily.values, alpha=0.2, color="green")
            ax.set_title("Daily Revenue")
            ax.set_ylabel("Revenue (₹)")
            st.pyplot(fig, use_container_width=True)