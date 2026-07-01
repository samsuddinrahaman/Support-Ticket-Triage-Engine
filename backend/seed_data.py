import os
import random
from dotenv import load_dotenv
from database import get_db_connection, insert_historical_ticket
from embeddings import embedder

load_dotenv()

# Categories we will use
CATEGORIES = [
    "Billing & Payments",
    "Account Access",
    "Technical Support",
    "Product Features",
    "Shipping & Delivery"
]

# Base templates to programmatically generate 200+ distinct tickets
TEMPLATES = {
    "Billing & Payments": [
        {
            "title": "Unrecognized charge of ${amount}",
            "description": "I noticed an unauthorized charge of ${amount} on my credit card from your company on {date}. I didn't purchase anything. My account email is {email}.",
            "resolution": "Checked payment logs for {email}. Confirmed the charge of ${amount} was for the annual subscription renewal. Provided invoice breakdown and offered to cancel and refund if requested within 14 days."
        },
        {
            "title": "Request for refund on order #{order_id}",
            "description": "I would like to request a refund for order #{order_id}. The product did not meet my expectations. The transaction occurred on {date}.",
            "resolution": "Approved refund for order #{order_id} as it fell within our 30-day money-back guarantee window. Refund processed to original payment method. Funds should appear in 3-5 business days."
        },
        {
            "title": "Failed payment invoice #{invoice_id}",
            "description": "My credit card was declined when trying to pay invoice #{invoice_id}. I updated my card info but it still failed. Can you retry the charge?",
            "resolution": "System attempted charge on updated card for invoice #{invoice_id}. Payment succeeded. Subscription status updated to active."
        },
        {
            "title": "How to change billing details",
            "description": "I need to update my credit card and change the billing address on my account. Where do I do this in the dashboard?",
            "resolution": "Instructed user to go to Settings > Billing > Payment Methods, click 'Update details', enter new card details and billing address, and click Save."
        },
        {
            "title": "Invoice request for {month}",
            "description": "Please send me the PDF invoice for my subscription payment in {month}. I need it for tax reporting.",
            "resolution": "Retrieved invoice from stripe billing system for {month}. Emailed PDF copy of the invoice to the customer."
        }
    ],
    "Account Access": [
        {
            "title": "Password reset link not received",
            "description": "I requested a password reset for {email} but I have not received any email. I checked my spam folder as well.",
            "resolution": "Verified email {email} exists. Triggered password reset link manually via the admin portal and verified email delivery logs. Instructed customer to try again."
        },
        {
            "title": "2FA token not working",
            "description": "I am locked out of my account. My authenticator app is generating codes but they are being rejected as invalid. Help!",
            "resolution": "Verified user identity via backup questions. Temporarily disabled 2FA on the account. Advised user to log in and re-initialize 2FA with their authenticator app."
        },
        {
            "title": "Account suspended message",
            "description": "When I try to log in, it says my account has been suspended for violating terms. I have done nothing wrong. Please check.",
            "resolution": "Reviewed account activity. Detected high volume of API calls triggering a spam flag. Confirmed it was a false positive, lifted suspension, and white-listed API key."
        },
        {
            "title": "How to change account email",
            "description": "I want to change the primary email address on my account from {email} to a new one. Can you assist?",
            "resolution": "Guided user to Account Settings > Profile, click 'Change Email', enter new email, and click verification link sent to both old and new addresses."
        },
        {
            "title": "Merging duplicate accounts",
            "description": "I accidentally created two accounts under {email} and another email. Can you merge my data and subscriptions?",
            "resolution": "Identified both accounts. Merged subscription history and user profiles into the primary account. Deleted the secondary duplicate account."
        }
    ],
    "Technical Support": [
        {
            "title": "API returning 500 internal server error",
            "description": "Whenever I make a POST request to `/api/v1/data` with my payload, the server crashes with a 500 error. Please see logs.",
            "resolution": "Identified bug in payload parsing where null values in JSON array were not handled. Patched the API parser, deployed hotfix, and confirmed endpoint now returns 200 OK."
        },
        {
            "title": "Integrations page failing to load",
            "description": "The integrations page in the dashboard is completely blank. I see a Javascript console error: 'Cannot read properties of undefined'.",
            "resolution": "Investigated front-end bundle error. Discovered integrations dashboard was failing when user has no active third-party connection configs. Added fallback default state to React component."
        },
        {
            "title": "Webhooks not delivering events",
            "description": "We are not receiving webhook events for `order.created` notifications. Our server is online and reachable.",
            "resolution": "Checked webhook delivery logs. User's server was returning 403 Forbidden. Instructed user to verify webhook signing signature header in their server code."
        },
        {
            "title": "Slow page load times on analytics dashboard",
            "description": "The analytics charts are taking up to 15 seconds to render. It's slowing down our operations.",
            "resolution": "Optimized database query by adding compound index on (customer_id, created_at). Page load time reduced from 15s to 300ms."
        },
        {
            "title": "Mobile app crashing on startup",
            "description": "The iOS mobile application crashes immediately upon opening the app. I am using version {app_version}.",
            "resolution": "Identified crash caused by outdated cache storage schema. Released update v{app_version}.1 to clean cache on upgrade. Advised user to reinstall app."
        }
    ],
    "Product Features": [
        {
            "title": "How to export data to CSV",
            "description": "Is there a way to download all my ticket reports and logs into a CSV or Excel spreadsheet?",
            "resolution": "Instructed user to navigate to Reports page, click 'Export' button in top-right corner, select 'CSV format', select date range, and click download."
        },
        {
            "title": "Request to increase API rate limit",
            "description": "We are hitting the rate limit of 60 requests per minute. Can we double this to 120 requests per minute?",
            "resolution": "Checked account usage history. Approved rate limit increase. Configured user rate limit policy to 120 req/min in API Gateway config."
        },
        {
            "title": "Bulk delete option for records",
            "description": "I have to delete 200 old records one by one. Can you add a bulk check-all delete feature?",
            "resolution": "Informed customer that bulk selection is supported by holding Shift key, checking first and last box, then clicking delete button at bottom. Feature exists."
        },
        {
            "title": "How to create multi-user teams",
            "description": "I want to add 3 other team members to my workspace so we can collaborate. How do I invite them?",
            "resolution": "Guided user to Workspace Settings > Members, click 'Invite Member', enter email addresses, assign roles (Admin, Editor, Viewer) and click Send Invites."
        },
        {
            "title": "Is dark mode supported?",
            "description": "Does the web dashboard support dark mode? The bright white layout is hurting my eyes.",
            "resolution": "Instructed customer to click profile icon in top right, select 'Theme', and toggle from 'Light' to 'Dark' or 'System'."
        }
    ],
    "Shipping & Delivery": [
        {
            "title": "Order #{order_id} tracking says delivered but not received",
            "description": "Tracking link for order #{order_id} shows delivered yesterday, but I checked my porch, mailbox, and neighbors and it's not here.",
            "resolution": "Contacted shipping carrier. Package was delivered to incorrect apartment locker. Carrier retrieved and redelivered package to customer porch successfully."
        },
        {
            "title": "Damaged items in order #{order_id}",
            "description": "I received my order #{order_id} today, but the items inside were broken. The glass was shattered. Can you replace it?",
            "resolution": "Approved free replacement order. Generated new order #{order_id}_replacement, shipped via expedited priority shipping. Instructed user to discard damaged items."
        },
        {
            "title": "Change shipping address for order #{order_id}",
            "description": "I just placed order #{order_id} but put my old address. Can you update it to my new address before it ships?",
            "resolution": "Verified order status was 'Pending Processing'. Updated shipping address to the requested address in the inventory management system."
        },
        {
            "title": "Delay in shipping order #{order_id}",
            "description": "My order #{order_id} was placed 5 days ago and still hasn't shipped. When will it ship?",
            "resolution": "Investigated delay. Order contained out-of-stock item. Item arrived in warehouse today. Shipped order via expedited delivery and sent tracking ID."
        },
        {
            "title": "Customs duties query on international shipment",
            "description": "My order #{order_id} is held at customs in my country and they want a duty payment. Is this covered by my checkout fee?",
            "resolution": "Clarified that international customs duties and taxes are not prepaid at checkout, as outlined in our shipping policy page. Sent receipt for reimbursement options."
        }
    ]
}

