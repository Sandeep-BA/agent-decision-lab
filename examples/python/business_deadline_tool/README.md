# Let Code Compute the Deadlines an Agent Quotes: Business-Day Calendars, Time Zones and Cut-Off Times

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Let Code Compute the Deadlines an Agent Quotes: Business-Day Calendars, Time Zones and Cut-Off Times* (https://aicassindra.com/blogs/system_design/agent_deadline_tool_business_calendar.html).

`deadline.py` is a deterministic return-deadline tool for a help-desk agent: a versioned business calendar (time zone, weekends, holidays, daily cut-off), `return_deadline()` that returns the deadline with every input that decided it, two common shortcuts for comparison, and `check_reply()`, a guard that rejects a drafted reply unless it quotes the tool's deadline and no other date. `example.py` runs five synthetic deliveries.

## Prerequisites

CPython 3.11 or newer. On Windows, install the pinned `tzdata` package (`pip install -r requirements.txt`); Linux and macOS use the system time zone database.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: an 18:30 store-time delivery counts from the next business day (deadline Monday 9 November 2026, not Friday 6 November as the UTC shortcut says); a June delivery at 17:30 UTC is after the cut-off in London summer time (22 June against 19 June); year-end holidays move a deadline from 1 January to 6 January 2027; the same deadline reads Saturday 07 November 2026, 05:29 for a customer in Asia/Kolkata; the guard accepts the quoted reply and rejects one with an extra weekday and one with no tool date.

## Limitations

The holiday list is synthetic, modelled on 2026-2027 bank holidays in England and Wales; use your official calendar. Only the store calendar is modelled, not carrier or regional rules. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
