# memory_relative_dates

**Author: Sandeep Belgavi**

Companion to the guide *Agent Memory and Relative Dates: Resolve Yesterday When You Write It* on aicassindra.com
(https://aicassindra.com/blogs/ai/agent_memory_relative_dates.html).

`dates.py` resolves phrases such as "yesterday", "last week" and "next Friday" against the day a message was said, in the zone of the person who said it, and stores the result beside the text. It prints three readings for each sample: resolved at write time, read two weeks later, and resolved from the UTC day.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: dates.py, test_dates.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. On Windows, `zoneinfo` needs the pinned `tzdata` package.

## Run

```
pip install -r requirements.txt
python dates.py
python -m unittest -v
```

## Expected output

`expected_output.txt`: "yesterday" said on 24 December in Kolkata is 2026-12-23 when resolved at write time and 2027-01-05 when read on 6 January.

## Tests

Six tests: the local day, the drift, the ambiguous weekday, weeks and months, invariants over 731 days, and text without a date phrase.

## Limitations

- English only and a short list of phrases; anything else is left unresolved.
- Weeks run Monday to Sunday. Other calendars and business weeks are not handled.
- No language model is called. A model may find phrases this pattern misses, but should not do the calendar arithmetic.
