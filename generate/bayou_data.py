"""
Bayou Brew Coffee Co. — shared fake-data logic.

Builds a realistic (and slightly messy, on purpose) dataset for a fictional
3-location coffee chain in Baton Rouge / New Orleans:

    locations, products, employees, customers, orders, order_items

Realism baked in:
  * morning rush (7–9am), lunch bump, quiet evenings
  * weekend lift at neighborhood shops, weekend dip downtown
  * seasonal menu (King Cake Latte at Mardi Gras, Pumpkin Spice in fall, iced drinks in summer)
  * steady growth over the year + a 5% price increase on July 1
  * ~1% refunded orders, guest (no customer) orders, mobile/delivery channels
  * messy contact fields (mixed-case emails, inconsistent phone formats) for dbt to clean
"""
from __future__ import annotations

import io
import os
import random
import warnings
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker

fake = Faker("en_US")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")

# --------------------------------------------------------------------------- #
# Master data
# --------------------------------------------------------------------------- #
LOCATIONS = [
    # id, name, neighborhood, city, opened, seats, base orders/day, weekend multiplier
    (1, "Bayou Brew Mid City", "Mid City", "Baton Rouge", "2019-03-01", 40, 180, 1.25),
    (2, "Bayou Brew Magazine St", "Uptown", "New Orleans", "2021-06-15", 55, 220, 1.30),
    (3, "Bayou Brew Downtown", "Downtown", "Baton Rouge", "2023-01-09", 30, 150, 0.65),
]

# id, name, category, size, price, unit_cost, seasonal start month, end month (None = all year)
PRODUCTS = [
    (1, "House Drip Coffee", "Hot Coffee", "16oz", 2.95, 0.45, None, None),
    (2, "Cafe Au Lait", "Hot Coffee", "16oz", 3.75, 0.70, None, None),
    (3, "Latte", "Espresso", "16oz", 4.95, 1.05, None, None),
    (4, "Cappuccino", "Espresso", "12oz", 4.50, 0.95, None, None),
    (5, "Americano", "Espresso", "16oz", 3.50, 0.55, None, None),
    (6, "Praline Latte", "Espresso", "16oz", 5.75, 1.30, None, None),
    (7, "Chicory Cold Brew", "Cold Coffee", "20oz", 4.75, 0.80, None, None),
    (8, "Iced Latte", "Cold Coffee", "20oz", 5.25, 1.15, None, None),
    (9, "Iced Vanilla Cold Foam", "Cold Coffee", "20oz", 5.95, 1.35, 5, 9),
    (10, "Matcha Latte", "Tea", "16oz", 5.25, 1.40, None, None),
    (11, "Sweet Tea", "Tea", "24oz", 2.75, 0.30, None, None),
    (12, "Strawberry Lemonade", "Tea", "24oz", 3.95, 0.75, 4, 9),
    (13, "King Cake Latte", "Seasonal", "16oz", 6.25, 1.45, 1, 3),
    (14, "Pumpkin Spice Latte", "Seasonal", "16oz", 6.25, 1.40, 9, 11),
    (15, "Peppermint Mocha", "Seasonal", "16oz", 6.25, 1.45, 12, 12),
    (16, "Beignets (3)", "Food", "each", 4.50, 0.90, None, None),
    (17, "Breakfast Biscuit", "Food", "each", 5.95, 1.80, None, None),
    (18, "Boudin Kolache", "Food", "each", 4.25, 1.20, None, None),
    (19, "Blueberry Muffin", "Food", "each", 3.75, 0.85, None, None),
    (20, "Turkey Pressed Sandwich", "Food", "each", 9.50, 3.40, None, None),
    (21, "Whole Bean Bag 12oz", "Retail", "12oz", 15.95, 6.50, None, None),
]

ROLES = [("Barista", 0.70, 12.50), ("Shift Lead", 0.20, 16.00), ("Store Manager", 0.10, 22.00)]

PRICE_INCREASE_DATE = None  # set per run: July 1 within the history window
PRICE_INCREASE_PCT = 0.05

HOUR_WEIGHTS = {  # open 6am–8pm
    6: 6, 7: 14, 8: 15, 9: 11, 10: 8, 11: 7, 12: 9, 13: 7,
    14: 6, 15: 6, 16: 5, 17: 3, 18: 2, 19: 1,
}


