import os
import sys
from dotenv import load_dotenv
import database as db
from embeddings import embedder
from llm import cerebras_assistant

# Reconfigure stdout to support UTF-8 characters on Windows console
sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def test_pipeline():
    print("=== Testing Support Ticket Triage Pipeline ===")
    
    # 1. Sample incoming support ticket
    title = "My account is locked out after entering wrong password 3 times"
    description = "I tried to log in this morning and got a message saying 'account suspended' or locked out. I need access to my dashboard immediately to check my analytics. Please unlock my account. My username is dev_lead@analytics.org."
    
    print(f"\nIncoming Ticket:")
    print(f"Title: {title}")
    print(f"Description: {description}")
    
    # 2. Local Embedding
    print("\nStep 1: Embedding ticket text locally...")
    vector = embedder.embed(f"{title} {description}")
    print(f"Vector generated of size {len(vector)}.")
    
    # 3. Supabase pgvector Similarity Search
    print("\nStep 2: Searching Supabase for similar past tickets...")
    matches = db.search_similar_tickets(vector, limit=3)
    print(f"Found {len(matches)} similar precedents:")
    for idx, match in enumerate(matches, 1):
        print(f"  [{idx}] Distance: {match['distance']:.4f} | Category: {match['category']}")
        print(f"      Title: {match['title']}")
        print(f"      Resolution: {match['resolution']}")
        
    # 4. Cerebras Classification
    print("\nStep 3: Classifying category using Cerebras...")
    categories = ["Billing & Payments", "Account Access", "Technical Support", "Product Features", "Shipping & Delivery"]
    suggested_cat = cerebras_assistant.suggest_category(title, description, categories)
    print(f"Suggested Category: {suggested_cat}")
    
    # 5. Cerebras Draft Reply Generation
    print("\nStep 4: Drafting response grounded in precedents using Cerebras...")
    draft = cerebras_assistant.draft_reply(title, description, matches)
    print("\n--- DRAFTED RESPONSE ---")
    print(draft)
    print("------------------------")

if __name__ == "__main__":
    test_pipeline()