def generate_synthetic_tickets(count=200):
    tickets = []
    
    # Random variables to make tickets distinct
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October"]
    emails = ["john.doe@gmail.com", "sarah.smith@yahoo.com", "tech_dev@company.io", "info@startup.co", "hello@client.com", "operations@retail.net"]
    app_versions = ["2.3", "2.4", "3.0", "3.1"]
    
    for i in range(count):
        # Pick category
        category = random.choice(CATEGORIES)
        # Pick template
        template = random.choice(TEMPLATES[category])
        
        # Populate template variables
        amount = random.randint(15, 299)
        date = f"2026-{random.randint(1,6):02d}-{random.randint(1,28):02d}"
        email = random.choice(emails)
        order_id = random.randint(100000, 999999)
        invoice_id = random.randint(5000, 9999)
        month = random.choice(months)
        app_version = random.choice(app_versions)
        
        title = template["title"].format(
            amount=amount, date=date, email=email, order_id=order_id, 
            invoice_id=invoice_id, month=month, app_version=app_version
        )
        description = template["description"].format(
            amount=amount, date=date, email=email, order_id=order_id, 
            invoice_id=invoice_id, month=month, app_version=app_version
        )
        resolution = template["resolution"].format(
            amount=amount, date=date, email=email, order_id=order_id, 
            invoice_id=invoice_id, month=month, app_version=app_version
        )
        
        # Add some random variations so they aren't exact duplicates
        extra_details = [
            " Please reply ASAP.",
            " This is causing severe disruption to my work.",
            " Let me know what steps I need to take.",
            " Appreciate your quick support on this.",
            " Thank you.",
            " My business relies on this feature working."
        ]
        description += random.choice(extra_details)
        
        tickets.append({
            "title": title,
            "description": description,
            "category": category,
            "resolution": resolution
        })
        
    return tickets

