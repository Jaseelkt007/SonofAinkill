# to copy from postgres to sqlite3
import sqlite3
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

# Connect to PostgreSQL
pg_conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASS")
)
pg_cursor = pg_conn.cursor()
pg_cursor.execute("SELECT user_id, xp, level FROM xp_system")
rows = pg_cursor.fetchall()

# Create SQLite DB locally
sqlite_conn = sqlite3.connect("xp_data.db")
sqlite_cursor = sqlite_conn.cursor()
sqlite_cursor.execute("""
    CREATE TABLE IF NOT EXISTS xp_system (
        user_id TEXT PRIMARY KEY,
        xp INTEGER NOT NULL,
        level TEXT NOT NULL
    )
""")

# Insert data
for row in rows:
    sqlite_cursor.execute("""
        INSERT OR REPLACE INTO xp_system (user_id, xp, level)
        VALUES (?, ?, ?)
    """, row)

sqlite_conn.commit()
print("✅ PostgreSQL → SQLite backup complete!")

pg_conn.close()
sqlite_conn.close()
