"""Probe: does automatic function calling return function_call.id in FunctionResponse?
Author: Sandeep Belgavi. Offline: httpx.MockTransport serves both model turns; ids are mocked."""
import json, sys
import httpx2 as httpx
from google import genai
from google.genai import types

def order_status(order_id: str) -> str:
    """Returns the status of a book order."""
    return {"B-1001": "shipped", "B-1002": "packing"}[order_id]

calls = [{"functionCall": {"id": "call_a", "name": "order_status", "args": {"order_id": "B-1001"}}},
         {"functionCall": {"id": "call_b", "name": "order_status", "args": {"order_id": "B-1002"}}}]

def turn(parts):
    return {"candidates": [{"content": {"role": "model", "parts": parts}, "finishReason": "STOP"}]}

sent = []
def respond(request):
    sent.append(json.loads(request.content))
    body = turn(calls) if len(sent) == 1 else turn([{"text": "B-1001 shipped, B-1002 packing."}])
    return httpx.Response(200, json=body)

client = genai.Client(api_key="-".join(["offline", "probe"]),  # placeholder; the mock transport never checks it
     http_options=types.HttpOptions(
    httpx_client=httpx.Client(transport=httpx.MockTransport(respond))))
r = client.models.generate_content(model="gemini-probe", contents="Where are orders B-1001 and B-1002?",
    config=types.GenerateContentConfig(tools=[order_status]))
second = sent[1]["contents"][-1]["parts"]
out = {"genai": genai.__version__, "requests": len(sent), "text": r.text,
       "responses": [{"name": p["functionResponse"]["name"], "id": p["functionResponse"].get("id"),
                      "response": p["functionResponse"]["response"]} for p in second]}
RESULT = out

if __name__ == "__main__":
    print(json.dumps(out))
