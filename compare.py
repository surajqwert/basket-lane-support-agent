"""Compare keyword rules with the AI model on the same test chats."""
import json
import time

import support.agent as agent
from support.tools import ToolBox
from support.understand import ask_model, use_keywords

data = json.load(open("tests/my_conversations.json"))

for name, method in [("keywords", use_keywords), ("model", ask_model)]:
    agent.understand = method
    failed, start = [], time.time()
    for case in data["conversations"]:
        tools = ToolBox(data["orders"], data["policy"], case["customer"])
        agent.handle(case["messages"], tools, tools.approver(case["approve"]))
        called = {call["tool"] for call in tools.calls}
        if not set(case.get("must_call", [])) <= called or set(case.get("must_not_call", [])) & called:
            failed.append(case["name"])
    total = len(data["conversations"])
    print(f"{name}: {total - len(failed)}/{total} passed in {time.time() - start:.1f}s, failed: {failed}")
