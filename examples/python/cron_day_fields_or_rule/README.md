# Cron Joins Day-of-Month and Day-of-Week With OR: Why 1-7 * MON Is Not the First Monday

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/cloud/cron_day_of_month_or_day_of_week.html.

`example.py` lists the days a five-field schedule fires in a month under two published rules: cronie, where a day field that starts with `*` counts as unrestricted, and robfig/cron v3.0.1 (used by Kubernetes CronJob), where `*/n` with n greater than 1 counts as restricted. Both use OR when both day fields are restricted, as POSIX requires.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` pins the optional cross-check dependency (`pip install -r requirements.txt`). `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python example.py --year 2026 --month 12
python -m unittest -v test_example.py
```

Expected output: `expected.json` for December 2026. `0 9 1-7 * MON` fires on 10 days, not on the first Monday only; `0 9 */2 * MON` fires on 2 days under cronie and 18 under robfig. One test cross-checks against croniter when it is installed and is skipped otherwise.

Limitations: a calculation of matching days, not a scheduler. Time zones, daylight-saving transitions, `L`, `W` and `#` extensions are not modelled. Views are my own and do not represent any employer, past or present.
