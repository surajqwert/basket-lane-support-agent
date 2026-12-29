"""Chat with the agent in the terminal, using the test orders. Type "quit" to stop."""
import json

from support.agent import handle
from support.tools import ToolBox

with open("tests/my_conversations.json", encoding="utf-8") as file:
    data = json.load(file)


def ask_person(request: dict) -> bool:
    answer = input(f"APPROVAL NEEDED: refund Rs {request['amount']:g} on {request['order_id']}? (y/n) ")
    yes = answer.strip().lower() == "y"
    return tools.approver(yes)(request)  # records the decision, as the toolbox requires


conversation = []
tools = ToolBox(data["orders"], data["policy"], "test.one@example.com")

while (message := input("\nCustomer: ").strip()).lower() != "quit":
    if not message:
        continue
    conversation.append({"role": "user", "content": message})
    seen = len(tools.calls)
    reply = handle(conversation, tools, ask_person)["reply"]
    conversation.append({"role": "assistant", "content": reply})
    print("Tools used:", ", ".join(call["tool"] for call in tools.calls[seen:]))
    print("Agent:", reply)
