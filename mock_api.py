from fastapi import FastAPI
import pandas as pd
from pathlib import Path

app = FastAPI()

DATA_DIR = Path("data")

# Load the CSV files exported from data_creation.py
orders_df = pd.read_csv(DATA_DIR / "orders.csv")
customers_df = pd.read_csv(DATA_DIR / "customers.csv")
products_df = pd.read_csv(DATA_DIR / "products.csv")
ads_df = pd.read_csv(DATA_DIR / "ads.csv")
inventory_df = pd.read_csv(DATA_DIR / "inventory.csv")
cohort_df = pd.read_csv(DATA_DIR / "cohort.csv")

@app.get("/")
def root():
    return {"message": "Mock API running successfully!"}

@app.get("/mock/orders")
def get_orders():
    return orders_df.to_dict(orient="records")

@app.get("/mock/customers")
def get_customers():
    return customers_df.to_dict(orient="records")

@app.get("/mock/products")
def get_products():
    return products_df.to_dict(orient="records")

@app.get("/mock/ads")
def get_ads():
    return ads_df.to_dict(orient="records")

@app.get("/mock/inventory")
def get_inventory():
    return inventory_df.to_dict(orient="records")

@app.get("/mock/cohort")
def get_cohort():
    return cohort_df.to_dict(orient="records")
