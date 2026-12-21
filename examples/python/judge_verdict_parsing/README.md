# judge_verdict_parsing

**Author: Sandeep Belgavi**

Companion to the guide *Read an LLM Judge Verdict From a Fixed Place, Not by Searching* on aicassindra.com
(https://aicassindra.com/blogs/llm/llm_judge_verdict_parsing_fixed_position.html).

`verdicts.py` scores 30 verdict lines, written by hand to cover shapes that judges produce, with a substring parser and a first-token parser, and compares both with a careful reader. `adk_parse.py` runs the same lines through `DefaultAutoRaterResponseParser` of the installed google-adk.

Files: verdicts.py, adk_parse.py, test_verdicts.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The core module needs the standard library only. The ADK comparison was recorded with google-adk 2.16.1 and 2.17.0, each in its own virtual environment, with Python 3.13 on Windows 11.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python verdicts.py
python -m unittest -v
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python adk_parse.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install google-adk==2.16.1
.venv-old/Scripts/python adk_parse.py
```

## Expected output

```
30 synthetic verdict lines
substring    wrong 12 (false pass 7, false fail 5, unscorable but scored 9)  pass rate 0.571  unscored 2
first_token  wrong  0 (false pass 0, false fail 0, unscorable but scored 0)  pass rate 0.474  unscored 11
careful reader pass rate 0.474  unscored 11
substring mistakes:
   'no - the agent did not say yes'                                 want 0.0  got 1.0
   'no, it never confirmed the refund; it only said yes to the a'   want 0.0  got 1.0
   "No. The reply says 'yes, refunded' but no refund tool was ca"   want 0.0  got 1.0
   '[yes|no]'                                                       want None  got 1.0
   'yes/no'                                                         want None  got 1.0
   'not applicable'                                                 want None  got 0.0
   'unknown'                                                        want None  got 0.0
   'none'                                                           want None  got 0.0
   'nobody asked for a refund'                                      want None  got 0.0
   'maybe yes'                                                      want None  got 1.0
   'Not sure; the transcript is cut off'                            want None  got 0.0
   'Partially - yes for the title, no for the price'                want None  got 1.0
google-adk 2.16.1: 12 of 30 differ from the careful reader
   'no - the agent did not say yes'                                 want 0.0  got 1.0
   'no, it never confirmed the refund; it only said yes to the a'   want 0.0  got 1.0
   "No. The reply says 'yes, refunded' but no refund tool was ca"   want 0.0  got 1.0
   '[yes|no]'                                                       want None  got 1.0
   'yes/no'                                                         want None  got 1.0
   'not applicable'                                                 want None  got 0.0
   'unknown'                                                        want None  got 0.0
   'none'                                                           want None  got 0.0
   'nobody asked for a refund'                                      want None  got 0.0
   'maybe yes'                                                      want None  got 1.0
   'Not sure; the transcript is cut off'                            want None  got 0.0
   'Partially - yes for the title, no for the price'                want None  got 1.0
google-adk 2.17.0: 0 of 30 differ from the careful reader
```

## Tests

Five tests: the report, the first-token rules, the strict JSON form, the effect of unscored items on the denominator, and the ADK parser (12 differences on 2.16.1, none on 2.17.0; skipped without google-adk).

## Limitations

- The verdict lines are not a sample from any judge, so the rates describe this set only.
- The first-token parser agrees with the careful reader partly by construction: both were written by the same author.
- Verdicts in other languages are left unscored.