# --------------------------------------------------------------------------- #
# Builders for master data
# --------------------------------------------------------------------------- #
def build_locations() -> pd.DataFrame:
    return pd.DataFrame(
        [r[:6] for r in LOCATIONS],
        columns=["location_id", "name", "neighborhood", "city", "opened_date", "seats"],
    )


def build_products() -> pd.DataFrame:
    df = pd.DataFrame(
        PRODUCTS,
        columns=["product_id", "name", "category", "size", "price", "unit_cost",
                 "season_start_month", "season_end_month"],
    )
    df["is_seasonal"] = df["season_start_month"].notna()
    df["season_start_month"] = df["season_start_month"].astype("Int64")
    df["season_end_month"] = df["season_end_month"].astype("Int64")
    return df


def build_employees(start: date) -> pd.DataFrame:
    rows, eid = [], 1
    for loc in LOCATIONS:
        loc_id = loc[0]
        opened = datetime.strptime(loc[4], "%Y-%m-%d").date()
        n = 8 if loc_id != 2 else 11
        for i in range(n):
            role = "Store Manager" if i == 0 else ("Shift Lead" if i < 3 else "Barista")
            rate = {"Barista": 12.50, "Shift Lead": 16.00, "Store Manager": 22.00}[role]
            earliest = max(opened, start - timedelta(days=900))
            hire = fake.date_between(earliest, start + timedelta(days=200)) if i > 2 else earliest
            rows.append((eid, fake.first_name(), fake.last_name(), loc_id, role, hire,
                         round(rate + random.uniform(-0.5, 2.0), 2)))
            eid += 1
    return pd.DataFrame(rows, columns=["employee_id", "first_name", "last_name",
                                       "location_id", "role", "hire_date", "hourly_rate"])


def _messy_email(first: str, last: str, i: int) -> str:
    base = f"{first}.{last}{i % 97}@{random.choice(['gmail.com', 'yahoo.com', 'icloud.com', 'outlook.com', 'cox.net'])}"
    r = random.random()
    if r < 0.15:
        return base.upper()
    if r < 0.25:
        return f"  {base} "  # stray whitespace
    if r < 0.35:
        return base.title()
    return base.lower()


def _messy_phone() -> str:
    a, b, c = random.choice(["225", "504", "985"]), random.randint(200, 999), random.randint(1000, 9999)
    return random.choice([f"({a}) {b}-{c}", f"{a}-{b}-{c}", f"{a}.{b}.{c}", f"{a}{b}{c}", f"+1 {a} {b} {c}"])


def build_customers(n: int, start: date, end: date, first_id: int = 1) -> pd.DataFrame:
    rows = []
    for i in range(n):
        cid = first_id + i
        first, last = fake.first_name(), fake.last_name()
        rows.append((
            cid, first, last,
            _messy_email(first, last, cid),
            _messy_phone() if random.random() > 0.08 else None,
            fake.date_between(start, end),
            random.random() < 0.55,
            random.choices([1, 2, 3], weights=[35, 45, 20])[0],
        ))
    return pd.DataFrame(rows, columns=["customer_id", "first_name", "last_name", "email", "phone",
                                       "signup_date", "loyalty_member", "home_location_id"])


# --------------------------------------------------------------------------- #
# Orders
# --------------------------------------------------------------------------- #
def _in_season(month: int, start, end) -> bool:
    if pd.isna(start):
        return True
    return start <= month <= end


def _product_weights(products: pd.DataFrame, d: date, hour: int) -> np.ndarray:
    w = []
    summer = d.month in (5, 6, 7, 8, 9)
    for _, p in products.iterrows():
        if not _in_season(d.month, p.season_start_month, p.season_end_month):
            w.append(0.0)
            continue
        base = {"Hot Coffee": 14, "Espresso": 12, "Cold Coffee": 10, "Tea": 6,
                "Seasonal": 16, "Food": 7, "Retail": 0.6}[p.category]
        if p.category == "Cold Coffee" or p.product_id == 12:
            base *= 1.8 if summer else 0.7
        if p.category == "Hot Coffee":
            base *= 0.6 if summer else 1.2
        if p.category == "Food":
            base *= 1.6 if hour < 10 else (1.4 if 11 <= hour <= 13 else 0.6)
        if p.product_id == 20:  # sandwich mostly at lunch
            base *= 3 if 11 <= hour <= 13 else 0.2
        w.append(base)
    w = np.array(w)
    return w / w.sum()


