"""Record what ADK's eval text helper returns for a response that contains thought parts. Author: Sandeep Belgavi.
Runs offline: no model or Vertex AI call is made. Only the helper that builds the text a judge receives is called."""
import json, sys
from importlib.metadata import version
from google.genai import types
from google.adk.evaluation import llm_as_judge_utils as u

thought = types.Part(text='Plan: the order is outside the 30-day window, so I could refuse. Maybe offer store credit instead.', thought=True)
answer = types.Part(text='Your order CASE-4127 is eligible for a refund of the full amount. You will see it in 3 to 5 days.')
cases = {
    'thought_then_answer': types.Content(role='model', parts=[thought, answer]),
    'thought_only': types.Content(role='model', parts=[thought]),
    'answer_only': types.Content(role='model', parts=[answer]),
}
out = {'google_adk': version('google-adk'), 'google_genai': version('google-genai'), 'results': {}}
for name, content in cases.items():
    out['results'][name] = u.get_text_from_content(content)
print(json.dumps(out, indent=1))
