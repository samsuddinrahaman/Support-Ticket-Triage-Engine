import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

def insert_historical_ticket(title: str, description: str, category: str, resolution: str, embedding: list[float]):
    """
    Inserts a resolved ticket with its vector embedding.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # PostgreSQL with pgvector allows sending vector as a list of floats (represented as string [v1, v2, ...])
        cur.execute(
            """
            INSERT INTO tickets (title, description, category, resolution, embedding)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (title, description, category, resolution, embedding)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def search_similar_tickets(embedding: list[float], limit: int = 5) -> list[dict]:
    """
    Finds the top N most similar resolved tickets using pgvector's cosine distance operator (<=>).
    """
    conn = get_db_connection()
    # RealDictCursor returns rows as dictionaries instead of tuples
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            SELECT id, title, description, category, resolution, (embedding <=> %s::vector) AS distance
            FROM tickets
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (embedding, embedding, limit)
        )
        results = cur.fetchall()
        return [dict(row) for row in results]
    except Exception as e:
        raise e
    finally:
        cur.close()
        conn.close()

def insert_incoming_ticket(title: str, description: str, status: str = 'pending', suggested_category: str = None, suggested_reply: str = None) -> dict:
    """
    Adds a new incoming ticket to the triage queue.
    """
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            INSERT INTO incoming_tickets (title, description, status, suggested_category, suggested_reply)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, title, description, status, suggested_category, suggested_reply, created_at;
            """,
            (title, description, status, suggested_category, suggested_reply)
        )
        new_ticket = cur.fetchone()
        conn.commit()
        return dict(new_ticket)
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def get_incoming_tickets(status: str = None) -> list[dict]:
    """
    Retrieves incoming tickets, optionally filtering by status.
    """
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        if status:
            cur.execute("SELECT * FROM incoming_tickets WHERE status = %s ORDER BY created_at DESC;", (status,))
        else:
            cur.execute("SELECT * FROM incoming_tickets ORDER BY created_at DESC;")
        results = cur.fetchall()
        return [dict(row) for row in results]
    except Exception as e:
        raise e
    finally:
        cur.close()
        conn.close()

def update_incoming_ticket(ticket_id: int, status: str = None, suggested_category: str = None, suggested_reply: str = None):
    """
    Updates the status or draft content of an incoming ticket in the queue.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        updates = []
        params = []
        if status is not None:
            updates.append("status = %s")
            params.append(status)
        if suggested_category is not None:
            updates.append("suggested_category = %s")
            params.append(suggested_category)
        if suggested_reply is not None:
            updates.append("suggested_reply = %s")
            params.append(suggested_reply)
        
        if not updates:
            return
            
        params.append(ticket_id)
        query = f"UPDATE incoming_tickets SET {', '.join(updates)} WHERE id = %s;"
        cur.execute(query, tuple(params))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def delete_incoming_ticket(ticket_id: int):
    """
    Removes a ticket from the queue (e.g. after it is resolved/sent).
    """
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM incoming_tickets WHERE id = %s;", (ticket_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()
