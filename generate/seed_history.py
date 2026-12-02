"""
Create the Bayou Brew source database in Neon and fill it with ~12 months of history.

    python generate/seed_history.py            # 365 days ending yesterday
    python generate/seed_history.py --days 90  # smaller test run

WARNING: drops and recreates all six tables.
"""
import argparse
import random
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import bayou_data as bd  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--customers", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--if-empty", action="store_true",
                    help="only seed when the database has no orders table yet (safe for automation)")
    args = ap.parse_args()

    if args.if_empty:
        conn = bd.connect()
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.orders') IS NOT NULL")
            exists = cur.fetchone()[0]
        conn.close()
        if exists:
            print("Source database already has data; skipping seed.")
            return

    random.seed(args.seed)
    np.random.seed(args.seed)
    bd.fake.seed_instance(args.seed)

    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=args.days - 1)
    july1 = date(start.year if start.month <= 7 else start.year + 1, 7, 1)
    price_increase = july1 if start <= july1 <= end else None

    t0 = time.time()
    print(f"Building data for {start} → {end} ({args.days} days)")
    locations = bd.build_locations()
    products = bd.build_products()
    employees = bd.build_employees(start)
    # most customers signed up before the window, the rest trickle in during it
    early = bd.build_customers(int(args.customers * 0.6), start - timedelta(days=700), start)
    later = bd.build_customers(args.customers - len(early), start, end, first_id=len(early) + 1)
    customers = pd.concat([early, later], ignore_index=True)

    days = [start + timedelta(days=i) for i in range(args.days)]
    orders, items = bd.build_orders(days, customers, employees, products, 1, 1,
                                    price_increase, start, args.days)
    print(f"  {len(customers):,} customers, {len(orders):,} orders, {len(items):,} order items "
          f"({time.time() - t0:.0f}s)")

    conn = bd.connect()
    with conn:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS order_items, orders, customers, employees, products, locations CASCADE;")
            cur.execute(bd.DDL)
        for name, df in [("locations", locations), ("products", products), ("employees", employees),
                         ("customers", customers), ("orders", orders), ("order_items", items)]:
            bd.copy_df(conn, name, df)
            print(f"  loaded {name:<12} {len(df):>8,} rows")
    conn.close()
    print(f"Done in {time.time() - t0:.0f}s. Neon is ready.")


if __name__ == "__main__":
    main()
