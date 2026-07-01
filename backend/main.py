import os
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

import database as db
from embeddings import embedder
from llm import cerebras_assistant

load_dotenv()

app = FastAPI(
    title="Support Ticket Triage Engine API",
    description="FastAPI backend to automatically embed incoming tickets, retrieve similar historical tickets from Supabase, and draft replies using Cerebras.",
    version="1.0.0"
)

# Enable CORS for React frontend (default Vite development port is 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local development ease, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supported categories for classification
CATEGORIES = [
    "Billing & Payments",
    "Account Access",
    "Technical Support",
    "Product Features",
    "Shipping & Delivery"
]

class TicketCreate(BaseModel):
    title: str
    description: str

class TicketUpdate(BaseModel):
    suggested_category: str = None
    suggested_reply: str = None
    status: str = None

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/tickets/incoming")
def list_incoming_tickets(status_filter: str = None):
    """
    Get all incoming tickets in the queue, optionally filtering by status (pending/resolved).
    """
    try:
        tickets = db.get_incoming_tickets(status=status_filter)
        return {"tickets": tickets}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database retrieval failed: {str(e)}"
        )

@app.post("/api/tickets/incoming", status_code=status.HTTP_201_CREATED)
def create_and_triage_ticket(ticket: TicketCreate):
    """
    Submit a new incoming ticket. This automatically:
    1. Embeds the ticket locally on CPU.
    2. Queries Supabase using pgvector for the top 5 most similar past tickets.
    3. Runs Cerebras to suggest a category and draft a grounded response.
    4. Saves the ticket to the database triage queue.
    """
    if not ticket.title.strip() or not ticket.description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Title and description cannot be empty."
        )

    try:
        # Step 1: Embed ticket title + description locally
        search_text = f"{ticket.title} {ticket.description}"
        ticket_vector = embedder.embed(search_text)

        # Step 2: Query Supabase pgvector for top 5 similar past resolved tickets
        similar_past_tickets = db.search_similar_tickets(ticket_vector, limit=5)

        # Step 3: Call Cerebras for suggested category and grounded draft response
        suggested_cat = cerebras_assistant.suggest_category(
            ticket.title, ticket.description, CATEGORIES
        )
        # If model returned something weird, fallback
        if suggested_cat not in CATEGORIES:
            suggested_cat = CATEGORIES[2] # Fallback to Technical Support

        draft_reply = cerebras_assistant.draft_reply(
            ticket.title, ticket.description, similar_past_tickets
        )

        # Step 4: Insert the ticket into the incoming_tickets table
        new_ticket = db.insert_incoming_ticket(
            title=ticket.title,
            description=ticket.description,
            status="pending",
            suggested_category=suggested_cat,
            suggested_reply=draft_reply
        )

        return {
            "ticket": new_ticket,
            "similar_precedents": similar_past_tickets
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Triage pipeline failed: {str(e)}"
        )

@app.get("/api/tickets/incoming/{ticket_id}/similar")
def get_similar_precedents(ticket_id: int):
    """
    Retrieve the top 5 similar precedent resolutions for a specific incoming ticket.
    """
    # Fetch the ticket details first
    conn = db.get_db_connection()
    cur = conn.cursor(cursor_factory=db.RealDictCursor)
    try:
        cur.execute("SELECT title, description FROM incoming_tickets WHERE id = %s;", (ticket_id,))
        ticket = cur.fetchone()
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticket with ID {ticket_id} not found."
            )
        
        # Embed the text to search
        search_text = f"{ticket['title']} {ticket['description']}"
        vector = embedder.embed(search_text)
        similar = db.search_similar_tickets(vector, limit=5)
        return {"similar_precedents": similar}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query similar tickets: {str(e)}"
        )
    finally:
        cur.close()
        conn.close()

@app.put("/api/tickets/incoming/{ticket_id}")
def update_ticket_details(ticket_id: int, updates: TicketUpdate):
    """
    Allows support agents to edit the suggested category, edit the reply draft,
    or manually change status.
    """
    try:
        db.update_incoming_ticket(
            ticket_id=ticket_id,
            status=updates.status,
            suggested_category=updates.suggested_category,
            suggested_reply=updates.suggested_reply
        )
        return {"message": f"Ticket {ticket_id} updated successfully."}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update ticket: {str(e)}"
        )

@app.delete("/api/tickets/incoming/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: int):
    """
    Removes a ticket from the triage queue.
    """
    try:
        db.delete_incoming_ticket(ticket_id)
        return
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete ticket: {str(e)}"
        )