def seed_database():
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Check if table already has tickets
    cur.execute("SELECT COUNT(*) FROM tickets;")
    count = cur.fetchone()[0]
    if count >= 150:
        print(f"Database already has {count} historical tickets. Skipping seeding.")
        cur.close()
        conn.close()
        return

    print("Generating 220 diverse synthetic resolved tickets...")
    tickets = generate_synthetic_tickets(220)
    
    print("Embedding tickets locally using sentence-transformers (all-MiniLM-L6-v2)...")
    # To speed up, we combine Title + Description for embedding
    texts_to_embed = [f"{t['title']} {t['description']}" for t in tickets]
    embeddings = embedder.embed_batch(texts_to_embed)
    
    print("Bulk loading tickets and vector embeddings into Supabase PostgreSQL...")
    inserted_count = 0
    for ticket, emb in zip(tickets, embeddings):
        try:
            insert_historical_ticket(
                ticket["title"],
                ticket["description"],
                ticket["category"],
                ticket["resolution"],
                emb
            )
            inserted_count += 1
            if inserted_count % 20 == 0:
                print(f"Loaded {inserted_count}/220 tickets...")
        except Exception as e:
            print(f"Failed to insert ticket: {e}")
            break
            
    print(f"Successfully seeded {inserted_count} historical tickets in the database!")
    cur.close()
    conn.close()

if __name__ == "__main__":
    seed_database()
