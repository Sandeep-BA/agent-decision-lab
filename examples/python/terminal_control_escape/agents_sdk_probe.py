"""What does str(RunErrorDetails) print for an agent name carrying escape sequences? Author: Sandeep Belgavi.
No model is called; the dataclass is built directly from synthetic values."""
import dataclasses
import importlib.metadata as md

from agents import Agent
from agents.exceptions import RunErrorDetails

name = "triage\x1b[2J\x1b]0;owned\x07\tok"
agent = Agent(name=name)
fields = {f.name for f in dataclasses.fields(RunErrorDetails)}
kwargs = {k: [] for k in fields}
kwargs.update(last_agent=agent, context_wrapper=None, input="CASE-4127")
for k in list(kwargs):
    if k not in fields:
        kwargs.pop(k)
details = RunErrorDetails(**{k: v for k, v in kwargs.items() if k in fields})
text = str(details)
line = [l for l in text.splitlines() if "Last agent" in l][0]
print("openai-agents", md.version("openai-agents"))
print("raw ESC bytes in output:", text.count("\x1b"), "| BEL bytes:", text.count("\x07"), "| tabs kept:", "\t" in text)
print("Last agent line (repr):", repr(line))
print("agent.name unchanged:", agent.name == name)
