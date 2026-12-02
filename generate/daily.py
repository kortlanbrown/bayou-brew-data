"""
Simulate new business activity: adds orders for every day since the last order
up to yesterday (so it catches up if a run is skipped), plus a few new customers.

    python generate/daily.py

Run by GitHub Actions every morning.
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import bayou_data as bd  # noqa: E402


def main():
    conn = bd.connect()
    read = lambda q: pd.read_sql(q, conn)  # noqa: E731

    meta = read("""
        SELECT MIN(order_ts)::date AS first_day, MAX(order_ts)::date AS last_day,
               MAX(order_id) AS max_order, (SELECT MAX(order_item_id) FROM order_items) AS max_item,
               (SELECT MAX(customer_id) FROM customers) AS max_cust
        FROM orders
    """).iloc[0]
    yesterday = date.today() - timedelta(days=1)
    last_day = meta.last_day
    if last_day >= yesterday:
        print(f"Already up to date (last order day {last_day}). Nothing to add.")
        return

    days = [last_day + timedelta(days=i) for i in range(1, (yesterday - last_day).days + 1)]
    first_day = meta.first_day
    july1 = date(first_day.year if first_day.month <= 7 else first_day.year + 1, 7, 1)

    # a handful of new customers sign up each day
    n_new = sum(random.randint(2, 6) for _ in days)
    new_customers = bd.build_customers(n_new, days[0], days[-1], first_id=int(meta.max_cust) + 1)

    products = read("SELECT * FROM products ORDER BY product_id")
    products["price"] = products["price"].astype(float)
    employees = read("SELECT * FROM employees")
    customers = pd.concat([read("SELECT * FROM customers"), new_customers], ignore_index=True)

    orders, items = bd.build_orders(days, customers, employees, products,
                                    int(meta.max_order) + 1, int(meta.max_item) + 1,
                                    july1, first_day, 365)
    with conn:
        bd.copy_df(conn, "customers", new_customers)
        bd.copy_df(conn, "orders", orders)
        bd.copy_df(conn, "order_items", items)
    conn.close()
    print(f"Added {len(days)} day(s) {days[0]} → {days[-1]}: "
          f"{len(new_customers)} customers, {len(orders):,} orders, {len(items):,} items")


if __name__ == "__main__":
    main()
