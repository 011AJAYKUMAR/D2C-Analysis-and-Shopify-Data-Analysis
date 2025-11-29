from __future__ import annotations
import random
import string
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from faker import Faker

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

fake = Faker()
random.seed(42)
np.random.seed(42)

FEMALE = "Female"
MALE = "Male"
GENDERS = [FEMALE, MALE]

NUM_PRODUCTS = 100
NUM_DAYS = 90
TOTAL_ORDERS = 4000

START_DATE = (datetime.now() - timedelta(days=NUM_DAYS - 1)).replace(hour=0, minute=0)

PAYMENT_METHODS = ["card", "paypal", "cod", "upi"]
ACQUISITION_CHANNELS = ["facebook_ads", "google_ads", "organic_search", "email", "referral", "affiliate"]
CATEGORIES = ["clothes", "shoes", "electronics", "bags", "caps"]


def uid(prefix: str, n: int = 8) -> str:
    return f"{prefix}_" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=n))


def generate_products(num_products: int = NUM_PRODUCTS) -> pd.DataFrame:
    products = []
    for i in range(num_products):
        category = random.choice(CATEGORIES)
        gender = random.choice(GENDERS)

        pid = str(random.randint(10**12, 10**13 - 1))
        sku = f"SKU-{i+1:05d}"

        if category == 'clothes':
            name = f"{fake.word().title()} Tee"
        elif category == 'shoes':
            name = f"{fake.word().title()} Runner"
        elif category == 'electronics':
            name = f"{fake.word().title()} Earbuds"
        elif category == 'bags':
            name = f"{fake.word().title()} Tote"
        else:
            name = f"{fake.word().title()} Cap"

        price = round(float(np.random.uniform(9.99, 299.99)), 2)
        cost = round(price * np.random.uniform(0.4, 0.75), 2)

        products.append({
            'product_id': pid,
            'sku': sku,
            'product_name': name,
            'category': category,
            'gender': gender,
            'selling_price': price,
            'cost': cost
        })
    return pd.DataFrame(products)


def generate_customers(n: int) -> pd.DataFrame:
    customers = []
    for i in range(n):
        cid = str(random.randint(10**12, 10**13 - 1))  
        gender = random.choice(GENDERS)
        name = fake.name_female() if gender == FEMALE else fake.name_male()
        email = f"{name.lower().replace(' ', '.')}@gmail.com"
        acquisition_date = (START_DATE - timedelta(days=random.randint(0, 60))).date().isoformat()

        customers.append({
            'customer_id': cid,
            'name': name,
            'email': email,
            'gender': gender,
            'acquisition_date': acquisition_date
        })
    return pd.DataFrame(customers)


def generate_orders(products: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    orders = []
    male_products = products[products.gender == MALE].to_dict('records')
    female_products = products[products.gender == FEMALE].to_dict('records')

    for _ in range(TOTAL_ORDERS):
        oid = uid("ORD", 10)
        date = START_DATE + timedelta(days=random.randint(0, NUM_DAYS - 1))

        cust = customers.sample().iloc[0]
        prod = random.choice(male_products if cust.gender == MALE else female_products)

        qty = random.choice([1, 1, 2, 3])
        price = prod['selling_price']
        gross = qty * price
        discount = round(gross * random.uniform(0.05, 0.2), 2) if random.random() < 0.2 else 0
        net = gross - discount

        orders.append({
            'order_id': oid,
            'order_date': date.strftime('%y-%m-%d'),
            'customer_id': cust.customer_id,
            'product_id': prod['product_id'],
            'quantity': qty,
            'selling_price': price,
            'gross_revenue': gross,
            'discount': discount,
            'net_revenue': net,
            'payment_method': random.choice(PAYMENT_METHODS),
            'acquisition_source': random.choice(ACQUISITION_CHANNELS)
        })
    return pd.DataFrame(orders)


def generate_ads(orders: pd.DataFrame) -> pd.DataFrame:
    campaigns = ["meta_brand", "meta_retarget", "google_search", "google_shopping"]
    records = []

    dates = [START_DATE + timedelta(days=i) for i in range(NUM_DAYS)]
    orders['day'] = pd.to_datetime(orders.order_date).dt.date

    rev_map = orders.groupby('day').net_revenue.sum().to_dict()
    aov = orders.net_revenue.mean()

    for d in dates:
        rev = rev_map.get(d.date(), aov * 8)
        for camp in campaigns:
            spend = round(np.random.uniform(30, 180), 2)
            imp = int(spend * random.uniform(20, 60))
            clicks = int(imp * random.uniform(0.01, 0.08))
            conv = int(clicks * random.uniform(0.01, 0.12))
            revenue = round(conv * aov, 2)

            records.append({
                'date': d.date().isoformat(),
                'campaign_name': camp,
                'spend': spend,
                'clicks': clicks,
                'impressions': imp,
                'conversions': conv,
                'revenue': revenue,
                'CAC': round(spend / conv, 2) if conv else None,
                'ROAS': round(revenue / spend, 2) if spend else None
            })
    return pd.DataFrame(records)


def generate_inventory(products: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    sold_map = orders.groupby('product_id').quantity.sum().to_dict()
    data = []

    for _, p in products.iterrows():
        sold = int(sold_map.get(p.product_id, 0))
        opening = sold + random.randint(20, 200)
        purchased = random.randint(0, 300)
        closing = opening + purchased - sold

        risk = 'high' if closing <= 5 else 'medium' if closing <= 20 else 'low'

        data.append({
            'sku': p.sku,
            'product_name': p.product_name,
            'opening_stock': opening,
            'purchased': purchased,
            'sold': sold,
            'closing_stock': closing,
            'stockout_risk': risk
        })
    return pd.DataFrame(data)


def generate_cohort(orders: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    orders['date'] = pd.to_datetime(orders.order_date)
    agg = orders.groupby('customer_id').agg(
        total_orders=('order_id', 'count'),
        total_spend=('net_revenue', lambda x: round(x.sum(), 3)),
        first_order=('date', 'min'),
        last_order=('date', 'max')
    ).reset_index()

    merged = agg.merge(customers[['customer_id', 'acquisition_date']], on='customer_id')

    merged['first_order'] = merged['first_order'].dt.date.astype(str)
    merged['last_order'] = merged['last_order'].dt.date.astype(str)

    return merged


def export(df, name):
    path = DATA_DIR / f"{name}.csv"
    df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    print("Generating synthetic data...")

    products = generate_products()
    customers = generate_customers(1000)  # generates 13-digit IDs, emails, genders
    orders = generate_orders(products, customers)
    ads = generate_ads(orders)
    inventory = generate_inventory(products, orders)
    cohort = generate_cohort(orders, customers)

    export(products, 'products')
    export(customers, 'customers')
    export(orders, 'orders')
    export(ads, 'ads')
    export(inventory, 'inventory')
    export(cohort, 'cohort')

    print("✔ All CSVs exported to /data folder.")