def _day_volume(loc, d: date, day_index: int, total_days: int) -> int:
    _, _, _, city, opened, _, base, weekend_mult = loc
    if d < datetime.strptime(opened, "%Y-%m-%d").date():
        return 0
    v = base
    if d.weekday() >= 5:
        v *= weekend_mult
    v *= 1 + 0.15 * (day_index / max(total_days, 1))          # growth
    if d.month == 12 and d.day >= 10:
        v *= 1.10                                               # holidays
    if city == "New Orleans" and d.month == 2 and d.day <= 20:
        v *= 1.30                                               # Mardi Gras crowds
    if d.month == 12 and d.day == 25:
        return 0                                                # closed Christmas
    v *= np.random.normal(1.0, 0.08)
    return max(int(v), 0)


def build_orders(days: list[date], customers: pd.DataFrame, employees: pd.DataFrame,
                 products: pd.DataFrame, first_order_id: int, first_item_id: int,
                 price_increase_date: date | None, history_start: date, total_days: int):
    """Return (orders_df, order_items_df) for the given days."""
    orders, items = [], []
    oid, iid = first_order_id, first_item_id
    prod_prices = dict(zip(products.product_id, products.price))
    prod_ids = products.product_id.to_numpy()
    hours = np.array(list(HOUR_WEIGHTS.keys()))
    hour_p = np.array(list(HOUR_WEIGHTS.values()), dtype=float)
    hour_p /= hour_p.sum()

    cust_signup = pd.to_datetime(customers.signup_date).dt.date.to_numpy()
    cust_ids = customers.customer_id.to_numpy()
    cust_loyal = customers.loyalty_member.to_numpy()
    # Some customers are daily regulars, most come in occasionally. Each customer gets a
    # fixed "visit appetite" derived from their id, so it stays stable across runs.
    cust_appetite = np.array([np.random.default_rng(int(c)).lognormal(0, 1.1) for c in cust_ids])
    cust_appetite = np.clip(cust_appetite, 0, 5.0)
    cust_appetite *= np.where(cust_loyal, 2.0, 1.0)

    for d in days:
        day_index = (d - history_start).days
        eligible_mask = cust_signup <= d
        elig_ids = cust_ids[eligible_mask]
        elig_loyal = cust_loyal[eligible_mask]
        elig_p = cust_appetite[eligible_mask]
        elig_p = elig_p / elig_p.sum() if len(elig_p) else elig_p
        weight_cache = {}
        price_mult = 1.0
        if price_increase_date and d >= price_increase_date:
            price_mult = 1 + PRICE_INCREASE_PCT

        for loc in LOCATIONS:
            loc_id = loc[0]
            n = _day_volume(loc, d, day_index, total_days)
            if n == 0:
                continue
            staff = employees[(employees.location_id == loc_id) &
                              (pd.to_datetime(employees.hire_date).dt.date <= d)].employee_id.to_numpy()
            if len(staff) == 0:
                staff = employees[employees.location_id == loc_id].employee_id.to_numpy()
            order_hours = np.random.choice(hours, size=n, p=hour_p)
            day_custs = (np.random.choice(len(elig_ids), size=n, p=elig_p)
                         if len(elig_ids) else np.zeros(n, dtype=int))
            for j, h in enumerate(np.sort(order_hours)):
                ts = datetime(d.year, d.month, d.day, int(h), random.randint(0, 59), random.randint(0, 59))
                cust = None
                channel = "In-Store"
                if len(elig_ids) and random.random() < 0.6:
                    k = day_custs[j]
                    cust = int(elig_ids[k])
                    if elig_loyal[k] and random.random() < 0.45:
                        channel = "Mobile App"
                if random.random() < 0.07:
                    channel = "Delivery"
                if channel == "Mobile App":
                    pay = "App Wallet"
                elif channel == "Delivery":
                    pay = "Card"
                else:
                    pay = random.choices(["Card", "Apple Pay", "Cash"], weights=[62, 23, 15])[0]
                status = "Refunded" if random.random() < 0.01 else "Completed"
                orders.append((oid, ts, loc_id, int(np.random.choice(staff)), cust, channel, pay, status))

                if h not in weight_cache:
                    weight_cache[h] = _product_weights(products, d, int(h))
                n_items = random.choices([1, 2, 3, 4], weights=[55, 30, 11, 4])[0]
                chosen = np.random.choice(prod_ids, size=n_items, replace=False, p=weight_cache[h])
                for pid in chosen:
                    qty = 1 if random.random() < 0.88 else random.randint(2, 4)
                    unit = round(float(prod_prices[pid]) * price_mult, 2)
                    disc = round(unit * qty * 0.10, 2) if (cust and random.random() < 0.08) else 0.0
                    items.append((iid, oid, int(pid), qty, unit, disc))
                    iid += 1
                oid += 1

    orders_df = pd.DataFrame(orders, columns=["order_id", "order_ts", "location_id", "employee_id",
                                              "customer_id", "channel", "payment_type", "status"])
    orders_df["customer_id"] = orders_df["customer_id"].astype("Int64")
    items_df = pd.DataFrame(items, columns=["order_item_id", "order_id", "product_id",
                                            "quantity", "unit_price", "discount"])
    return orders_df, items_df


