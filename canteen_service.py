"""Deterministic, source-grounded answers for the canteen chatbot."""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def _read_json(filename: str) -> dict[str, Any]:
    path = DATA_DIR / filename
    try:
        with path.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not load {path.name}. Check the data file and try again.") from error


def load_knowledge() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    menu_data = _read_json("menu.json")
    faq_data = _read_json("faqs.json")
    items = menu_data.get("items")
    if not isinstance(items, list) or not items:
        raise RuntimeError("The menu data does not contain any menu items.")
    for item in items:
        if not isinstance(item, dict) or not {"name", "price", "category"}.issubset(item):
            raise RuntimeError("The menu data contains an invalid item record.")
    return items, faq_data


MENU_ITEMS, FAQ_DATA = load_knowledge()
MENU_HIGHLIGHTS = [
    {
        "name": item["name"],
        "price": item["price"],
        "category": item["category"],
        "emoji": item.get("emoji", "🍽️"),
        "availability": item.get("availability", "unverified"),
        "dietary": item.get("dietary", "unknown"),
    }
    for item in MENU_ITEMS
]


def _normalize(text: str) -> str:
    text = text.lower().replace("’", "'").replace("₹", " rupees ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(phrase)}\b", text) for phrase in phrases)


def _price(item: dict[str, Any]) -> str:
    return f"₹{item['price']}"


def _format_items(items: list[dict[str, Any]], limit: int = 12) -> str:
    lines = [f"• {item['name']} — {_price(item)}" for item in items[:limit]]
    if len(items) > limit:
        lines.append(f"…and {len(items) - limit} more. Ask me for a category to narrow it down.")
    return "\n".join(lines)


def _match_item(question: str) -> dict[str, Any] | None:
    normalized = _normalize(question)
    aliases = {"biryani": "biriyani", "dosa": "masala dosa"}
    for alias, canonical in aliases.items():
        normalized = re.sub(rf"\b{re.escape(alias)}\b", canonical, normalized)

    for item in sorted(MENU_ITEMS, key=lambda value: len(value["name"]), reverse=True):
        name = _normalize(item["name"])
        without_portion = re.sub(r" quarter$", "", name)
        if re.search(rf"\b{re.escape(name)}\b", normalized) or re.search(
            rf"\b{re.escape(without_portion)}\b", normalized
        ):
            return item

    query_tokens = [token for token in normalized.split() if len(token) > 2]
    ranked: list[tuple[float, dict[str, Any]]] = []
    for item in MENU_ITEMS:
        name_tokens = _normalize(item["name"]).replace(" quarter", "").split()
        token_scores = [
            max((SequenceMatcher(None, token, name_token).ratio() for token in query_tokens), default=0)
            for name_token in name_tokens
        ]
        score = sum(token_scores) / len(token_scores) if token_scores else 0
        if score >= 0.72:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    if not ranked or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.04):
        return None
    return ranked[0][1]


def _category_items(category: str) -> list[dict[str, Any]]:
    return [item for item in MENU_ITEMS if item["category"] == category]


def _faq_answer(topic: str) -> str:
    return next(faq["answer"] for faq in FAQ_DATA.get("faqs", []) if faq["topic"] == topic)


