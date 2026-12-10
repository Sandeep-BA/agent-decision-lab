# terminal_control_escape

**Author: Sandeep Belgavi**

Companion to the guide *Escape Terminal Control Characters Before Printing Model and Tool Text: What OpenAI Agents SDK 0.27.0 Fixed* on aicassindra.com
(https://aicassindra.com/blogs/agents/agent_output_terminal_control_characters.html).

Model and tool text can carry terminal control sequences: erase the screen, rewrite a line with a carriage return, set the window title or add an OSC 8 hyperlink. `escape_controls()` applies the C0, DEL and C1 rule that openai-agents 0.27.0 uses for its printed summaries; `for_console()` applies it to the text your own code prints, which no SDK escapes for you. `agents_sdk_probe.py` builds a `RunErrorDetails` with an escape sequence in the agent name and prints what `str()` returns.

Files: `escape.py`, `test_escape.py`, `expected_output.json`, `agents_sdk_probe.py` and `agents_sdk_probe_output.txt` (recorded on 0.26.2 and 0.27.0).

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. See `requirements.txt` for pinned packages. No model provider is called and no credentials are needed.

## Run

```
python escape.py
python -m unittest -v
# optional, in a virtual environment per version:
pip install openai-agents==0.27.0 && python agents_sdk_probe.py
```

## Expected results

`escape.py` prints each sample with controls written as `\xNN`. The recorded SDK probe shows 2 raw ESC bytes and 1 BEL byte in `str(RunErrorDetails)` on 0.26.2 and none on 0.27.0, with the tab kept and the stored agent name unchanged.

## Tests

The tests assert that no raw control byte survives, that tabs, newlines and non-ASCII text are kept, that CRLF is normalised, that detection names CSI, OSC, bare carriage returns and C1 bytes, and that structured values are JSON-encoded.

## Limitations

- The probe constructs `RunErrorDetails` directly; no model is called.
- Escaping makes sequences visible; it does not remove misleading plain text. Log viewers and web UIs need their own encoding.
- `dangerous_sequences()` is a coarse detector, not a terminal emulator.
