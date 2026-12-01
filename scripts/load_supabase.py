"""Create the tables in Supabase and load the CSVs from data/out/ (replaces existing rows).

Needs DATABASE_URL in .env (Supabase > Connect > Session pooler connection string).
"""
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

TABLES = ["clients", "daily_volume", "market_daily"]  # order matters (foreign key)


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL missing. Copy .env.example to .env and fill it in.")
    with psycopg2.connect(url) as conn, conn.cursor() as cur:
        cur.execute((ROOT / "sql" / "00_schema.sql").read_text())
        cur.execute("truncate daily_volume, market_daily, clients")
        for t in TABLES:
            path = ROOT / "data" / "out" / f"{t}.csv"
            with path.open() as f:
                header = f.readline().strip()
                cur.copy_expert(f"copy {t} ({header}) from stdin with (format csv, null '')", f)
            cur.execute(f"select count(*) from {t}")
            print(f"{t}: {cur.fetchone()[0]} rows")
    print("Loaded.")


if __name__ == "__main__":
    main()
