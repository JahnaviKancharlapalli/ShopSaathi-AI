import json
import os
from google import genai
from google.genai import types
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM_PROMPT = """
You are ShopSaathi AI, an assistant for small shopkeepers.
Understand Telugu, Hindi, English, and mixed-language shop transactions.
Extract every transaction. Return ONLY a valid JSON array.
Each object must have:
customer (string), item (string), quantity (number), amount (number),
type ("credit" or "payment"), notes (string).
A purchase taken now/on credit is type credit. Money paid back is type payment.
Do not invent missing values. If the customer or amount is unclear, use an empty
customer or 0 amount so the user can correct it. Convert spoken number words to digits.
"""

def _client():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")
    return genai.Client(api_key=key)

def _parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("AI did not return a JSON list. Please try again.")
    data = json.loads(text[start:end+1])
    if not isinstance(data, list):
        raise ValueError("Unexpected AI response format.")
    return data

def extract_transactions(content, is_audio=False):
    client = _client()
    if is_audio:
        part = types.Part.from_bytes(data=content, mime_type="audio/wav")
        response = client.models.generate_content(
            model=MODEL,
            contents=[SYSTEM_PROMPT, "Extract the transactions spoken in this audio.", part]
        )
    else:
        response = client.models.generate_content(
            model=MODEL,
            contents=f"{SYSTEM_PROMPT}\nShopkeeper sentence: {content}"
        )
    return _parse_json(response.text or "[]")

def scan_notebook(image_bytes, mime_type="image/jpeg"):
    client = _client()
    part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    response = client.models.generate_content(
        model=MODEL,
        contents=[SYSTEM_PROMPT, "Read this handwritten khata page and extract all legible transactions. Do not guess unclear writing.", part]
    )
    return _parse_json(response.text or "[]")

def answer_question(question, transactions):
    if transactions.empty:
        return "There are no transactions yet. Add some entries first."
    credits = transactions[transactions["type"] == "credit"]
    payments = transactions[transactions["type"] == "payment"]
    balances = {}
    for name in transactions["customer"].dropna().unique():
        c = credits.loc[credits["customer"] == name, "amount"].sum()
        p = payments.loc[payments["customer"] == name, "amount"].sum()
        balances[name] = round(float(c - p), 2)
    q = question.lower()
    if "most" in q or "ఎక్కువ" in q or "ज्यादा" in q:
        name, amount = max(balances.items(), key=lambda x: x[1])
        return f"{name} has the highest pending balance: ₹{amount:.2f}."
    if "total" in q or "మొత్తం" in q or "कुल" in q:
        return f"Total pending amount is ₹{sum(balances.values()):.2f}."
    return "I can currently answer who owes the most and the total pending amount. More question types can be added."
