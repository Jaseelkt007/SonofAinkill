import sqlite3 # SQLite module to interact with a local lightweight database

# Establish a connection to the SQLite database file
# If the file doesn't exist , it will be created automatically
conn = sqlite3.connect("xp_data.db")

# Create a cursor object to execute SQL queries
cursor = conn.cursor()

def init_db():
    '''
    Initialize the database by creating the xp_system table if it doesn't exist.
    This table stores each user's XP and level.
    PRIMARY key means each user_id should be unique, cannot be blank
    '''
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS xp_system (
                   user_id TEXT PRIMARY KEY,      -- Discord user ID (stores as text)
                   xp INTEGER NOT NULL DEFAULT 0, -- XP amount, start at 0
                   level TEXT NOT NULL            -- Rank title
                   )
                """)
    conn.commit() # Save changes to the database

def get_user_xp(user_id):
    # Retrieves XP and rank for user_id from the database
    cursor.execute("SELECT xp, level FROM xp_system WHERE user_id = ?", (str(user_id),)) # converted id to text for convience
    return cursor.fetchone() # Return None if the user isn't in the table , eg:  (150 , "Silver 1")

def update_user_xp(user_id, xp, level):
    # insert new row if its doesn't exist else (On CONFLICT) update xp and level
    cursor.execute("""
        INSERT INTO xp_system (user_id, xp, level)
        VALUES (?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET xp = ? , level = ?
                   """, (str(user_id),xp,level, xp, level))
    conn.commit() # Save changes to the database