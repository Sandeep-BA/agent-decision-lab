# deny_rule_never_fires

**Author: Sandeep Belgavi**

Companion to the guide *A Misspelled Argument Switched Off Your Agent Deny Rule* on aicassindra.com
(https://aicassindra.com/blogs/agents/pydantic_ai_harness_0_83_deny_rule_unknown_argument.html).

`rules_check.py` pairs each `PermissionRule` of pydantic-ai-harness with a call it must stop and reports whether the tool ran. A scripted `FunctionModel` makes the calls, so no provider is contacted.

Files: rules_check.py, test_rules_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. Recorded with pydantic-ai-slim 2.82.0 with harness 0.82.0, and 2.83.0 with harness 0.83.0.

## Run

```
python -m pip install -r requirements.txt
python rules_check.py
python -m unittest -v
python -m pip install pydantic-ai-slim==2.82.0 pydantic-ai-harness==0.82.0
python rules_check.py
```

## Expected output

```
pydantic-ai-slim 2.82.0  pydantic-ai-harness 0.82.0
right name              denied
misspelled name         TOOL RAN
integer argument        TOOL RAN
misspelled, all tools   TOOL RAN
two tools, one has it   TOOL RAN
misspelled tool         TOOL RAN

pydantic-ai-slim 2.83.0  pydantic-ai-harness 0.83.0
right name              denied
misspelled name         denied
integer argument        UserError before any call
misspelled, all tools   TOOL RAN
two tools, one has it   TOOL RAN
misspelled tool         TOOL RAN
```

## Tests

Six tests, written for both releases: the correct rule, a misspelled argument, an integer argument, three mistakes that neither release catches, the guard denying every call to the tool, and an ordinary call that must still run.

## Limitations

- Only deny rules on function tools are tried; ask rules and MCP tools are not.
- A call that is denied for the wrong reason also counts as denied here.
- The tools do nothing.
