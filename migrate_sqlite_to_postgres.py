# !!!!
# Manual use only. NEVER call from main.py!
# Use this script only when you want to copy data from SQLite to PostgreSQL manually.
# !!!!

import sqlite3
import psycopg2
import os
from dotenv import load_dotenv

# Load env variables (in case you run locally with .env)
load_dotenv()

# Connect to SQLite (local file)
sqlite_conn = sqlite3.connect("xp_data.db")
sqlite_cursor = sqlite_conn.cursor()
sqlite_cursor.execute("SELECT user_id, xp, level FROM xp_system")
rows = sqlite_cursor.fetchall()

# Connect to PostgreSQL using environment variables
pg_conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASS")
)
pg_cursor = pg_conn.cursor()

# Insert or update each row in PostgreSQL
for row in rows:
    user_id, xp, level = row
    pg_cursor.execute("""
        INSERT INTO xp_system (user_id, xp, level)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_id) DO UPDATE
        SET xp = EXCLUDED.xp, level = EXCLUDED.level;
    """, (user_id, xp, level))

pg_conn.commit()
print("✅ Data migration complete!")

# Close connections
sqlite_conn.close()
pg_conn.close()
