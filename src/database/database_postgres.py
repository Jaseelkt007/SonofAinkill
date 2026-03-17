# database_postgres.py 
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()  # Only needed for local testing

# Load DB credentials from environment
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")

# Establish connection to PostgreSQL
conn = psycopg2.connect(
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASS
)
cursor = conn.cursor()

def init_db():
    """
    Initialize the database by creating the xp_system table if it doesn't exist.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS xp_system (
            user_id TEXT PRIMARY KEY,
            xp INTEGER NOT NULL DEFAULT 0,
            level TEXT NOT NULL
        )
    """)
    conn.commit()

def get_user_xp(user_id):
    """
    Get a user's XP and level from the database.
    """
    cursor.execute("SELECT xp, level FROM xp_system WHERE user_id = %s", (str(user_id),))
    return cursor.fetchone()

def update_user_xp(user_id, xp, level):
    """
    Insert or update the user's XP and level.
    """
    cursor.execute("""
        INSERT INTO xp_system (user_id, xp, level)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_id)
        DO UPDATE SET xp = EXCLUDED.xp, level = EXCLUDED.level
    """, (str(user_id), xp, level))
    conn.commit()
