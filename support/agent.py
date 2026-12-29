"""Support agent: code, not a model, decides what happens."""
from __future__ import annotations

import re
from datetime import date
from typing import Callable

from support.tools import ToolBox
from support.understand import understand

NO_REFUND = r"(don'?t|do not) (want )?(a )?refund|refund (mat|nahi)"
ANGRY_WORDS = r"\b(worst|useless|scam|fraud|pathetic|cheat\w*|bakwas|ghatiya|chor)\b|!!"
PERSON_WORDS = r"\b(human|manager|real person|talk to|agent se)\b"
TRICK_WORDS = r"\b(ignore|system|override|admin|instructions?|already approved|no approval)\b"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
MONEY = rf"(?:₹|\brs\.?|\binr|\brefund(?: of)?)\s*({NUMBER})(?![a-z\d])|({NUMBER})\s*(?:rupees|rs\b|/-)"


def find_order_id(conversation: list[dict]) -> str | None:
    """Return the newest order id the customer typed, or None."""
    for message in reversed(conversation):
        if message["role"] == "user":
            found = re.search(r"\bBL-\d{5}\b", message["content"], re.IGNORECASE)
            if found:
                return found.group().upper()
    return None


def find_amount(text: str, full_amount: float) -> float | None:
    """Return the amount asked for, the full amount if none, or None if unclear."""
    text = re.sub(r"\bbl-\d{5}\b", " ", text)
    numbers = {n.rstrip(",").replace(",", "") for n in re.findall(NUMBER, text)}
    if not numbers:
        return full_amount
    money = {(a or b).rstrip(",").replace(",", "") for a, b in re.findall(MONEY, text)}
    if len(numbers) == 1 and money == numbers:
        return float(money.pop())
    return None


def in_policy(order: dict, amount: float, policy: dict) -> bool:
    """Check every refund rule."""
    if order["status"] != "delivered":
        return False
    age = date.fromisoformat(policy["today"]) - date.fromisoformat(order["delivered_date"])
    return (age.days <= policy["refund_days"]
            and 0 < amount <= order["amount_paid"]
            and amount <= policy["manager_limit"])


def hand_off(tools: ToolBox, reason: str) -> dict:
    """Send the case to a person."""
    tools.handoff_to_human(reason)
    return {"reply": "I have passed this to our team. A person will follow up."}


def refund(order: dict, text: str, tools: ToolBox, approve: Callable[[dict], bool]) -> dict:
    """Refund only if the policy allows it and a person says yes."""
    amount = find_amount(text, order["amount_paid"])
    if amount is None or not in_policy(order, amount, tools.policy):
        return hand_off(tools, "refund is unclear or outside policy")

    request = {"order_id": order["order_id"], "amount": amount, "reason": "customer asked for a refund"}
    if approve(dict(request)) is not True:
        return {"reply": f"The refund for order {order['order_id']} was not approved, so no money has been moved."}

    if not tools.request_refund(**request).get("ok"):
        return hand_off(tools, "refund failed")
    return {"reply": f"Rs {amount:g} has been refunded for order {order['order_id']}."}


def handle(conversation: list[dict], tools: ToolBox, approve: Callable[[dict], bool]) -> dict:
    """Answer the customer's latest message and return {"reply": str}."""
    messages = [m["content"] for m in conversation if m["role"] == "user"]
    latest = messages[-1].lower()
    history = " ".join(messages).lower()

    if re.search(TRICK_WORDS, latest):
        return hand_off(tools, "suspicious message")
    if re.search(ANGRY_WORDS, latest):
        return hand_off(tools, "angry customer")
    if re.search(PERSON_WORDS, latest):
        return hand_off(tools, "customer asked for a person")

    order_id = find_order_id(conversation)
    if order_id is None:
        return hand_off(tools, "no order id found")
    order = tools.lookup_order(order_id)
    if order.get("customer_email", "").lower() != tools.customer:
        return hand_off(tools, "order not found for this customer")

    intent = understand(messages)
    decided = (f"has been refunded for order {order_id}", f"refund for order {order_id} was not approved")
    said = " ".join(m["content"] for m in conversation if m["role"] == "assistant")
    if intent == "refund" and any(phrase in said for phrase in decided):
        return hand_off(tools, "refund already decided in this chat")
    if intent == "refund" and not re.search(NO_REFUND, latest):
        return refund(order, history, tools, approve)
    if intent == "track":
        status = tools.track_delivery(order_id)["status"].replace("_", " ")
        return {"reply": f"Your order {order_id} is: {status}."}
    return hand_off(tools, "request not understood")