def answer_question(question: str) -> dict[str, Any]:
    """Answer supported canteen questions without generating unverified facts."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Please enter a question.")
    query = _normalize(question)
    if not query:
        return {"reply": "I couldn’t make that out. Ask me about a menu item, its price, or canteen information."}

    unknown = FAQ_DATA.get("unknown_facts", {})
    item = _match_item(query)

    if _contains_any(query, ("hello", "hi", "hey", "good morning", "good afternoon")):
        return {"reply": "Hey! 👋 I can help with the listed menu, prices, dietary options, and canteen FAQs. What would you like to know?"}
    if _contains_any(query, ("allergen", "allergens", "allergy", "allergies", "ingredient", "ingredients")):
        return {"reply": f"{unknown.get('ingredients_and_allergens', 'Verified ingredient and allergen details are not available.')} Please check with canteen staff before ordering."}
    if _contains_any(query, ("open", "close", "timing", "timings", "hours", "opening", "closing")):
        return {"reply": unknown.get("opening_hours", "Opening times are not available in the source.")}
    if _contains_any(query, ("where", "location", "address", "located")):
        return {"reply": unknown.get("location", "The canteen location is not available in the source.")}
    if _contains_any(query, ("payment", "pay", "cash", "upi", "card", "online")):
        return {"reply": unknown.get("payment_methods", "Payment methods are not confirmed.") + " Please ask canteen management."}
    if _contains_any(query, ("today special", "today s special", "todays special", "special today", "daily special")):
        return {"reply": unknown.get("todays_special", "No daily special is listed.") + " The menu does list Mandhi specials; ask if you’d like their prices."}
    if _contains_any(query, ("dinner", "evening meal")):
        return {"reply": unknown.get("dinner", "Dinner details are not available in the source.")}

    if _contains_any(query, ("available now", "currently available", "in stock", "still have", "is available", "are available", "availability")):
        if item:
            return {"reply": f"{item['name']} is listed at {_price(item)}, but current stock isn’t verified. Please check at the counter."}
        category_question = _contains_any(query, ("snack", "snacks", "breakfast", "lunch", "dessert", "desserts", "vegetarian", "veg", "menu"))
        if not category_question:
            return {"reply": unknown.get("current_availability", "Current availability is not confirmed.")}

    dietary_question = _contains_any(query, ("vegetarian", "veg", "veggie", "non vegetarian", "non veg", "nonveg"))
    if dietary_question and item:
        dietary = item.get("dietary", "unknown")
        if dietary == "unknown":
            return {"reply": f"The source doesn’t verify whether {item['name']} is vegetarian. Please ask the canteen staff about its ingredients."}
        label = "vegetarian" if dietary == "vegetarian" else "non-vegetarian"
        return {"reply": f"{item['name']} is identified as {label} in the menu information. Current availability isn’t verified."}
    if _contains_any(query, ("vegetarian", "vegetarian options", "veg options", "veggie", "veg food")):
        options = [entry for entry in MENU_ITEMS if entry.get("dietary") == "vegetarian"]
        return {"reply": "Vegetarian options identified in the source:\n" + _format_items(options) + "\nOther items’ dietary details are not specified; please confirm with staff."}
    if _contains_any(query, ("non vegetarian", "non veg", "nonveg")):
        options = [entry for entry in MENU_ITEMS if entry.get("dietary") == "non-vegetarian"]
        return {"reply": "Items identified as non-vegetarian in the menu:\n" + _format_items(options) + "\nFor other items, dietary details are not specified."}

    price_limit = re.search(r"(?:under|below|less than|upto|up to)\s*(?:₹|rs\.?\s*)?(\d+)", question, re.IGNORECASE)
    if price_limit:
        limit = int(price_limit.group(1))
        options = sorted((entry for entry in MENU_ITEMS if entry["price"] < limit), key=lambda entry: entry["price"])
        if not options:
            return {"reply": f"I don’t find any listed items priced below ₹{limit}."}
        return {"reply": f"Listed items under ₹{limit}:\n" + _format_items(options) + "\nCurrent availability isn’t verified."}

    if _contains_any(query, ("breakfast", "morning menu")):
        return {"reply": "Breakfast items listed in the menu:\n" + _format_items(_category_items("Breakfast")) + "\nCurrent availability isn’t verified."}
    if _contains_any(query, ("snack", "snacks", "quick bite", "quick bites")):
        return {"reply": "Snacks and quick bites listed:\n" + _format_items(_category_items("Snacks & Quick Bites")) + "\nCurrent availability isn’t verified."}
    if _contains_any(query, ("lunch", "lunch menu")):
        categories = ("Lunch", "Chicken & Vegetarian Curries", "Mandhi Specials", "Indian Breads")
        options = [entry for entry in MENU_ITEMS if entry["category"] in categories]
        return {"reply": "Lunch and meal items listed:\n" + _format_items(options) + "\nThe source doesn’t provide serving times or current availability."}
    if _contains_any(query, ("dessert", "desserts", "sweet", "ice cream", "waffle")) and not item:
        return {"reply": "Desserts and sweet treats listed:\n" + _format_items(_category_items("Desserts & Sweet Treats")) + "\nCurrent availability isn’t verified."}

    if _contains_any(query, ("menu", "food list", "what do you have", "what can i get", "show me")) and not item:
        categories: dict[str, list[dict[str, Any]]] = {}
        for entry in MENU_ITEMS:
            categories.setdefault(entry["category"], []).append(entry)
        preview = "\n".join(f"{category}: {', '.join(entry['name'] for entry in entries)}" for category, entries in categories.items())
        return {"reply": "Here’s the menu from the canteen’s provided list (prices are in ₹):\n" + preview + "\nCurrent stock isn’t verified. Ask about a category or item for prices."}

    if item:
        if _contains_any(query, ("price", "cost", "how much", "rate")):
            return {"reply": f"{item['name']} is listed at {_price(item)}. Current availability isn’t verified."}
        return {"reply": f"{item['name']} is listed under {item['category']} at {_price(item)}. Current availability isn’t verified."}

    if _contains_any(query, ("cheapest", "least expensive", "lowest price")):
        cheapest = min(MENU_ITEMS, key=lambda entry: entry["price"])
        return {"reply": f"{cheapest['name']} is the lowest-priced listed item at {_price(cheapest)}."}
    if _contains_any(query, ("bulk order", "bulk orders")):
        return {"reply": _faq_answer("bulk_orders")}
    if _contains_any(query, ("parcel", "takeaway", "packing charge")):
        return {"reply": _faq_answer("parcel")}
    if _contains_any(query, ("feedback", "suggestion")):
        return {"reply": _faq_answer("feedback")}

    return {"reply": "I’m not sure which canteen detail you mean. Try asking about a menu item or price, breakfast, lunch, snacks, vegetarian options, allergens, or canteen timings."}