# --------------------------------------------------------------------------- #
# Database helpers
# --------------------------------------------------------------------------- #
DDL = """
CREATE TABLE locations (
    location_id   INT PRIMARY KEY,
    name          TEXT NOT NULL,
    neighborhood  TEXT,
    city          TEXT,
    opened_date   DATE,
    seats         INT
);
CREATE TABLE products (
    product_id          INT PRIMARY KEY,
    name                TEXT NOT NULL,
    category            TEXT,
    size                TEXT,
    price               NUMERIC(8,2),
    unit_cost           NUMERIC(8,2),
    season_start_month  INT,
    season_end_month    INT,
    is_seasonal         BOOLEAN
);
CREATE TABLE employees (
    employee_id   INT PRIMARY KEY,
    first_name    TEXT,
    last_name     TEXT,
    location_id   INT REFERENCES locations(location_id),
    role          TEXT,
    hire_date     DATE,
    hourly_rate   NUMERIC(6,2)
);
CREATE TABLE customers (
    customer_id       INT PRIMARY KEY,
    first_name        TEXT,
    last_name         TEXT,
    email             TEXT,
    phone             TEXT,
    signup_date       DATE,
    loyalty_member    BOOLEAN,
    home_location_id  INT REFERENCES locations(location_id)
);
CREATE TABLE orders (
    order_id      BIGINT PRIMARY KEY,
    order_ts      TIMESTAMP NOT NULL,
    location_id   INT REFERENCES locations(location_id),
    employee_id   INT REFERENCES employees(employee_id),
    customer_id   INT REFERENCES customers(customer_id),
    channel       TEXT,
    payment_type  TEXT,
    status        TEXT
);
CREATE TABLE order_items (
    order_item_id  BIGINT PRIMARY KEY,
    order_id       BIGINT REFERENCES orders(order_id),
    product_id     INT REFERENCES products(product_id),
    quantity       INT,
    unit_price     NUMERIC(8,2),
    discount       NUMERIC(8,2)
);
CREATE INDEX idx_orders_ts ON orders(order_ts);
"""

TABLE_ORDER = ["locations", "products", "employees", "customers", "orders", "order_items"]


def connect():
    import psycopg2
    from dotenv import load_dotenv
    load_dotenv()
    url = os.environ.get("NEON_URL")
    if not url:
        raise SystemExit("NEON_URL is not set. Add it to your .env file (or GitHub secret).")
    # psycopg2 doesn't understand channel_binding in older libpq builds; drop it if present
    url = url.replace("&channel_binding=require", "").replace("channel_binding=require&", "")
    return psycopg2.connect(url)


def copy_df(conn, table: str, df: pd.DataFrame) -> None:
    """Fast bulk insert with Postgres COPY."""
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    cols = ",".join(df.columns)
    with conn.cursor() as cur:
        cur.copy_expert(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, NULL '\\N')", buf)
