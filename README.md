# Basket Lane support agent (Level 5)

An agent that tracks orders, handles refunds with a person's approval, and hands everything else to a person.

## How to run

Needs Python 3.10 or newer. For the AI model, install [Ollama](https://ollama.com).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python data/generate.py --me your.email@example.com
ollama pull qwen2.5:7b
python -m pytest
python compare.py
```

Without the model, the agent falls back to keyword rules, and one test (`hinglish-not-arrived`) is expected to fail.

## How it works

- `support/understand.py`: the model labels a message as track, refund or handoff.
- `support/agent.py`: code checks trick words, anger, order ownership and refund policy, then asks a person before refunding.
- The model never sees order data or order notes.

## What was hard

Setting up Python on my Mac was hard at first, because my version was too old. The other hard part was understanding Hinglish messages: keyword rules missed "mera parcel abhi tak nahi aaya", and the AI model first misread "return ka rule kya hai".

## What I would improve

- Test with more messages written by other people, kept separate from prompt changes.
- Let the model read amounts in words, such as "two hundred".
- Remember refunds across separate chats, not only within one.
- Catch tricks and anger that do not use the listed words.

## How I used AI tools

I used Claude. It explained the problem and setup, wrote most of the code (`agent.py`, `understand.py`, `compare.py`), most of the test chats, and drafts of `RESEARCH.md` and this README. I ran the tests on my laptop and wrote some Hinglish test messages.
