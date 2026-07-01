import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

def init_database():
    print("Connecting to Supabase PostgreSQL database...")
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # 1. Enable pgvector extension
        print("Enabling pgvector extension...")
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # 2. Create historical tickets table (for reference/similarity search)
        print("Creating 'tickets' table for historical data...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                resolution TEXT NOT NULL,
                embedding vector(384) -- 384 dimensions for local all-MiniLM-L6-v2
            );
        """)
        
        # 3. Create incoming tickets table (for triage queue)
        print("Creating 'incoming_tickets' table for triage queue...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS incoming_tickets (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'pending', -- 'pending' or 'resolved'
                suggested_category TEXT,
                suggested_reply TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        print("Database initialized successfully!")
    except Exception as e:
        print(f"Error initializing database: {e}")
        print("Please double check if your connection string or password is correct (and if square brackets are stripped).")

if __name__ == "__main__":
    init_database()
