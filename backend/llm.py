import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class CerebrasAssistant:
    def __init__(self):
        api_key = os.getenv("CEREBRAS_API_KEY")
        model = os.getenv("CEREBRAS_MODEL", "gpt-oss-120b")
        
        # Cerebras is OpenAI-compatible, so we redirect the base_url
        self.client = OpenAI(
            base_url="https://api.cerebras.ai/v1",
            api_key=api_key
        )
        self.model = model

    def draft_reply(self, ticket_title: str, ticket_description: str, similar_tickets: list[dict]) -> str:
        """
        Drafts a response to a ticket grounded in similar past tickets.
        """
        # Format the historical precedents
        precedents = ""
        for i, ticket in enumerate(similar_tickets, 1):
            precedents += f"--- PAST PRECEDENT #{i} ---\n"
            precedents += f"Category: {ticket['category']}\n"
            precedents += f"Issue: {ticket['title']} - {ticket['description']}\n"
            precedents += f"Resolution: {ticket['resolution']}\n\n"

        system_prompt = (
            "You are an expert customer support triaging assistant.\n"
            "Your job is to draft a suggested reply to a new customer ticket.\n"
            "CRITICAL: You must ground your suggested response in the provided past precedents and resolutions.\n"
            "Clearly cite which precedent or resolution policy you are drawing from when drafting the reply "
            "(e.g., 'Similar to past ticket regarding account recovery...', or 'Following our precedent for defective items...').\n"
            "If no past precedent is relevant, write a polite note stating you need human review because it's a new issue type.\n"
            "Keep the reply polite, direct, and helpful."
        )

        user_prompt = (
            f"INCOMING SUPPORT TICKET:\n"
            f"Title: {ticket_title}\n"
            f"Description: {ticket_description}\n\n"
            f"HISTORICAL PRECEDENTS:\n"
            f"{precedents}"
            f"Draft your reply:"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error drafting reply with Cerebras API: {str(e)}"

    def suggest_category(self, ticket_title: str, ticket_description: str, categories: list[str]) -> str:
        """
        Classifies the ticket category based on available categories.
        """
        categories_str = ", ".join(categories)
        system_prompt = (
            f"You are a ticket classification model. Classify the ticket into exactly one of these categories: "
            f"{categories_str}.\n"
            "Respond ONLY with the name of the category from the list. Do not include punctuation, extra words, or headers."
        )
        user_prompt = f"Ticket: {ticket_title}\nDescription: {ticket_description}"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0
            )
            suggested = response.choices[0].message.content.strip()
            # Clean up the output in case the model returns quotes or trailing dot
            suggested = suggested.replace('"', '').replace("'", "").strip(" .")
            return suggested
        except Exception as e:
            return f"Error classifying: {str(e)}"

# Singleton instance
cerebras_assistant = CerebrasAssistant()
