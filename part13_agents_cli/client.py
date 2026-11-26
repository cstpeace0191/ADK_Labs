"""Reproduces the HTTP requests that agents-cli run --mode adk|a2a sends internally.

  python client.py adk "Tell me the weather in Seoul"   # ADK HTTP API: create session → POST /run_sse (SSE)
  python client.py a2a "What time is it in Tokyo now?"  # A2A: fetch Agent Card → POST /a2a/app (JSON-RPC message/send)
  python client.py card                                 # print only the Agent Card

Doing the same with agents-cli:
  agents-cli run --url http://127.0.0.1:8008 --mode adk --app-name app "Tell me the weather in Seoul"
  agents-cli run --url http://127.0.0.1:8008 --mode a2a --app-name app "What time is it in Tokyo now?"

First start the server:  python -m uvicorn app.fast_api_app:app --port 8008
To connect to a deployed agent, change the BASE_URL env var (Cloud Run requires an auth header → README).
"""
import json
import os
import sys
import uuid

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8008").rstrip("/")
APP = os.getenv("APP_NAME", "app")


def run_adk(text: str) -> None:
    user = "cli-user"
    # 1) Create a session: POST /apps/{app}/users/{user}/sessions  (an initial state can be passed)
    sid = requests.post(f"{BASE}/apps/{APP}/users/{user}/sessions",
                        json={"state": {"preferred_language": "Korean"}}, timeout=30).json()["id"]
    print(f"[session] {sid}")
    # 2) Run: POST /run_sse  → "data: {Event JSON}" lines are streamed
    body = {"app_name": APP, "user_id": user, "session_id": sid, "streaming": True,
            "new_message": {"role": "user", "parts": [{"text": text}]}}
    with requests.post(f"{BASE}/run_sse", json=body, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data: "):
                continue
            ev = json.loads(line[6:])
            if "error" in ev:
                print("[error]", ev["error"])
            if ev.get("partial"):  # streaming chunk: the same content arrives once more as the final event
                continue
            for p in (ev.get("content") or {}).get("parts", []):
                if fc := p.get("functionCall"):
                    print(f"[tool_call] {fc['name']}({json.dumps(fc.get('args', {}), ensure_ascii=False)})")
                elif fr := p.get("functionResponse"):
                    print(f"[tool_response] {fr['name']} -> {str(fr.get('response'))[:80]}...")
                elif p.get("text"):
                    print(f"[{ev.get('author')}] {p['text']}")


def get_card() -> dict:
    return requests.get(f"{BASE}/a2a/{APP}/.well-known/agent-card.json", timeout=30).json()


def run_a2a(text: str) -> None:
    card = get_card()  # 1) get the URL to call from the card
    card_url = card.get("url")
    if not card_url:
        interfaces = card.get("supportedInterfaces") or []
        if interfaces and isinstance(interfaces, list):
            card_url = interfaces[0].get("url")
    if not card_url:
        card_url = f"{BASE}/a2a/{APP}"
    if BASE not in card_url and "/a2a/" in card_url:
        path = card_url.split("/a2a/", 1)[1]
        card_url = f"{BASE}/a2a/{path}"

    print(f"[card] {card['name']} → {card_url}")
    rpc = {"jsonrpc": "2.0", "id": uuid.uuid4().hex, "method": "message/send",
           "params": {"message": {"role": "user", "messageId": uuid.uuid4().hex,
                                  "parts": [{"kind": "text", "text": text}]}}}
    # 2) JSON-RPC message/send → a Task (status + artifacts) comes back
    result = requests.post(card_url, json=rpc, timeout=300).json()["result"]
    print(f"[task] id={result['id']} state={result['status']['state']}")
    for art in result.get("artifacts", []):
        for p in art.get("parts", []):
            if p.get("kind") == "text":
                print(f"[agent] {p['text']}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "adk"
    msg = sys.argv[2] if len(sys.argv) > 2 else "Tell me the current weather and local time in Seoul"
    if mode == "card":
        print(json.dumps(get_card(), ensure_ascii=False, indent=2))
    elif mode == "a2a":
        run_a2a(msg)
    else:
        run_adk(msg)
